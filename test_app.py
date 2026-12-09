import unittest,tempfile,sqlite3
from pathlib import Path
from app import create_app,now
class POS(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=str(Path(self.tmp.name)/'test.sqlite')
        self.app=create_app({'TESTING':True,'DATABASE':self.path,'SECRET_KEY':'test-only'})
        self.c=self.app.test_client()
        self.c.get('/setup'); self.post('/setup',username='lupe',password='ClavePrueba123')
        self.post('/login',username='lupe',password='ClavePrueba123')
    def tearDown(self): self.tmp.cleanup()
    def post(self,path,**data):
        with self.c.session_transaction() as s: data['csrf']=s['csrf']
        return self.c.post(path,data=data,follow_redirects=True)
    def sql(self,q):
        with sqlite3.connect(self.path) as db: return db.execute(q).fetchall()
    def product(self,n='Leche',stock=10):
        return self.post('/products/save',name=n,price='25.50',stock=stock,minimum=5)
    def customer(self): self.post('/customers/add',name='Ana',phone='555')
    def sale(self,qty='2',method='efectivo',customer=''):
        return self.post('/sales',product='1',qty=qty,method=method,customer=customer)
    def test_auth(self):
        self.assertNotEqual(self.sql('SELECT password FROM users')[0][0],'ClavePrueba123')
        self.post('/logout'); self.assertEqual(self.c.get('/products').status_code,302)
        self.post('/login',username='lupe',password='incorrecta'); self.assertEqual(self.c.get('/').status_code,302)
    def test_csrf(self): self.assertEqual(self.c.post('/products/save',data={}).status_code,400)
    def test_crud_search(self):
        self.product(); self.assertIn(b'Leche',self.c.get('/products?q=Lech').data)
        self.assertNotIn(b'<b>Leche</b>',self.c.get('/products?q=Arroz').data)
        self.post('/products/save',id=1,name='Leche entera',price='26',stock=5,minimum=5)
        self.assertEqual(self.sql('SELECT name,price FROM products'),[('Leche entera',2600)])
        self.post('/products/1/delete'); self.assertEqual(self.sql('SELECT active FROM products'),[(0,)])
    def test_sale_multiple(self):
        self.product(); self.product('Pan')
        self.post('/sales',product=['1','2'],qty=['2','3'],method='efectivo')
        self.assertEqual(self.sql('SELECT stock FROM products ORDER BY id'),[(8,),(7,)])
        self.assertEqual(self.sql('SELECT total FROM sales'),[(12750,)])
    def test_stock_rejection(self):
        self.product(); self.sale('11'); self.assertEqual(self.sql('SELECT stock FROM products'),[(10,)])
        self.assertEqual(self.sql('SELECT COUNT(*) FROM sales'),[(0,)])
    def test_credit_payment(self):
        self.product(); self.customer(); self.sale('2','fiado','1')
        self.post('/customers/1/movement',kind='payment',amount='20',note='Abono')
        self.assertEqual(self.sql('SELECT SUM(amount) FROM ledger'),[(3100,)])
        self.post('/customers/1/movement',kind='payment',amount='100',note='Exceso')
        self.assertEqual(self.sql('SELECT SUM(amount) FROM ledger'),[(3100,)])
    def test_alerts_export(self):
        self.product(stock=5); self.sale('1')
        self.assertIn(b'Leche',self.c.get('/').data)
        csv=self.c.get('/report?format=csv'); self.assertIn(b'25.5',csv.data)
        pdf=self.c.get('/report?format=pdf'); self.assertTrue(pdf.data.startswith(b'%PDF'))
    def test_supplier(self):
        self.post('/suppliers/add',name='Distribuidora',phone='123')
        self.post('/suppliers/bill',supplier=1,amount='250',due='2026-12-10',note='Pedido')
        self.post('/suppliers/bill/1/pay'); self.assertEqual(self.sql('SELECT paid FROM bills'),[(1,)])
    def test_persistence(self):
        self.product()
        other=create_app({'TESTING':True,'DATABASE':self.path,'SECRET_KEY':'test-only'})
        c=other.test_client(); c.get('/login')
        with c.session_transaction() as s: token=s['csrf']
        c.post('/login',data={'csrf':token,'username':'lupe','password':'ClavePrueba123'})
        self.assertIn(b'Leche',c.get('/products').data)
    def test_validation(self):
        self.post('/products/save',name='X',price='-1',stock=2,minimum=1)
        self.assertEqual(self.sql('SELECT COUNT(*) FROM products'),[(0,)])
    def test_sku_category(self):
        self.post('/products/save',name='Agua',price='15',stock=8,minimum=4,sku='750123',category='Bebidas',cost='9')
        self.assertEqual(self.sql('SELECT sku,category,cost FROM products'),[('750123','Bebidas',900)])
        self.assertIn(b'Agua',self.c.get('/products?q=750123&category=Bebidas').data)
        self.post('/products/save',name='Duplicado',price='15',stock=8,minimum=4,sku='750123')
        self.assertEqual(self.sql('SELECT COUNT(*) FROM products'),[(1,)])
    def test_old_database(self):
        old=str(Path(self.tmp.name)/'old.sqlite')
        with sqlite3.connect(old) as db:
            db.execute('CREATE TABLE products(id INTEGER PRIMARY KEY,name TEXT,price INTEGER,stock INTEGER,minimum INTEGER,active INTEGER DEFAULT 1)')
            db.execute("INSERT INTO products VALUES(1,'Producto anterior',1000,12,5,1)")
        create_app({'TESTING':True,'DATABASE':old})
        with sqlite3.connect(old) as db:
            self.assertEqual(db.execute('SELECT name,stock,sku,category,cost FROM products').fetchone(),('Producto anterior',12,'','General',0))
    def test_pages(self):
        for path in ['/','/products','/sales','/customers','/suppliers','/report']:
            self.assertEqual(self.c.get(path).status_code,200,path)
if __name__=='__main__': unittest.main(verbosity=2)
