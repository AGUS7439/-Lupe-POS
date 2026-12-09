import sqlite3,tempfile,unittest
from pathlib import Path
from app import create_app,now
from demo_data import seed_demo
class DemoTests(unittest.TestCase):
 def test_demo_integrity_and_repeat(self):
  with tempfile.TemporaryDirectory() as folder:
   path=str(Path(folder)/'demo.sqlite')
   app=create_app({'DATABASE':path,'TESTING':True,'SECRET_KEY':'test','DEMO_MODE':True})
   with sqlite3.connect(path) as db:
    db.execute('PRAGMA foreign_keys=ON');seed_demo(db,now()[:10])
    self.assertEqual(db.execute('SELECT COUNT(*) FROM products').fetchone()[0],80)
    self.assertEqual(db.execute('SELECT COUNT(*) FROM customers').fetchone()[0],12)
    self.assertEqual(db.execute('SELECT COUNT(*) FROM suppliers').fetchone()[0],8)
    self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(),[])
    self.assertEqual(db.execute('SELECT s.id FROM sales s JOIN items i ON i.sale_id=s.id GROUP BY s.id HAVING s.total<>SUM(i.qty*i.price)').fetchall(),[])
    self.assertEqual(db.execute('SELECT customer_id FROM ledger GROUP BY customer_id HAVING SUM(amount)<0').fetchall(),[])
    with self.assertRaises(ValueError): seed_demo(db,now()[:10])
   c=app.test_client(); c.get('/setup')
   def post(url,**data):
    with c.session_transaction() as sess: data['csrf']=sess['csrf']
    return c.post(url,data=data)
   post('/setup',username='demo',password='DemoPrueba123');post('/login',username='demo',password='DemoPrueba123')
   for url in ['/','/products','/sales','/customers','/suppliers','/report']:
    r=c.get(url);self.assertEqual(r.status_code,200);self.assertIn(b'Modo demostraci',r.data)
   self.assertIn(b'Demostraci',c.get('/report?format=csv').data)
   self.assertTrue(c.get('/report?format=pdf').data.startswith(b'%PDF'))
if __name__=='__main__': unittest.main()
