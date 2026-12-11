from artifact_tool import Workbook,SpreadsheetFile
from pathlib import Path
import csv,json,math
D=Path('/mnt/data/Day_38_LENDIQ'); m=json.loads((D/'metrics.json').read_text())
def read(n):
 with open(D/(n+'.csv')) as f:return list(csv.reader(f))
def cast(x):
 if x=='':return None
 try:return float(x) if '.' in x or 'e-' in x.lower() else int(x)
 except:return x
def sheet(w,name,rows):
 s=w.worksheets.add(name); n=len(rows); k=len(rows[0]); r=s.get_range_by_indexes(0,0,n,k);r.values=[rows[0]]+[[cast(x) if isinstance(x,str) else x for x in row] for row in rows[1:]];r.format.column_width=20;r.set_number_format('#,##0.00;[Red](#,##0.00);"-"'); h=s.get_range_by_indexes(0,0,1,k);h.format={'fill':'#184C52','font':{'bold':True,'color':'#FFFFFF'},'wrap_text':True,'row_height':32};s.freeze_panes.freeze_rows(1);return s
def ref(w,name,file,limit=None):
 rows=read(file);return sheet(w,name,rows[:limit+1] if limit else rows)
w=Workbook.create();s=sheet(w,'Instructions',[['Section','Description'],['Purpose','Educational underwriting, not approval'],['Inputs','Blue editable cells in EMI Calculator and Underwriting Assumptions'],['Snapshots','CSV-based sheets are static reference outputs; rerun Python for scenarios'],['Units','INR unless explicitly lakh; rates decimal'],['Source','CREDORA and FISCAL; new illustrative policies'],['Validation','Application tests pending']]);s.get_range('B:B').format.column_width=68
ref(w,'Loan Product Master','loan_product_master');ref(w,'Borrower Master','borrower_dataset',250);ref(w,'Loan Applications','loan_applications',250)
s=sheet(w,'Underwriting Assumptions',[['Parameter','Value'],['Minimum disposable INR',10000],['FOIR cap',.45],['Fee rate',.01],['Funding rate',.07],['Operating rate',.02],['Capital cost',.018],['PD',.05],['LGD',.13636363636363635],['LTV cap',.8]]);s.get_range('B2:B10').format.font.color='#0000FF'
s=sheet(w,'EMI Calculator',[['Input / output','INR / decimal'],['Principal',300000],['Annual rate',.12],['Months',36],['Monthly income',60000],['Existing obligations',15000],['Living expenses',20000],['Collateral',400000],['EMI',None],['Total interest',None],['Fee',None],['APR',None],['FOIR',None],['Disposable income',None],['Max affordable EMI',None],['Max principal',None],['LTV',None],['DTI',None]]);s.get_range('A:A').format.column_width=30;s.get_range('B2:B8').format.font.color='#0000FF';s.get_range('B9:B18').formulas=[['=IF(B4<=0,"N/M",IF(B3=0,B2/B4,B2*(B3/12)/(1-(1+B3/12)^(-B4))))'],['=B9*B4-B2'],["=B2*'Underwriting Assumptions'!B4"],['=(1+RATE(B4,-B9,B2-B11))^12-1'],['=IF(B5>0,(B6+B9)/B5,"N/M")'],['=B5-B6-B7-B9'],["=MAX(0,MIN('Underwriting Assumptions'!B3*B5-B6,B5-B6-B7-'Underwriting Assumptions'!B2))"],['=IF(B3=0,B15*B4,B15*(1-(1+B3/12)^(-B4))/(B3/12))'],['=IF(B8>0,B2/B8,"N/M")'],['=IF(B5>0,B6/B5,"N/M")']];
for i in [3,12,13,17,18]:s.get_range(f'B{i}').set_number_format('0.00%')
s=sheet(w,'Amortisation Schedules',[['Month','Opening INR','Interest INR','Payment INR','Principal INR','Closing INR']]+[[i,None,None,None,None,None] for i in range(1,361)]);fs=[]
for i in range(2,362):
 fs.append(["='EMI Calculator'!B2" if i==2 else f'=F{i-1}',f"=IF(A{i}<='EMI Calculator'!B4,B{i}*'EMI Calculator'!B3/12,0)",f"=IF(A{i}<'EMI Calculator'!B4,MIN(B{i}+C{i},'EMI Calculator'!B9),IF(A{i}='EMI Calculator'!B4,B{i}+C{i},0))",f'=D{i}-C{i}',f'=MAX(0,B{i}-E{i})'])
s.get_range('B2:F361').formulas=fs
ref(w,'Prepayment Analysis','expected_prepayment_results');ref(w,'Moratorium Analysis','expected_moratorium_results');ref(w,'Borrower Affordability','expected_affordability',250)
s=sheet(w,'Maximum Loan Eligibility',[['Metric','Value'],['Maximum EMI',None],['Maximum principal',None]]);s.get_range('B2:B3').formulas=[["='EMI Calculator'!B15"],["='EMI Calculator'!B16"]]
s=sheet(w,'Collateral Assessment',[['Metric','Value'],['LTV',None],['Coverage',None]]);s.get_range('B2:B3').formulas=[["='EMI Calculator'!B17"],["='EMI Calculator'!B8/'EMI Calculator'!B2"]]
s=sheet(w,'Credit Risk Assessment',[['Metric','Value'],['PD',None],['LGD',None],['EAD INR',None],['Expected loss INR',None]]);s.get_range('B2:B5').formulas=[["='Underwriting Assumptions'!B8"],["='Underwriting Assumptions'!B9"],["='EMI Calculator'!B2"],['=B2*B3*B4']];ref(w,'Underwriting Policy Rules','underwriting_policy_rules');ref(w,'Policy Exception Analysis','expected_policy_assessments',250);ref(w,'Corporate Credit Appraisal','expected_corporate_appraisals');ref(w,'Alternative Loan Offers','alternative_loan_offers');ref(w,'Loan Profitability','expected_loan_profitability');ref(w,'APR Calculation','expected_apr');ref(w,'Stress Testing','expected_stress_results')
s=sheet(w,'Management Dashboard',[['Assessment','Count']]+[[k,v] for k,v in m['counts'].items()]);s.get_range('A:A').format.column_width=40;ch=s.charts.add('bar',s.get_range('A1:B5'));ch.title_text='Application assessment pipeline';ch.set_position('D2','K16')
s=sheet(w,'Validation Checks',[['Check','Formula result','Reference','Difference'],['EMI',None,m['base']['emi_inr'],None],['Principal reconciliation',None,300000,None],['Closing loan balance',None,0,None],['FOIR',None,m['base']['foir'],None],['Maximum principal',None,m['base']['max_affordable_principal_inr'],None]]);s.get_range('B2:B6').formulas=[["='EMI Calculator'!B9"],["=SUM('Amortisation Schedules'!E2:E361)"],["='Amortisation Schedules'!F361"],["='EMI Calculator'!B13"],["='EMI Calculator'!B16"]];s.get_range('D2:D6').formulas=[[f'=B{i}-C{i}'] for i in range(2,7)]
sheet(w,'References',[['Source','URL']]+[[str(i),line.split('https://',1)[1].join(['https://',''])] for i,line in enumerate((D/'references.md').read_text().splitlines()) if 'https://' in line]);print(w.inspect({'kind':'table','range':'Validation Checks!A1:D6','include':'values,formulas','table_max_rows':6,'table_max_cols':4}).ndjson);print(w.inspect({'kind':'match','search_term':'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A','options':{'use_regex':True,'max_results':10}}).ndjson);SpreadsheetFile.export_xlsx(w).save(str(D/'financial_model.xlsx'))
try:w.render({'sheet_name':'EMI Calculator','range':'A1:B18','scale':1}).save('/mnt/data/lendiq_workbook_preview.png')
except Exception as e:print(e)
w=Workbook.create();s=ref(w,'Application acceptance cases','validation_cases');s.get_range('B:B').format.column_width=35;s.get_range('C:C').format.column_width=55;s.get_range('C:C').format.wrap_text=True;s.get_range('H2:H67').data_validation={'rule':{'type':'list','values':['Pending','Pass','Fail']}};SpreadsheetFile.export_xlsx(w).save(str(D/'financial_validation.xlsx'))
w=Workbook.create();rows=[['Dataset','Column','Type','Unit / convention']]
for p in sorted(D.glob('*.csv')):
 data=read(p.stem)
 for i,h in enumerate(data[0]):
  vals=[r[i] for r in data[1:] if r[i]!='']; types={type(cast(v)).__name__ for v in vals[:100]};typ='numeric' if types and types<= {'float','int'} else 'text / boolean' if vals else 'nullable';unit='INR' if '_inr' in h else 'INR lakh' if '_lakh' in h else 'decimal ratio' if any(t in h for t in ['rate','foir','dti','ltv','pd','lgd','apr']) else 'as named';rows.append([p.name,h,typ,unit])
s=sheet(w,'Data Dictionary',rows);s.get_range('A:B').format.column_width=35;SpreadsheetFile.export_xlsx(w).save(str(D/'data_dictionary.xlsx'))
