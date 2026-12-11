from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from engine import *
app=FastAPI()
def rows(name):return read(D/(name+'.csv'))
def typed(a):
 return {k:(None if v=='' else v=='True' if v in ('True','False') else float(v) if v.replace('.','',1).replace('-','',1).isdigit() else v) for k,v in a.items()}
accounts={a['application_id']:typed(a) for a in rows('loan_applications')}
@app.get('/api/data')
def data():return dict(accounts=[{k:a[k] for k in ['application_id','product_id','assessment','requested_amount_inr']} for a in accounts.values()],products=products,rules=rules,offers=rows('alternative_loan_offers'),corporate=rows('expected_corporate_appraisals'),stress=rows('expected_stress_results'),optimisation=rows('financing_optimisation')[:10])
@app.get('/api/case/{id}')
def case(id:str):return accounts[id] if id in accounts else (_ for _ in ()).throw(HTTPException(404))
@app.post('/api/assess')
def calculate(a:dict):
 try:
  for k in ['monthly_income_inr','existing_obligations_inr','living_expenses_inr','requested_amount_inr','annual_rate','collateral_inr','pd','credit_history_months','previous_delinquencies','previous_defaults']:
   a[k]=float(a[k]); assert math.isfinite(a[k]) and a[k]>=0
  n=float(a['tenure_months']); assert n.is_integer() and 0<n<=600; a['tenure_months']=int(n); assert a['annual_rate']<=1 and a['pd']<=1 and isinstance(a['documentation_complete'],bool)
  if a.get('annual_cfads_inr') is not None:a['annual_cfads_inr']=float(a['annual_cfads_inr']); assert math.isfinite(a['annual_cfads_inr'])
  z=assess(a); s=schedule('current',a['requested_amount_inr'],a['annual_rate'],a['tenure_months']) if 'emi_inr' in z else []; return dict(result=z,schedule=s,apr=apr(a['requested_amount_inr'],a['requested_amount_inr']*P[a['product_id']]['fee_rate'],s) if s else None)
 except (ValueError,TypeError,KeyError,AssertionError,OverflowError):raise HTTPException(422,'Invalid financial inputs')
app.mount('/',StaticFiles(directory=D.parents[1]/'frontend',html=True),name='ui')
