import network_guard
import ast
from datetime import datetime, timezone, timedelta
from pathlib import Path
from types import SimpleNamespace as N
source=ast.parse(Path('api/main.py').read_text())
f=next(n for n in source.body if isinstance(n,ast.FunctionDef) and n.name=='comparison')
f.decorator_list=[];f.returns=None;f.args.defaults=[]
for a in f.args.args:a.annotation=None
class Expr:
 def __eq__(self,other):return self
 def asc(self):return self
class Price:product_id=store_id=observed_at=Expr()
class Store:pass
store=N(id=1,name='Synthetic store',kind='nearby',retailer_key=None)
product=N(id=1,upc='123',name='Synthetic product',brand=None,category=None,image_url=None)
rows=[]
class Query:
 def __init__(self,data):self.data=data
 def filter(self,*a):return self
 def order_by(self,*a):return self
 def all(self):return self.data
class DB:
 def query(self,model):return Query([store] if model is Store else rows)
ns=dict(Store=Store,Price=Price,timezone=timezone,
        _get_or_fetch_product=lambda *a:product,
        svc=N(days_ago=lambda n:datetime.now(timezone.utc)-timedelta(days=n),
              affiliate_link=lambda *a:dict(url=None,is_affiliate=False)))
exec(compile(ast.Module(body=[f],type_ignores=[]),'api/main.py','exec'),ns)
checks=0
for origin in ['seed','user','api',None]:
 rows[:]=[N(price=3.5,observed_at=datetime.now(timezone.utc),source=origin)]*40
 for seen in [None,10.0]:
  result=ns['comparison']('123',seen,DB());offer=result['offers'][0]
  assert offer['source']==(origin or 'unknown')
  assert offer['is_demo']==(origin=='seed') and offer['verification']=='unverified'
  assert offer['observed_at'].endswith('+00:00')
  assert result['fairness']['verdict']=='unknown' and result['fairness']['confidence']=='low'
  assert result['fairness']['reference_store'] is None and result['best_nearby'] is None
  assert result['history_30d']=={}
  checks+=1
rows.clear();assert ns['comparison']('123',None,DB())['fairness']['verdict']=='unknown';checks+=1
print(f'{checks} synthetic comparison cases passed; exact source function with stub query layer')
