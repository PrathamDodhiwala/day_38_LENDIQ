import csv, math, random, pathlib, collections, statistics, json
from scipy.optimize import brentq
D=pathlib.Path(__file__).resolve().parent; ROOT=D.parent; C=ROOT/'Day_37_CREDORA'; F=ROOT/'Day_36_FISCAL'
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
write('loan_product_master',products); P={x['product_id']:x for x in products}
rules=[('INPUT',1,'Insufficient information','Missing required fields or invalid values'),('DOC',1,'Insufficient information','Documents incomplete'),('COLLATERAL_MISSING',1,'Insufficient information','Secured product without positive collateral'),('CFADS_MISSING',1,'Insufficient information','Business CFADS unavailable'),('AMOUNT',2,'Does not meet illustrative policy','Outside inclusive product amount bounds'),('TENURE',2,'Does not meet illustrative policy','Outside inclusive tenure bounds'),('RATE',2,'Does not meet illustrative policy','Outside indicative rate range'),('INCOME',2,'Does not meet illustrative policy','Income below product minimum'),('FOIR',2,'Does not meet illustrative policy','FOIR above product cap'),('BUFFER',2,'Does not meet illustrative policy','Disposable income below 10000 INR'),('LTV',2,'Does not meet illustrative policy','Gross LTV above product cap'),('DSCR',2,'Does not meet illustrative policy','Business annual CFADS / annual total debt service below minimum'),('HISTORY',3,'Requires manual review','Credit history under 12 months'),('DELINQUENCY',3,'Requires manual review','Any previous delinquency'),('DEFAULT',3,'Requires manual review','Any previous default'),('PD',3,'Requires manual review','Illustrative PD above 10%')]
rr=write('underwriting_policy_rules',[dict(code=a,priority=b,status=c,condition=d,override='Human review; evidence and rationale required') for a,b,c,d in rules]);write('policy_reason_codes',rr)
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
rng=random.Random(38026); source=read(D/'source_credora_borrowers.csv') if (D/'source_credora_borrowers.csv').exists() else read(C/'borrower_dataset.csv'); chosen=rng.sample(source,5000); write('borrower_dataset',chosen)
apps=[]; aff=[]; pol=[]
for i,b in enumerate(chosen):
 p=products[i%6]; I=float(b['annual_income_inr'])/12; A=float(b['loan_amount_inr']); r=float(b['annual_rate']); n=int(b['tenure_months']); secured=p['secured']; coll=float(b['collateral_value_inr']) if secured else 0; d=int(b['previous_delinquencies']); default=int(b['previous_defaults']); util=float(b['credit_utilisation']); pd=min(.65,.015+.025*d+.10*default+.035*util); haircut=.25; ead=A; recovery=min(A,coll*(1-haircut)); lgd=1-(recovery+(A-recovery)*.12)*.95/1.1/A
 a=dict(application_id=f'U{i+1:05}',borrower_id=b['borrower_id'],application_date=b['application_date'],product_id=p['product_id'],requested_amount_inr=A,tenure_months=n,annual_rate=r,monthly_income_inr=I,annual_income_inr=float(b['annual_income_inr']),existing_obligations_inr=float(b['existing_monthly_obligations_inr']),living_expenses_inr=float(b['living_expenses_inr']),employment_months=int(b['employment_months']),business_history_months=None,credit_history_months=int(b['credit_history_months']),credit_utilisation=util,previous_delinquencies=d,previous_defaults=default,collateral_inr=coll,collateral_haircut=haircut,pd=pd,lgd=lgd,ead_inr=ead,annual_cfads_inr=None,documentation_complete=rng.random()>.08)
 z=assess(a); apps.append({**a,**z});aff.append(dict(application_id=a['application_id'],**z));pol.append(dict(application_id=a['application_id'],assessment=z['assessment'],reason_codes=z['reason_codes']))
write('loan_applications',apps);write('expected_affordability',aff);write('expected_policy_assessments',pol)
base=dict(application_id='DEMO',product_id='VL',monthly_income_inr=60000,existing_obligations_inr=15000,living_expenses_inr=20000,requested_amount_inr=300000,annual_rate=.12,tenure_months=36,collateral_inr=400000,credit_history_months=48,previous_delinquencies=0,previous_defaults=0,pd=.05,documentation_complete=True,annual_cfads_inr=None)
sc_specs=[('standard',.12,36,{}),('zero_interest',0,36,{}),('fixed',.12,36,{}),('floating',.12,36,{'reset':(13,.14)}),('partial_prepayment',.12,36,{'pre':50000,'pre_month':12}),('full_prepayment',.12,36,{'pre':300000,'pre_month':12}),('moratorium_serviced',.12,36,{'mor':3}),('moratorium_capitalised',.12,36,{'mor':3,'capital':True}),('balloon',.12,36,{'balloon':100000}),('interest_only',.12,36,{'io':True})];sched=[]; summaries=[]
for name,r,n,kw in sc_specs:
 s=schedule(name,300000,r,n,**kw);sched+=s; summaries.append(dict(case=name,principal_inr=300000,months=len(s),first_payment_inr=s[0]['total_payment_inr'],total_repayment_inr=sum(x['total_payment_inr'] for x in s),total_interest_inr=sum(x['interest_accrued_inr'] for x in s),upfront_fee_inr=3000,apr=apr(300000,3000,s),closing_principal_inr=s[-1]['closing_principal_inr']))
write('expected_amortisation',sched);write('expected_apr',summaries);write('prepayment_scenarios',[dict(case='partial_prepayment',month=12,amount_inr=50000),dict(case='full_prepayment',month=12,amount_inr=300000)]);write('expected_prepayment_results',[x for x in summaries if 'prepayment' in x['case']]);write('moratorium_scenarios',[dict(case='moratorium_serviced',months=3,capitalise=False),dict(case='moratorium_capitalised',months=3,capitalise=True)]);write('expected_moratorium_results',[x for x in summaries if 'moratorium' in x['case']])
def profit(a,s):
 A=a['requested_amount_inr']; fee=A*P[a['product_id']]['fee_rate']; bal=sum(x['opening_principal_inr'] for x in s)/12; interest=sum(x['interest_accrued_inr'] for x in s); rec=min(A,a['collateral_inr']*.75) if P[a['product_id']]['secured'] else 0; lgd=1-(rec+(A-rec)*.12)*.95/1.1/A; el=a['pd']*lgd*A; funding=bal*.07; op=bal*.02; capital=bal*.018; net=interest+fee-funding-op-capital-el
 return dict(interest_income_inr=interest,fee_income_inr=fee,funding_cost_inr=funding,operating_cost_inr=op,capital_cost_inr=capital,lgd=lgd,ead_inr=A,expected_loss_inr=el,net_contribution_inr=net,risk_adjusted_return_proxy=net/(bal*.12) if bal else None,break_even_rate_proxy=(funding+op+capital+el-fee)/bal if bal else None)
offers=[]; profits=[]
for name,changes in [('Requested',{}),('Reduced amount',{'requested_amount_inr':250000}),('Shorter tenure',{'tenure_months':24}),('Longer tenure',{'tenure_months':60}),('Lower rate',{'annual_rate':.10}),('Higher down payment',{'requested_amount_inr':240000}),('Additional collateral',{'collateral_inr':500000}),('Partial prepayment',{}),('Unsecured alternative',{'product_id':'PL','annual_rate':.15,'collateral_inr':0})]:
 a={**base,**changes};s=schedule(name,a['requested_amount_inr'],a['annual_rate'],a['tenure_months'],**({'pre':50000,'pre_month':12} if name=='Partial prepayment' else {})); z=assess(a); pr=profit(a,s);fee=pr['fee_income_inr']; offers.append(dict(offer=name,**a,**z,total_interest_inr=pr['interest_income_inr'],total_repayment_inr=sum(x['total_payment_inr'] for x in s),apr=apr(a['requested_amount_inr'],fee,s),expected_loss_inr=pr['expected_loss_inr'],net_contribution_inr=pr['net_contribution_inr']));profits.append(dict(offer=name,**pr))
write('alternative_loan_offers',offers);write('expected_loan_profitability',profits)
corp=read(D/'source_credora_corporate_applications.csv') if (D/'source_credora_corporate_applications.csv').exists() else read(C/'corporate_applications.csv');write('corporate_loan_applications',corp); budget=read(D/'source_fiscal_master_budget.csv') if (D/'source_fiscal_master_budget.csv').exists() else read(F/'master_budget.csv'); cr=[]; cm=[]
for c in corp:
 A=float(c['loan_lakh']);r=float(c['annual_rate']);n=int(c['tenure_months']);s=schedule(c['purpose'],A,r,n); service=0; cash=[]; interest=0; principal=0
 for j,b in enumerate(budget):
  x=s[j];service+=x['total_payment_inr'];interest+=x['interest_accrued_inr'];principal+=x['principal_repayment_inr'];close=float(b['closing_cash'])-service;cash.append(close); cfads=float(b['cfo'])+float(b['interest']); ds=float(b['interest'])+float(b['repayments'])+x['total_payment_inr'];cm.append(dict(purpose=c['purpose'],month=b['month'],loan_proceeds_lakh=A if j==0 else 0,loan_funded_spend_lakh=A if j==0 else 0,new_interest_lakh=x['interest_accrued_inr'],new_principal_lakh=x['principal_repayment_inr'],cfads_proxy_lakh=cfads,total_debt_service_lakh=ds,monthly_dscr=cfads/ds,closing_cash_lakh=close,reserve_gap_lakh=max(0,75-close),funding_gap_lakh=max(0,-close)))
 cfads=sum(float(b['cfo'])+float(b['interest']) for b in budget);dscr=cfads/(120+service); cr.append(dict(purpose=c['purpose'],loan_lakh=A,existing_debt_lakh=650,annual_new_service_lakh=service,new_interest_lakh=interest,new_principal_lakh=principal,historical_cfo_lakh=72.5,forecast_cfo_lakh=cfads-60,dscr=dscr,dscr_headroom=dscr-1.25,interest_coverage=262.48/(60+interest),opening_debt_equity=(650+A)/844,ltv=A/float(c['collateral_lakh']),collateral_coverage=float(c['collateral_lakh'])/A,closing_cash_lakh=cash[-1],lowest_cash_lakh=min(cash),peak_funding_gap_lakh=max(0,-min(cash)),peak_reserve_gap_lakh=max(0,75-min(cash)),minimum_reserve_lakh=75))
write('expected_corporate_appraisals',cr);write('corporate_monthly_cashflows',cm)
stress=[];ss=[]
for name,changes,cfmult in [('Base',{},1),('Income -10%',{'monthly_income_inr':54000},1),('Income -20%',{'monthly_income_inr':48000},1),('Rate +100bp',{'annual_rate':.13},1),('Rate +200bp',{'annual_rate':.14},1),('Living expense inflation',{'living_expenses_inr':24000},1),('Additional debt',{'existing_obligations_inr':20000},1),('Collateral decline',{'collateral_inr':300000},1),('Corporate CFO deterioration',{},.75),('Combined severe',{'monthly_income_inr':48000,'annual_rate':.14,'living_expenses_inr':24000,'existing_obligations_inr':20000,'collateral_inr':300000,'pd':.10},.75)]:
 a={**base,**changes};s=schedule(name,a['requested_amount_inr'],a['annual_rate'],a['tenure_months']);z=assess(a);pr=profit(a,s);ss.append(dict(scenario=name,**{k:a[k] for k in ['monthly_income_inr','annual_rate','living_expenses_inr','existing_obligations_inr','collateral_inr','pd']},corporate_cfads_multiplier=cfmult));stress.append(dict(scenario=name,**z,expected_loss_inr=pr['expected_loss_inr'],net_contribution_inr=pr['net_contribution_inr'],corporate_machinery_dscr_proxy=cr[1]['dscr']*cfmult))
write('stress_scenario_assumptions',ss);write('expected_stress_results',stress)
# constrained discrete comparison: 300k required, vehicle, no collateral changes, choose rates 10-12% and months 12-84
feas=[]
for n in range(12,85):
 for r in [.10,.11,.12]:
  a={**base,'tenure_months':n,'annual_rate':r};z=assess(a)
  if z['assessment']=='Meets illustrative policy':feas.append(dict(months=n,annual_rate=r,emi_inr=z['emi_inr'],total_interest_inr=z['emi_inr']*n-300000))
feas.sort(key=lambda x:x['total_interest_inr']);write('financing_optimisation',feas)
# tests: distinct numeric checkpoints + edge status
v=[]
def test(name,inputs,formula,expected,tol=1e-6):v.append(dict(test_id=f'T{len(v)+1:03}',test=name,inputs=str(inputs),formula=formula,expected=expected,tolerance=tol,actual='',status='Pending'))
s0=[x for x in sched if x['case']=='standard'];z=assess(base)
for k in ['emi_inr','dti','foir','disposable_income_inr','repayment_capacity_inr','max_affordable_emi_inr','max_affordable_principal_inr','ltv','collateral_coverage'] :test(k,base,k,z[k])
for k in ['interest_accrued_inr','principal_repayment_inr','closing_principal_inr','scheduled_payment_inr']:test('First month '+k,'300000,12%,36 months',k,s0[0][k])
for s in summaries:
 for k in ['total_interest_inr','closing_principal_inr','apr']:test(s['case']+' '+k,s['case']+'; see scenario schedule',k,s[k])
for k,val in [('monthly_income_inr',0),('tenure_months',0),('collateral_inr',0),('living_expenses_inr',-1),('documentation_complete',False),('requested_amount_inr',5000000),('previous_defaults',1),('credit_history_months',1)]:test('Policy '+k,{k:val},'assess(base with override)',assess({**base,k:val})['assessment'],0)
for x in stress:test('Stress '+x['scenario'],x['scenario'],'FOIR',x['foir'])
for x in cr:test('Corporate '+x['purpose'],x['purpose'],'annual CFADS / service',x['dscr'])
test('Optimisation', '300000; rate grid 10/11/12%; months 12-84','min feasible total interest',feas[0]['total_interest_inr']);test('Infeasible','3000000; same income and collateral','LTV and affordability','No feasible offer',0)
write('validation_cases',v)
counts=collections.Counter(x['assessment'] for x in apps); metrics=dict(counts=counts,base=z,optimisation=feas[0],corporate=cr,stress=stress,offers=offers,tests=len(v),schedules=len(sched));(D/'metrics.json').write_text(json.dumps(metrics,indent=2));print(json.dumps(dict(counts=counts,base=z,optimisation=feas[0],corporate=cr,tests=len(v),schedules=len(sched)),indent=2))
