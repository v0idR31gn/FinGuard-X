import os, sqlite3, secrets, hashlib, hmac, json, random, datetime, threading
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
from pathlib import Path
import numpy as np
import intelligence as intel
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.metrics import precision_score, recall_score, f1_score, average_precision_score
ROOT=Path(__file__).parent; DB=Path(os.environ.get('FINGUARD_DB',str(ROOT/'finguard.db'))); sessions={}; lock=threading.Lock()
def db():
 c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
def init():
 with db() as c: c.executescript('''CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE,business TEXT,password TEXT); CREATE TABLE IF NOT EXISTS tx(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL,gateway TEXT,amount INTEGER,status TEXT,day TEXT,velocity INTEGER,failures INTEGER,risk INTEGER,anomaly INTEGER,review TEXT DEFAULT 'Pending');''')
def upgrade():
 with db() as c:
  c.executescript("CREATE TABLE IF NOT EXISTS refunds(id INTEGER PRIMARY KEY,user_id INTEGER,tx_id INTEGER,amount INTEGER,created TEXT); CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,user_id INTEGER,action TEXT,reference TEXT,created TEXT); CREATE TABLE IF NOT EXISTS requests(user_id INTEGER,key TEXT,payload TEXT,PRIMARY KEY(user_id,key));")
def audit(c,u,action,ref):
 c.execute('INSERT INTO audit(user_id,action,reference,created) VALUES(?,?,?,?)',(u,action,str(ref),datetime.datetime.now(datetime.timezone.utc).isoformat()))
def refund(c,u,tid,amount):
 c.execute('BEGIN IMMEDIATE')
 row=c.execute("SELECT * FROM tx WHERE id=? AND user_id=? AND status='Success'",(tid,u)).fetchone()
 if not row: raise ValueError('Successful transaction not found')
 used=c.execute('SELECT COALESCE(SUM(amount),0) FROM refunds WHERE tx_id=? AND user_id=?',(tid,u)).fetchone()[0]
 if not 0<amount<=row['amount']-used: raise ValueError('Amount exceeds refundable balance')
 c.execute('INSERT INTO refunds(user_id,tx_id,amount,created) VALUES(?,?,?,?)',(u,tid,amount,datetime.datetime.now(datetime.timezone.utc).isoformat()))
 audit(c,u,'Refund simulated',tid)
def password(p,s=None):
 s=s or secrets.token_hex(16); return s+':'+hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(s),310000).hex()
def train():
 r=np.random.default_rng(42); n=5000; y=r.binomial(1,.09,n); a=r.lognormal(7.2+1.8*y,.9,n); v=r.poisson(2+8*y); f=r.poisson(.3+3*y); X=np.column_stack([a,v,f]); m=RandomForestClassifier(n_estimators=80,max_depth=8,random_state=42,class_weight='balanced'); m.fit(X[:4000],y[:4000]); iso=IsolationForest(random_state=42,contamination=.09).fit(X[:4000][y[:4000]==0]); p=m.predict(X[4000:]); return m,iso,dict(precision=round(precision_score(y[4000:],p),3),recall=round(recall_score(y[4000:],p),3),f1=round(f1_score(y[4000:],p),3),pr_auc=round(average_precision_score(y[4000:],m.predict_proba(X[4000:])[:,1]),3),test_samples=1000)
MODEL,ISO,METRICS=train()
def add(c,u,g,a,s,d,v,f):
 x=[[a/100,v,f]]; risk=round(float(MODEL.predict_proba(x)[0,1])*100); anomaly=int(ISO.predict(x)[0]==-1); c.execute('INSERT INTO tx(user_id,gateway,amount,status,day,velocity,failures,risk,anomaly) VALUES(?,?,?,?,?,?,?,?,?)',(u,g,a,s,d,v,f,risk,anomaly))
def seed(c,u):
 r=random.Random(21); today=datetime.date.today()
 for i in range(180):
  bad=i%17==0; add(c,u,r.choice(['Razorpay','Cashfree','PayU']),r.randint(15000,450000)*(8 if bad else 1),r.choices(['Success','Failed','Pending'],[85,10,5])[0],str(today-datetime.timedelta(days=r.randrange(30))),r.randint(8,18) if bad else r.randint(1,4),r.randint(3,7) if bad else r.randint(0,1))
class Handler(BaseHTTPRequestHandler):
 def send(self,data,status=200):
  b=json.dumps(data).encode(); self.send_response(status); self.send_header('Content-Type','application/json'); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(b)
 def do_GET(self): self.handle_api()
 def do_POST(self): self.handle_api()
 def handle_api(self):
  path=urlparse(self.path).path
  if path=='/' and self.command=='GET':
   b=(ROOT/'index.html').read_bytes(); self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8'); self.end_headers(); self.wfile.write(b); return
  try:
   p=json.loads(self.rfile.read(int(self.headers.get('Content-Length',0))) or b'{}') if self.command=='POST' else {}; u=sessions.get(self.headers.get('Authorization','').removeprefix('Bearer '))
   with db() as c:
    if path in ['/api/register','/api/login'] and self.command=='POST':
     email=str(p['email']).strip().lower(); pw=str(p['password']); assert '@' in email and len(pw)>=8,'Valid email and password of at least 8 characters required'
     if path.endswith('register'):
      name=str(p['business']).strip(); assert 0<len(name)<=100,'Business name required'; cur=c.execute('INSERT INTO users(email,business,password) VALUES(?,?,?)',(email,name,password(pw))); seed(c,cur.lastrowid)
     row=c.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
     if not row or not hmac.compare_digest(row['password'],password(pw,row['password'].split(':')[0])): return self.send({'error':'Invalid credentials'},401)
     token=secrets.token_urlsafe(32); sessions[token]=row['id']; return self.send({'token':token,'business':row['business']})
    if not u: return self.send({'error':'Login required'},401)
    if path=='/api/logout' and self.command=='POST': sessions.pop(self.headers.get('Authorization','').removeprefix('Bearer '),None); return self.send({'ok':True})
    if path=='/api/transactions' and self.command=='POST':
     from decimal import Decimal
     a=Decimal(str(p['amount'])); assert a.is_finite() and 0<a<=1000000 and a==a.quantize(Decimal('.01')),'Invalid amount'; g=p['gateway']; s=p['status']; v=int(p['velocity']); f=int(p['failures']); assert g in ['Razorpay','Cashfree','PayU'] and s in ['Success','Failed','Pending'] and 0<=v<=100 and 0<=f<=100,'Invalid transaction'; 
     key=str(p.get('key','')); payload=json.dumps({k:p[k] for k in ['amount','gateway','status','velocity','failures']},sort_keys=True); c.execute('BEGIN IMMEDIATE')
     if key:
      prior=c.execute('SELECT payload FROM requests WHERE user_id=? AND key=?',(u,key)).fetchone()
      if prior: return self.send({'ok':True,'duplicate':True} if prior[0]==payload else {'error':'Key conflict'},200 if prior[0]==payload else 409)
      c.execute('INSERT INTO requests VALUES(?,?,?)',(u,key,payload))
     add(c,u,g,int(a*100),s,str(datetime.date.today()),v,f); audit(c,u,'Payment simulated',g); return self.send({'ok':True})
    if path=='/api/review' and self.command=='POST':
     assert p['review'] in ['Confirmed','Dismissed'],'Invalid review'; cur=c.execute('UPDATE tx SET review=? WHERE id=? AND user_id=?',(p['review'],int(p['id']),u)); return self.send({'ok':True} if cur.rowcount else {'error':'Not found'},200 if cur.rowcount else 404)
    if path=='/api/refund' and self.command=='POST':
     from decimal import Decimal
     a=Decimal(str(p['amount']))
     if not a.is_finite() or a!=a.quantize(Decimal('.01')): raise ValueError('Invalid amount')
     refund(c,u,int(p['id']),int(a*100)); return self.send({'ok':True})
    if path=='/api/intelligence' and self.command=='GET':
     rows=[dict(r) for r in c.execute('SELECT * FROM tx WHERE user_id=?',(u,))]; refunds=[dict(r) for r in c.execute('SELECT * FROM refunds WHERE user_id=?',(u,))]
     return self.send({'routing':intel.routing(rows),'outage':intel.routing(rows,'Razorpay'),'reconciliation':intel.reconcile(rows,refunds),'mismatch':intel.reconcile(rows,refunds,True),'forecast':intel.forecast(rows),'explanations':[dict(id=r['id'],factors=intel.explain(MODEL,r)) for r in sorted(rows,key=lambda r:r['risk'],reverse=True)[:5]]})
    if path=='/api/simulation' and self.command=='POST':
     scenario=p.get('scenario'); options={'normal':(150000,1,0),'suspicious':(9500000,18,7),'burst':(4500000,25,10)}
     if scenario not in options: raise ValueError('Unknown scenario')
     a,v,f=options[scenario]; add(c,u,'Razorpay',a,'Success',str(datetime.date.today()),v,f); tid=c.execute('SELECT last_insert_rowid()').fetchone()[0]; audit(c,u,'Lab simulation',tid); c.commit(); row=dict(c.execute('SELECT * FROM tx WHERE id=? AND user_id=?',(tid,u)).fetchone()); return self.send({'transaction':row,'factors':intel.explain(MODEL,row)})
    if path=='/api/data'   and self.command=='GET':
     rows=[dict(r) for r in c.execute('SELECT * FROM tx WHERE user_id=? ORDER BY day DESC,id DESC',(u,))]; return self.send({'transactions':rows,'metrics':METRICS,'refunds':[dict(r) for r in c.execute('SELECT * FROM refunds WHERE user_id=? ORDER BY id DESC',(u,))],'audit':[dict(r) for r in c.execute('SELECT * FROM audit WHERE user_id=? ORDER BY id DESC',(u,))]})
    return self.send({'error':'Not found'},404)
  except sqlite3.IntegrityError: self.send({'error':'Email already registered'},409)
  except (ValueError,KeyError,AssertionError,ArithmeticError,TypeError) as e: self.send({'error':str(e) or 'Invalid input'},400)
if __name__=='__main__':
 init(); upgrade(); print('FinGuard running at http://127.0.0.1:8000'); ThreadingHTTPServer(('127.0.0.1',8000),Handler).serve_forever()
