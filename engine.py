import csv, math, random, pathlib, collections, statistics, json
from scipy.optimize import brentq
D=pathlib.Path(__file__).resolve().parents[1]/'reference'/'Day_38_LENDIQ'; ROOT=D.parent; C=ROOT/'Day_37_CREDORA'; F=ROOT/'Day_36_FISCAL'
def read(p):
 with open(p,newline='') as f:return list(csv.DictReader(f))
def write(name,rows):
 with open(D/(name+'.csv'),'w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 return rows
def emi(p,r,n):
 if p<0 or r<0 or n<=0:raise ValueError('invalid terms')
 return p/n if r==0 else p*(r/12)/(1-(1+r/12)**-n)
def pv(e,r,n):return e*n if r==0 else e*(1-(1+r/12)**-n)/(r/12)
products=[]
for id,name,lo,hi,mn,mx,rl,rh,fee,ltv,foir,dscr,inc in [('PL','Personal',50000,2000000,12,60,.10,.22,.02,0,.45,0,25000),('HL','Housing',300000,20000000,60,360,.075,.12,.01,.8,.5,0,35000),('VL','Vehicle',100000,3000000,12,84,.085,.16,.01,.8,.45,0,30000),('SME','SME business',100000,15000000,12,84,.10,.20,.015,0,.5,1.25,40000),('WC','Working capital',100000,20000000,6,36,.10,.18,.01,.75,.5,1.25,40000),('MF','Machinery',200000,30000000,24,120,.09,.16,.01,.8,.5,1.25,40000)]:
 products.append(dict(product_id=id,product_name=name,min_amount_inr=lo,max_amount_inr=hi,min_months=mn,max_months=mx,min_rate=rl,max_rate=rh,fee_rate=fee,secured=bool(ltv),max_ltv=ltv,max_foir=foir,min_dscr=dscr,min_monthly_income_inr=inc,min_credit_history_months=12,documents='Identity/CDD; income; obligations'+('; business financials and CFADS' if dscr else '')+('; collateral valuation/title' if ltv else ''),repayment='Monthly reducing balance',prepayment='Zero fee in simulation; verify applicable contract/law',exception='Manual review only; no override of missing evidence'))
P={x['product_id']:x for x in products}
rules=[('INPUT',1,'Insufficient information','Missing required fields or invalid values'),('DOC',1,'Insufficient information','Documents incomplete'),('COLLATERAL_MISSING',1,'Insufficient information','Secured product without positive collateral'),('CFADS_MISSING',1,'Insufficient information','Business CFADS unavailable'),('AMOUNT',2,'Does not meet illustrative policy','Outside inclusive product amount bounds'),('TENURE',2,'Does not meet illustrative policy','Outside inclusive tenure bounds'),('RATE',2,'Does not meet illustrative policy','Outside indicative rate range'),('INCOME',2,'Does not meet illustrative policy','Income below product minimum'),('FOIR',2,'Does not meet illustrative policy','FOIR above product cap'),('BUFFER',2,'Does not meet illustrative policy','Disposable income below 10000 INR'),('LTV',2,'Does not meet illustrative policy','Gross LTV above product cap'),('DSCR',2,'Does not meet illustrative policy','Business annual CFADS / annual total debt service below minimum'),('HISTORY',3,'Requires manual review','Credit history under 12 months'),('DELINQUENCY',3,'Requires manual review','Any previous delinquency'),('DEFAULT',3,'Requires manual review','Any previous default'),('PD',3,'Requires manual review','Illustrative PD above 10%')]

status={a:(b,c) for a,b,c,d in rules}
def assess(a):
 p=P[a['product_id']]; I=a['monthly_income_inr']; O=a['existing_obligations_inr']; L=a['living_expenses_inr']; A=a['requested_amount_inr']; n=a['tenure_months']; r=a['annual_rate']; C=a['collateral_inr']; cf=a.get('annual_cfads_inr'); codes=[]
 if any(v is None for v in [I,O,L,A,n,r]) or min(I,O,L,A,r)<0 or I==0 or n<=0 or A<=0:return dict(assessment='Insufficient information',reason_codes='INPUT')
 e=emi(A,r,n); fo=(O+e)/I; disp=I-O-L-e; maxe=max(0,min(p['max_foir']*I-O,I-O-L-10000)); ltv=A/C if p['secured'] and C>0 else None; ds=cf/(12*(O+e)) if cf is not None and p['min_dscr'] else None
 for cond,code in [(not a['documentation_complete'],'DOC'),(p['secured'] and C<=0,'COLLATERAL_MISSING'),(p['min_dscr']>0 and cf is None,'CFADS_MISSING'),(not p['min_amount_inr']<=A<=p['max_amount_inr'],'AMOUNT'),(not p['min_months']<=n<=p['max_months'],'TENURE'),(not p['min_rate']<=r<=p['max_rate'],'RATE'),(I<p['min_monthly_income_inr'],'INCOME'),(fo>p['max_foir']+1e-10,'FOIR'),(disp<10000-1e-8,'BUFFER'),(ltv is not None and ltv>p['max_ltv']+1e-10,'LTV'),(ds is not None and ds<p['min_dscr'],'DSCR'),(a['credit_history_months']<12,'HISTORY'),(a['previous_delinquencies']>0,'DELINQUENCY'),(a['previous_defaults']>0,'DEFAULT'),(a['pd']>.1,'PD')]:
  if cond:codes.append(code)
 st=min((status[c] for c in codes),default=(4,'Meets illustrative policy'))[1]
 return dict(emi_inr=e,dti=O/I,foir=fo,disposable_income_inr=disp,repayment_capacity_inr=I-O-L,max_affordable_emi_inr=maxe,max_affordable_principal_inr=pv(maxe,r,n),ltv=ltv,collateral_coverage=C/A if p['secured'] else None,dscr=ds,assessment=st,reason_codes=';'.join(codes))
def schedule(name,p,r,n,pre=0,pre_month=12,mor=0,capital=False,reset=None,balloon=0,io=False):
 b=p; rows=[]; cum_i=cum_p=0; payment=emi(max(0,p-balloon/(1+r/12)**n),r,n) if not io else p*r/12
 for m in range(1,n+1):
  if reset and m==reset[0]:r=reset[1];payment=emi(b,r,n-m+1)
  op=b; interest=op*r/12; cap=0; extra=0
  if m<=mor:
   paid=0 if capital else interest; cap=interest if capital else 0; principal=0
  else:
   if m==mor+1 and mor:payment=emi(b,r,n-m+1)
   paid= min(b+interest,payment) if m<n else b+interest; principal=paid-interest
   if m==pre_month:extra=min(max(0,b-principal),pre)
   if io and m<n:paid=interest;principal=0
  b=max(0,op+cap-principal-extra);cum_i+=interest;cum_p+=principal+extra
  rows.append(dict(case=name,month=m,opening_principal_inr=op,annual_rate=r,interest_accrued_inr=interest,capitalised_interest_inr=cap,scheduled_payment_inr=paid,principal_repayment_inr=principal,prepayment_inr=extra,total_payment_inr=paid+extra,closing_principal_inr=b,cumulative_interest_inr=cum_i,cumulative_principal_inr=cum_p))
  if b<1e-7:break
 assert abs(b)<1e-6 and abs(cum_p-p-sum(x['capitalised_interest_inr'] for x in rows))<1e-5
 return rows
def apr(p,fee,rows):
 net=p-fee
 q=brentq(lambda q:sum(x['total_payment_inr']/(1+q)**x['month'] for x in rows)-net,0,2) if sum(x['total_payment_inr'] for x in rows)>net+1e-8 else 0
 return (1+q)**12-1
