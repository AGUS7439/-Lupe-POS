"""Datos ficticios para demostración; nunca escribir en la base principal."""
from datetime import datetime,timedelta
from random import Random

CATALOG={
'Bebidas': [('Agua natural 600 ml',12,8),('Agua natural 1.5 L',19,13),('Refresco cola 600 ml',20,14),('Refresco cola 2 L',38,29),('Refresco naranja 600 ml',18,12),('Jugo manzana 1 L',32,24),('Jugo durazno 250 ml',13,9),('Té limón 500 ml',19,13),('Agua mineral 600 ml',17,11),('Bebida deportiva 625 ml',28,20)],
'Lácteos':[('Leche entera 1 L',29,23),('Leche deslactosada 1 L',32,25),('Yogur fresa 125 g',11,7),('Yogur natural 1 kg',65,49),('Queso panela 200 g',48,36),('Crema 200 ml',25,18),('Mantequilla 90 g',29,21),('Leche evaporada 360 g',25,19),('Leche condensada 387 g',32,24),('Queso manchego 200 g',58,43)],
'Abarrotes':[('Arroz 1 kg',34,25),('Frijol negro 1 kg',48,36),('Azúcar 1 kg',32,24),('Sal 1 kg',19,12),('Aceite vegetal 900 ml',48,36),('Pasta espagueti 200 g',12,8),('Sopa de fideo 200 g',10,6),('Atún en agua 140 g',24,17),('Sardinas 425 g',42,31),('Harina de trigo 1 kg',27,19),('Avena 400 g',25,18),('Café soluble 100 g',78,59),('Mayonesa 390 g',49,36),('Salsa picante 150 ml',25,17),('Puré de tomate 210 g',15,10),('Chiles en vinagre 220 g',22,15),('Lentejas 500 g',29,21),('Caldo de pollo 8 cubos',21,15),('Gelatina en polvo 120 g',14,9),('Cereal de maíz 300 g',47,34)],
'Panadería':[('Pan blanco 680 g',49,38),('Pan integral 620 g',53,40),('Bolillo pieza',4,2.5),('Pan dulce pieza',12,7),('Tortillas de harina 10 pzas',29,21),('Tostadas 200 g',28,20),('Galletas María 170 g',18,12),('Galletas chocolate 120 g',21,14)],
'Botanas':[('Papas saladas 45 g',19,13),('Papas adobadas 45 g',19,13),('Totopos 65 g',18,12),('Cacahuates 100 g',22,15),('Palomitas 50 g',16,10),('Churritos 60 g',15,9),('Chocolate 40 g',20,13),('Gomitas 80 g',18,11),('Paleta de caramelo',5,3),('Chicle paquete',7,4)],
'Limpieza':[('Detergente 1 kg',55,40),('Cloro 1 L',21,14),('Limpiador pisos 1 L',32,23),('Jabón de lavandería 400 g',23,16),('Lavatrastes 500 ml',31,22),('Fibra para trastes',12,7),('Bolsa basura 10 pzas',29,20),('Suavizante 850 ml',34,25)],
'Higiene':[('Papel higiénico 4 rollos',43,32),('Jabón corporal 120 g',20,13),('Pasta dental 100 ml',39,28),('Cepillo dental',25,16),('Champú 400 ml',65,47),('Toallas sanitarias 10 pzas',38,27),('Desodorante 50 g',48,35),('Servilletas 100 pzas',24,16)],
'Frutas y verduras':[('Limón bolsa 500 g',22,15),('Jitomate bolsa 500 g',19,12),('Cebolla bolsa 500 g',16,10),('Papa bolsa 1 kg',29,20),('Manzana pieza',10,6),('Plátano manojo',26,17)]
}
CLIENTS=['María Hernández','José García','Ana Martínez','Rosa López','Carlos Ramírez','Lucía Sánchez','Miguel Torres','Elena Rivera','Patricia Morales','Jorge Mendoza','Carmen Flores','Pedro Ruiz']
SUPPLIERS=['Distribuidora Abarrotes del Centro','Bebidas del Valle','Lácteos La Pradera','Panadería El Trigal','Botanas La Estación','Limpieza Integral','Higiene Comercial','Frutas y Verduras La Huerta']
def seed_demo(db,day):
    if any(db.execute(f'SELECT 1 FROM {t} LIMIT 1').fetchone() for t in ('products','customers','sales','suppliers','ledger','bills','items')):
        raise ValueError('La base de demostración ya contiene operaciones; no se duplicaron los datos.')
    rng=Random(271)
    base=datetime.strptime(day,'%Y-%m-%d')
    products=[]
    for cat,items in CATALOG.items():
        for name,price,cost in items:
            idx=len(products)+1
            stock=rng.randint(85,160)
            pid=db.execute('INSERT INTO products(name,price,stock,minimum,sku,category,cost) VALUES(?,?,?,?,?,?,?)',(name,round(price*100),stock,8,f'DEMO-{idx:04}',cat,round(cost*100))).lastrowid
            products.append((pid,name,round(price*100)))
    customers=[db.execute('INSERT INTO customers(name,phone) VALUES(?,?)',(n,'')).lastrowid for n in CLIENTS]
    suppliers=[db.execute('INSERT INTO suppliers(name,phone) VALUES(?,?)',(n,'')).lastrowid for n in SUPPLIERS]
    credit={}
    for offset in range(29,-1,-1):
        date=base-timedelta(days=offset)
        for j in range(rng.randint(7,13)):
            method='fiado' if rng.random()<.20 else 'efectivo'
            cid=rng.choice(customers) if method=='fiado' else None
            stamp=date.replace(hour=8+j%10,minute=rng.randrange(60)).strftime('%Y-%m-%d %H:%M:%S')
            chosen=rng.sample(products,rng.randint(1,4)); lines=[]
            for pid,label,price in chosen:
                stock=db.execute('SELECT stock FROM products WHERE id=?',(pid,)).fetchone()[0]
                if stock: lines.append((pid,label,min(stock,rng.randint(1,3)),price))
            if not lines: continue
            total=sum(q*p for _,_,q,p in lines)
            sid=db.execute('INSERT INTO sales(created,total,method,customer_id) VALUES(?,?,?,?)',(stamp,total,method,cid)).lastrowid
            for pid,label,q,p in lines:
                db.execute('INSERT INTO items VALUES(?,?,?,?,?)',(sid,pid,label,q,p))
                db.execute('UPDATE products SET stock=stock-? WHERE id=?',(q,pid))
            if cid:
                db.execute('INSERT INTO ledger(customer_id,amount,created,note,sale_id) VALUES(?,?,?,?,?)',(cid,total,stamp,'Venta fiada · demo',sid))
                credit[cid]=credit.get(cid,0)+total
        if offset%4==0:
            for cid,balance in list(credit.items()):
                if balance>1000 and rng.random()<.4:
                    payment=min(balance, rng.randint(1,6)*1000)
                    db.execute('INSERT INTO ledger(customer_id,amount,created,note) VALUES(?,?,?,?)',(cid,-payment,date.strftime('%Y-%m-%d')+' 19:00:00','Abono · demo'))
                    credit[cid]-=payment
    # Inventario actual de muestra tras recuento físico.
    for i,(pid,_,_) in enumerate(products[:9]):
        db.execute('UPDATE products SET stock=? WHERE id=?',(i%8,pid))
    for i,sid in enumerate(suppliers):
        for j in range(3):
            due=(base+timedelta(days=j*7-8+i%4)).strftime('%Y-%m-%d')
            paid=int(j==0 and i%2==0)
            db.execute('INSERT INTO bills(supplier_id,amount,due,note,paid,paid_at) VALUES(?,?,?,?,?,?)',(sid,rng.randint(8,50)*10000,due,['Pedido semanal','Reposición','Compra de temporada'][j],paid,due+' 12:00:00' if paid else None))
