import datetime as dt
from collections import defaultdict
import numpy as np
GATEWAYS=['Razorpay','Cashfree','PayU']
def routing(rows, offline=None):
 out=[]
 for g in GATEWAYS:
  r=[x for x in rows if x['gateway']==g and x['status']!='Pending']; wins=sum(x['status']=='Success' for x in r)
  out.append(dict(gateway=g,available=g!=offline,samples=len(r),score=round(100*(wins+1)/(len(r)+2),2)))
 return sorted(out,key=lambda x:(x['available'],x['score']),reverse=True)
def reconcile(rows,refunds,mismatch=False):
 out=[]
 for g in GATEWAYS:
  gross=sum(x['amount'] for x in rows if x['gateway']==g and x['status']=='Success'); ids={x['id'] for x in rows if x['gateway']==g}; returned=sum(x['amount'] for x in refunds if x['tx_id'] in ids); fee=(gross*2+50)//100; expected=gross-fee-returned; actual=expected-(250000 if mismatch and g=='Razorpay' else 0)
  out.append(dict(gateway=g,gross=gross,refunds=returned,fee=fee,expected=expected,statement=actual,difference=actual-expected))
 return out
def forecast(rows):
 today=dt.date.today(); days=[str(today-dt.timedelta(days=i)) for i in range(29,-1,-1)]; values=np.array([sum(x['amount'] for x in rows if x['day']==d and x['status']=='Success') for d in days],dtype=float)
 errors=[abs(values[i]-values[i-7:i].mean()) for i in range(7,30)]; avg=values[-7:].mean(); return dict(mae=round(float(np.mean(errors))),daily=[round(float(avg))]*30,history=values.tolist())
def explain(model,row):
 x=np.array([[row['amount']/100,row['velocity'],row['failures']]],dtype=float); base=float(model.predict_proba(x)[0,1]); out=[]
 for i,(name,value) in enumerate(zip(['Amount','Attempts','Failures'],[1500,1,0])):
  z=x.copy(); z[0,i]=value; out.append(dict(feature=name,delta=round(100*(base-float(model.predict_proba(z)[0,1])),1)))
 return out
