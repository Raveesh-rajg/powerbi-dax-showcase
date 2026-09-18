"""Generate an editable PBIP/TMSL model and PBIR report from the supplied CSVs.

The JSON is source-controlled. Power BI Desktop refresh and DAX execution remain
native integration checks; this generator does not claim to perform them.
"""
import csv
import json
import argparse
from pathlib import Path

ROOT=Path(__file__).parent
BASE='https://developer.microsoft.com/json-schemas/fabric/'

def dump(path, value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2),encoding='utf-8')

def build(data_folder='REPLACE_WITH_ABSOLUTE_DATA_FOLDER', output=None):
    out=output or ROOT/'ExecutiveRevenue'
    model={'culture':'en-US','defaultPowerBIDataSourceVersion':'powerBI_V3',
           'expressions':[{'name':'DataFolder','kind':'m','expression':json.dumps(str(data_folder))+' meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]'}],
           'tables':[],'relationships':[],'roles':[]}
    integer={'sale_id','return_id','quantity','quantity_returned'}
    money={'gross_amount','discount_amount','refund_amount','unit_price','unit_cost'}
    date={'sale_date','return_date','opened_date'}
    for name in ['dim_product','dim_store','fact_sales','fact_returns']:
        with (ROOT/f'data/{name}.csv').open(newline='') as f: fields=next(csv.reader(f))
        columns=[]; types=[]
        for col in fields:
            dtype='int64' if col in integer else 'decimal' if col in money else 'dateTime' if col in date else 'string'
            columns.append({'name':col,'dataType':dtype,'sourceColumn':col,'summarizeBy':'none',**({'formatString':'yyyy-MM-dd'} if col in date else {})})
            types.append('{"'+col+'", '+('Int64.Type' if col in integer else 'Currency.Type' if col in money else 'type date' if col in date else 'type text')+'}')
        query=['let',f' Source = Csv.Document(File.Contents(DataFolder & "/{name}.csv"),[Delimiter=",",Encoding=65001,QuoteStyle=QuoteStyle.Csv]),',
               ' Headers = Table.PromoteHeaders(Source,[PromoteAllScalars=true]),',
               ' Typed = Table.TransformColumnTypes(Headers,{'+','.join(types)+'},"en-US")','in Typed']
        model['tables'].append({'name':name,'columns':columns,'partitions':[{'name':name,'mode':'import','source':{'type':'m','expression':query}}]})
    calendar='ADDCOLUMNS(CALENDAR(MIN(fact_sales[sale_date]),MAX(MAX(fact_sales[sale_date]),MAX(fact_returns[return_date]))), "Year",YEAR([Date]), "Year Month",FORMAT([Date],"yyyy-MM"))'
    model['tables'].append({'name':'dim_date','dataCategory':'Time','columns':[
        {'name':'Date','dataType':'dateTime','sourceColumn':'[Date]','type':'calculatedTableColumn','isKey':True,'formatString':'yyyy-MM-dd'},
        {'name':'Year','dataType':'int64','sourceColumn':'[Year]','type':'calculatedTableColumn'},
        {'name':'Year Month','dataType':'string','sourceColumn':'[Year Month]','type':'calculatedTableColumn'}],
        'partitions':[{'name':'dim_date','mode':'import','source':{'type':'calculated','expression':calendar}}]})
    for fact,day in [('fact_sales','sale_date'),('fact_returns','return_date')]:
        for dim,key,source in [('dim_date','Date',day),('dim_product','product_id','product_id'),('dim_store','store_id','store_id')]:
            model['relationships'].append({'name':f'{fact}_{dim}','fromTable':fact,'fromColumn':source,'toTable':dim,'toColumn':key,'fromCardinality':'many','toCardinality':'one','crossFilteringBehavior':'oneDirection'})
    measures={
      'Net Sales':'SUMX(fact_sales,fact_sales[gross_amount]-fact_sales[discount_amount])',
      'Orders':'DISTINCTCOUNT(fact_sales[sale_id])','Units Sold':'SUM(fact_sales[quantity])',
      'Total Cost':'SUMX(fact_sales,fact_sales[quantity]*RELATED(dim_product[unit_cost]))',
      'Gross Margin':'[Net Sales]-[Total Cost]','Gross Margin %':'DIVIDE([Gross Margin],[Net Sales])',
      'Refunds':'SUM(fact_returns[refund_amount])','Return Rate':'DIVIDE([Refunds],[Net Sales])',
      'Net Sales After Returns':'[Net Sales]-[Refunds]','Avg Order Value':'DIVIDE([Net Sales],[Orders])',
      'Net Sales YTD':'TOTALYTD([Net Sales],dim_date[Date])',
      'Net Sales PY':'CALCULATE([Net Sales],SAMEPERIODLASTYEAR(dim_date[Date]))',
      'Net Sales YoY %':'DIVIDE([Net Sales]-[Net Sales PY],[Net Sales PY])',
      'Net Sales Rolling 12M':'CALCULATE([Net Sales],DATESINPERIOD(dim_date[Date],MAX(dim_date[Date]),-12,MONTH))',
      'Same-Store Net Sales YoY %':'VAR startDate=EDATE(MIN(dim_date[Date]),-12) VAR eligible=FILTER(VALUES(dim_store[store_id]),CALCULATE(MIN(dim_store[opened_date]))<=startDate) VAR cur=CALCULATE([Net Sales],eligible) VAR py=CALCULATE([Net Sales PY],eligible) RETURN DIVIDE(cur-py,py)',
      'Customers':'DISTINCTCOUNT(fact_sales[customer_id])',
      'Customer Spend':'DIVIDE([Net Sales],[Customers])',
    }
    table=model['tables'][2]
    table['measures']=[{'name':n,'expression':v,'formatString':'0.0%' if '%' in n or n=='Return Rate' else '#,##0' if n in ['Orders','Units Sold','Customers'] else '$#,##0.00;($#,##0.00)','displayFolder':'Time' if 'YoY' in n or 'YTD' in n or 'PY' in n else 'Base'} for n,v in measures.items()]
    with (ROOT/'data/dim_store.csv').open(newline='') as f: regions=sorted({r['region'] for r in csv.DictReader(f)})
    for region in regions:
        model['roles'].append({'name':region,'modelPermission':'read','tablePermissions':[{'name':'dim_store','filterExpression':f'dim_store[region] = "{region}"'}]})
    dump(out/'Revenue.SemanticModel/model.bim',{'name':'Revenue','compatibilityLevel':1567,'model':model})
    dump(out/'Revenue.SemanticModel/definition.pbism',{'$schema':BASE+'item/semanticModel/definitionProperties/1.0.0/schema.json','version':'1.0','settings':{}})
    dump(out/'Revenue.pbip',{'$schema':BASE+'pbip/pbipProperties/1.0.0/schema.json','version':'1.0','artifacts':[{'report':{'path':'Revenue.Report'}}],'settings':{'enableAutoRecovery':True}})
    report=out/'Revenue.Report'
    dump(report/'definition.pbir',{'$schema':BASE+'item/report/definitionProperties/2.0.0/schema.json','version':'4.0','datasetReference':{'byPath':{'path':'../Revenue.SemanticModel'}}})
    definition=report/'definition'
    dump(definition/'version.json',{'$schema':BASE+'item/report/definition/versionMetadata/1.0.0/schema.json','version':'2.0.0'})
    dump(definition/'report.json',{'$schema':BASE+'item/report/definition/report/3.1.0/schema.json','themeCollection':{}})
    pages=[('executive','Executive','dim_date','Year Month',['Net Sales','Refunds','Gross Margin']),
           ('products','Products','dim_product','category',['Net Sales','Gross Margin %','Units Sold']),
           ('stores','Stores','dim_store','store_name',['Net Sales','Net Sales YoY %','Same-Store Net Sales YoY %']),
           ('customers','Customers','fact_sales','customer_id',['Net Sales','Orders','Avg Order Value'])]
    dump(definition/'pages/pages.json',{'$schema':BASE+'item/report/definition/pagesMetadata/1.0.0/schema.json','pageOrder':[p[0] for p in pages],'activePageName':'executive'})
    for name,label,entity,column,metrics in pages:
        page=definition/'pages'/name
        dump(page/'page.json',{'$schema':BASE+'item/report/definition/page/1.0.0/schema.json','name':name,'displayName':label,'displayOption':'FitToPage','width':1280,'height':720})
        fields=[{'Column':{'Expression':{'SourceRef':{'Entity':entity}},'Property':column}}]+[{'Measure':{'Expression':{'SourceRef':{'Entity':'fact_sales'}},'Property':metric}} for metric in metrics]
        projections=[{'field':f,'queryRef':f'{entity}.{column}' if i==0 else f'fact_sales.{metrics[i-1]}','nativeQueryRef':column if i==0 else metrics[i-1]} for i,f in enumerate(fields)]
        dump(page/'visuals/details/visual.json',{'$schema':BASE+'item/report/definition/visualContainer/2.4.0/schema.json','name':'details','position':{'x':24,'y':270,'z':1,'height':420,'width':1232},'visual':{'visualType':'tableEx','query':{'queryState':{'Values':{'projections':projections}}},'drillFilterOtherVisuals':True}})
        for i,metric in enumerate(metrics):
            dump(page/f'visuals/kpi{i}/visual.json',{'$schema':BASE+'item/report/definition/visualContainer/2.4.0/schema.json','name':f'kpi{i}','position':{'x':24+i*414,'y':24,'z':2+i,'height':210,'width':395},'visual':{'visualType':'card','query':{'queryState':{'Values':{'projections':[projections[i+1]]}}},'drillFilterOtherVisuals':True}})
    return model

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--data-folder',default='REPLACE_WITH_ABSOLUTE_DATA_FOLDER')
    args=parser.parse_args(); model=build(args.data_folder)
    print(f'Generated 4 report pages, {len(model["relationships"])} relationships and {len(model["tables"][2]["measures"])} measures. Desktop refresh is still required.')
