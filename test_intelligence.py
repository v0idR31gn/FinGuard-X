import unittest
import intelligence as i
class IntelligenceTests(unittest.TestCase):
 def setUp(self): self.rows=[dict(id=1,gateway='Razorpay',status='Success',amount=100000,day='2026-12-17')]
 def test_outage(self): self.assertNotEqual(i.routing(self.rows,'Razorpay')[0]['gateway'],'Razorpay')
 def test_reconciliation(self):
  r=i.reconcile(self.rows,[dict(tx_id=1,amount=10000)],True)[0]; self.assertEqual(r['expected'],88000); self.assertEqual(r['difference'],-250000)
 def test_forecast(self): self.assertEqual(len(i.forecast(self.rows)['daily']),30)
