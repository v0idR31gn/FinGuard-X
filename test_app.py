import unittest,tempfile,pathlib,app
class Tests(unittest.TestCase):
 def test_password(self):
  p=app.password('password123'); self.assertEqual(p,app.password('password123',p.split(':')[0])); self.assertNotEqual(p,app.password('wrong',p.split(':')[0]))
 def test_database(self):
  with tempfile.TemporaryDirectory() as d:
   old=app.DB; app.DB=pathlib.Path(d)/'test.db'
   try:
    app.init()
    with app.db() as c:
     app.add(c,1,'Razorpay',10000,'Success','2026-01-01',1,0); app.add(c,2,'Cashfree',20000,'Failed','2026-01-01',10,5)
     r=c.execute('SELECT * FROM tx WHERE user_id=?',(1,)).fetchall(); self.assertEqual(len(r),1); self.assertEqual(r[0]['amount'],10000); self.assertTrue(0<=r[0]['risk']<=100)
   finally: app.DB=old
 def test_metrics(self): self.assertTrue(0<=app.METRICS['f1']<=1)
 def test_refund_limits_and_isolation(self):
  with tempfile.TemporaryDirectory() as d:
   old=app.DB; app.DB=pathlib.Path(d)/'test.db'
   try:
    app.init(); app.upgrade()
    with app.db() as c: app.add(c,1,'PayU',10000,'Success','2026-01-01',1,0)
    with app.db() as c: app.refund(c,1,1,4000)
    with self.assertRaises(ValueError):
     with app.db() as c: app.refund(c,1,1,6001)
    with self.assertRaises(ValueError):
     with app.db() as c: app.refund(c,2,1,100)
    with app.db() as c: app.refund(c,1,1,6000)
   finally: app.DB=old
