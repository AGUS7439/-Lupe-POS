import os, sqlite3, secrets, csv, io, hmac
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from decimal import Decimal, InvalidOperation
from flask import Flask, request, render_template, redirect, url_for, session, flash, g, send_file, abort
from werkzeug.security import generate_password_hash, check_password_hash

BASE=Path(__file__).resolve().parent
def now(): return datetime.now(ZoneInfo('America/Mexico_City')).strftime('%Y-%m-%d %H:%M:%S')
def money(s):
    try:
        x=Decimal(str(s))
        if not x.is_finite() or x<0 or x>10000000 or x!=x.quantize(Decimal('.01')): raise ValueError()
        return int(x*100)
    except (InvalidOperation,ValueError,TypeError): raise ValueError('Importe inválido (máximo dos decimales).')
def positive(s):
    n=int(s)
    if not 0<n<=1000000: raise ValueError('Cantidad inválida.')
    return n
def name(s):
    s=s.strip()
    if not s or len(s)>120: raise ValueError('Nombre obligatorio (máximo 120 caracteres).')
    return s
def create_app(config=None):
    app=Flask(__name__,instance_relative_config=True)
    Path(app.instance_path).mkdir(exist_ok=True)
    key=Path(app.instance_path)/'secret.key'
    if not key.exists(): key.write_text(secrets.token_hex(32)); key.chmod(0o600)
    app.config.update(SECRET_KEY=key.read_text(),DATABASE=str(Path(app.instance_path)/'lupe.sqlite'),SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Lax',SESSION_COOKIE_SECURE=os.getenv('HTTPS')=='1',MAX_CONTENT_LENGTH=100000)
    if config: app.config.update(config)
    def db():
        if 'db' not in g:
            g.db=sqlite3.connect(app.config['DATABASE'],timeout=10)
            g.db.row_factory=sqlite3.Row
            g.db.execute('PRAGMA foreign_keys=ON')
        return g.db
    def rows(sql,args=()): return db().execute(sql,args).fetchall()
    def one(sql,args=()): return db().execute(sql,args).fetchone()
    @app.teardown_appcontext
    def close(e):
        if 'db' in g: g.db.close()
    with app.app_context():
        db().executescript((BASE/'schema.sql').read_text())
        cols={r['name'] for r in db().execute('PRAGMA table_info(products)')}
        for col,definition in [('sku',"TEXT NOT NULL DEFAULT ''"),('category',"TEXT NOT NULL DEFAULT 'General'"),('cost','INTEGER NOT NULL DEFAULT 0')]:
            if col not in cols: db().execute(f'ALTER TABLE products ADD COLUMN {col} {definition}')
        db().commit()
    @app.template_filter('mx')
    def mx(v): return f'${(v or 0)/100:,.2f}'
    @app.before_request
    def guard():
        if 'csrf' not in session: session['csrf']=secrets.token_hex(32)
        if request.method=='POST' and not hmac.compare_digest(session['csrf'],request.form.get('csrf','')): abort(400)
        if request.endpoint in ('static','login','setup'): return
        if not session.get('uid'): return redirect(url_for('login'))
    @app.route('/setup',methods=['GET','POST'])
    def setup():
        if one('SELECT id FROM users'): return redirect('/login')
        if request.method=='POST':
            try:
                u=name(request.form['username']); p=request.form['password']
                if len(p)<10: raise ValueError('Usa al menos 10 caracteres de contraseña.')
                with db():
                    db().execute('BEGIN IMMEDIATE')
                    if one('SELECT id FROM users'): return redirect('/login')
                    db().execute('INSERT INTO users(username,password) VALUES(?,?)',(u,generate_password_hash(p)))
                return redirect('/login')
            except ValueError as e: flash(str(e),'error')
        return render_template('auth.html',setup=True)
    @app.route('/login',methods=['GET','POST'])
    def login():
        if not one('SELECT id FROM users'): return redirect('/setup')
        if request.method=='POST':
            user=one('SELECT * FROM users WHERE username=?',(request.form.get('username'),))
            if user and check_password_hash(user['password'],request.form.get('password','')):
                session.clear(); session['uid']=user['id']; session['csrf']=secrets.token_hex(32); return redirect('/')
            flash('Usuario o contraseña incorrectos.','error')
        return render_template('auth.html',setup=False)
    @app.post('/logout')
    def logout(): session.clear(); return redirect('/login')
    def report(day):
        sales=one('SELECT COUNT(*) n,COALESCE(SUM(total),0) total,COALESCE(SUM(CASE WHEN method="efectivo" THEN total ELSE 0 END),0) cash FROM sales WHERE substr(created,1,10)=?',(day,))
        top=rows('SELECT i.label,SUM(i.qty) qty,SUM(i.qty*i.price) total FROM items i JOIN sales s ON s.id=i.sale_id WHERE substr(s.created,1,10)=? GROUP BY i.label ORDER BY qty DESC',(day,))
        return sales,top
    @app.route('/')
    def home():
        day=now()[:10]; s,top=report(day)
        low=rows('SELECT * FROM products WHERE active=1 AND stock<=minimum ORDER BY stock')
        debt=one('SELECT COALESCE(SUM(amount),0) n FROM ledger')['n']
        from datetime import timedelta
        today=datetime.strptime(day,'%Y-%m-%d')
        week=[]
        for i in range(6,-1,-1):
            d=(today-timedelta(days=i)).strftime('%Y-%m-%d')
            a,_=report(d); week.append({'day':d[5:], 'total':a['total']})
        recent=rows('SELECT * FROM sales ORDER BY id DESC LIMIT 5')
        return render_template('home.html',week=week,recent=recent,s=s,top=top,low=low,debt=debt,count=one('SELECT COUNT(*) n FROM products WHERE active=1')['n'],day=day)
    @app.route('/products')
    def products():
        q=request.args.get('q','')
        category=request.args.get('category','')
        status=request.args.get('status','')
        sql='SELECT * FROM products WHERE active=1 AND (name LIKE ? OR sku LIKE ?)'
        args=['%'+q+'%']*2
        if category: sql+=' AND category=?'; args.append(category)
        if status=='low': sql+=' AND stock<=minimum'
        if status=='out': sql+=' AND stock=0'
        return render_template('products.html',products=rows(sql+' ORDER BY name',args),q=q,category=category,status=status,categories=rows('SELECT DISTINCT category FROM products WHERE active=1 ORDER BY category'),summary=one('SELECT COUNT(*) n,COALESCE(SUM(stock),0) units,COALESCE(SUM(stock*price),0) value,COALESCE(SUM(stock<=minimum),0) low FROM products WHERE active=1'))
    @app.post('/products/save')
    def product_save():
        try:
            f=request.form; n=name(f['name']); p=money(f['price']); stock=int(f['stock']); minimum=int(f['minimum'])
            if p<=0 or not 0<=stock<=1000000 or not 0<=minimum<=1000000: raise ValueError('Precio o existencia inválidos.')
            sku=f.get('sku','').strip()[:60]; category=name(f.get('category','General')); cost=money(f.get('cost','0'))
            with db():
                if sku and one('SELECT id FROM products WHERE active=1 AND sku=? AND id<>?',(sku,int(f.get('id') or 0))): raise ValueError('Código ya registrado.')
                if f.get('id'): db().execute('UPDATE products SET name=?,price=?,stock=?,minimum=?,sku=?,category=?,cost=? WHERE id=? AND active=1',(n,p,stock,minimum,sku,category,cost,int(f['id'])))
                else: db().execute('INSERT INTO products(name,price,stock,minimum,sku,category,cost) VALUES(?,?,?,?,?,?,?)',(n,p,stock,minimum,sku,category,cost))
            flash('Producto guardado.','ok')
        except (ValueError,sqlite3.IntegrityError) as e: flash(str(e),'error')
        return redirect('/products')
    @app.post('/products/<int:id>/delete')
    def product_delete(id):
        with db(): db().execute('UPDATE products SET active=0 WHERE id=?',(id,))
        flash('Producto retirado del catálogo; historial conservado.','ok'); return redirect('/products')
    @app.route('/sales',methods=['GET','POST'])
    def sales():
        if request.method=='POST':
            try:
                f=request.form; ids=f.getlist('product'); qs=f.getlist('qty'); basket={}
                if not ids or len(ids)!=len(qs): raise ValueError('Agrega productos.')
                for id,q in zip(ids,qs):
                    if not id and not q: continue
                    id=int(id); basket[id]=basket.get(id,0)+positive(q)
                if not basket: raise ValueError('Agrega productos.')
                method=f['method']; customer=int(f['customer']) if f.get('customer') else None
                if method not in ('efectivo','fiado'): raise ValueError('Método inválido.')
                db().execute('BEGIN IMMEDIATE')
                if method=='fiado' and not one('SELECT id FROM customers WHERE id=?',(customer,)): raise ValueError('Selecciona un cliente para fiar.')
                items=[]
                for id,q in basket.items():
                    p=one('SELECT * FROM products WHERE id=? AND active=1',(id,))
                    if not p or p['stock']<q: raise ValueError('Existencia insuficiente.')
                    items.append((p,q))
                total=sum(p['price']*q for p,q in items)
                sid=db().execute('INSERT INTO sales(created,total,method,customer_id) VALUES(?,?,?,?)',(now(),total,method,customer if method=='fiado' else None)).lastrowid
                for p,q in items:
                    db().execute('UPDATE products SET stock=stock-? WHERE id=?',(q,p['id']))
                    db().execute('INSERT INTO items VALUES(?,?,?,?,?)',(sid,p['id'],p['name'],q,p['price']))
                if method=='fiado': db().execute('INSERT INTO ledger(customer_id,amount,created,note,sale_id) VALUES(?,?,?,?,?)',(customer,total,now(),'Venta fiada',sid))
                db().commit(); flash(f'Venta #{sid} registrada correctamente.','ok'); return redirect('/sales')
            except (ValueError,sqlite3.Error) as e: db().rollback(); flash(str(e),'error')
        return render_template('sales.html',products=rows('SELECT * FROM products WHERE active=1 AND stock>0 ORDER BY name'),customers=rows('SELECT * FROM customers ORDER BY name'),history=rows('SELECT * FROM sales ORDER BY id DESC LIMIT 30'))
    @app.route('/customers')
    def customers():
        return render_template('customers.html',customers=rows('SELECT c.*,COALESCE(SUM(l.amount),0) balance FROM customers c LEFT JOIN ledger l ON l.customer_id=c.id GROUP BY c.id ORDER BY c.name'),ledger=rows('SELECT l.*,c.name FROM ledger l JOIN customers c ON c.id=l.customer_id ORDER BY l.id DESC LIMIT 100'))
    @app.post('/customers/add')
    def customer_add():
        try:
            with db(): db().execute('INSERT INTO customers(name,phone) VALUES(?,?)',(name(request.form['name']),request.form.get('phone','')[:40]))
            flash('Cliente registrado.','ok')
        except ValueError as e: flash(str(e),'error')
        return redirect('/customers')
    @app.post('/customers/<int:id>/movement')
    def movement(id):
        try:
            amount=money(request.form['amount']); kind=request.form['kind']; note=name(request.form['note'])
            if amount<=0 or kind not in ('debt','payment'): raise ValueError('Movimiento inválido.')
            db().execute('BEGIN IMMEDIATE')
            if not one('SELECT id FROM customers WHERE id=?',(id,)): raise ValueError('Cliente inexistente.')
            balance=one('SELECT COALESCE(SUM(amount),0) n FROM ledger WHERE customer_id=?',(id,))['n']
            if kind=='payment':
                if amount>balance: raise ValueError('El abono supera la deuda.')
                amount=-amount
            db().execute('INSERT INTO ledger(customer_id,amount,created,note) VALUES(?,?,?,?)',(id,amount,now(),note)); db().commit(); flash('Movimiento guardado.','ok')
        except (ValueError,sqlite3.Error) as e: db().rollback(); flash(str(e),'error')
        return redirect('/customers')
    @app.route('/suppliers')
    def suppliers(): return render_template('suppliers.html',today=now()[:10],suppliers=rows('SELECT * FROM suppliers ORDER BY name'),bills=rows('SELECT b.*,s.name FROM bills b JOIN suppliers s ON s.id=b.supplier_id ORDER BY paid,due'))
    @app.post('/suppliers/add')
    def supplier_add():
        try:
            with db(): db().execute('INSERT INTO suppliers(name,phone) VALUES(?,?)',(name(request.form['name']),request.form.get('phone','')[:40]))
            flash('Proveedor guardado.','ok')
        except ValueError as e: flash(str(e),'error')
        return redirect('/suppliers')
    @app.post('/suppliers/bill')
    def bill():
        try:
            f=request.form; due=datetime.strptime(f['due'],'%Y-%m-%d').date().isoformat(); a=money(f['amount'])
            if a<=0: raise ValueError('Importe inválido.')
            with db(): db().execute('INSERT INTO bills(supplier_id,amount,due,note) VALUES(?,?,?,?)',(int(f['supplier']),a,due,name(f['note'])))
            flash('Cuenta registrada.','ok')
        except (ValueError,sqlite3.Error) as e: flash(str(e),'error')
        return redirect('/suppliers')
    @app.post('/suppliers/bill/<int:id>/pay')
    def pay(id):
        with db(): db().execute('UPDATE bills SET paid=1,paid_at=? WHERE id=? AND paid=0',(now(),id))
        flash('Cuenta marcada como pagada.','ok'); return redirect('/suppliers')
    @app.get('/report')
    def export():
        day=request.args.get('day',now()[:10])
        try: day=datetime.strptime(day,'%Y-%m-%d').date().isoformat()
        except ValueError: abort(400)
        s,top=report(day); fmt=request.args.get('format','')
        if fmt=='csv':
            out=io.StringIO(); w=csv.writer(out); w.writerow(['Fecha',day]);
            if app.config.get('DEMO_MODE'): w.writerow(['Modo','Demostración - datos ficticios'])
            w.writerow(['Ventas',s['n']]); w.writerow(['Total MXN',s['total']/100]); w.writerow(['Producto','Cantidad','Total MXN'])
            for r in top: w.writerow([("'" if r['label'][0] in '=+-@' else '')+r['label'],r['qty'],r['total']/100])
            return send_file(io.BytesIO(out.getvalue().encode('utf-8-sig')),mimetype='text/csv',as_attachment=True,download_name=f'resumen-{day}.csv')
        if fmt=='pdf':
            from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.lib import colors
            from xml.sax.saxutils import escape
            out=io.BytesIO(); styles=getSampleStyleSheet()
            data=[['Producto','Unidades','Importe']]+[[Paragraph(escape(r['label']),styles['Normal']),str(r['qty']),mx(r['total'])] for r in top]
            table=Table(data,colWidths=[280,70,90],repeatRows=1); table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#DCEBE3')),('GRID',(0,0),(-1,-1),.4,colors.grey)]))
            SimpleDocTemplate(out).build([Paragraph('Lupe POS | Resumen diario' + (' | DEMO' if app.config.get('DEMO_MODE') else ''),styles['Title']),Paragraph(f'{day} · Ventas: {s["n"]} · Total: {mx(s["total"])}',styles['Normal']),Spacer(1,20),table]); out.seek(0)
            return send_file(out,mimetype='application/pdf',as_attachment=True,download_name=f'resumen-{day}.pdf')
        return render_template('report.html',s=s,top=top,day=day)
    return app
if __name__=='__main__': create_app().run(host='127.0.0.1',port=5000)
