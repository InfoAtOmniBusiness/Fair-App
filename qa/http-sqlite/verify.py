from pathlib import Path
import os,sys,json,socket,subprocess,hashlib
root=Path(__file__).resolve().parent
os.environ.clear()
os.environ.update({'PATH':'/usr/bin:/bin','DATABASE_URL':'sqlite:///'+str(root/'isolated.db'),'JWT_SECRET_KEY':'synthetic-qa-only-20261210-not-a-real-secret','PYTHONDONTWRITEBYTECODE':'1'})
def deny(*args,**kwargs):raise AssertionError('Outbound network forbidden in isolated QA')
socket.socket.connect=deny
socket.create_connection=deny
sys.path.insert(0,str(root/'api'))
from fastapi.testclient import TestClient
import main,db,jwt
from datetime import datetime,timedelta,timezone
from sqlalchemy import select
client=TestClient(main.app,raise_server_exceptions=False)
results=[]
def check(name,cond,detail=None):
 results.append({'name':name,'pass':bool(cond),'detail':detail})
 print(('PASS ' if cond else 'FAIL ')+name,flush=True)
 if not cond:raise AssertionError(name+': '+str(detail))
def req(method,path,expected,**kwargs):
 r=getattr(client,method)(path,**kwargs)
 check(method.upper()+' '+path+' -> '+str(expected),r.status_code==expected,{'actual_status':r.status_code})
 return r
if '--restart-check' in sys.argv:
 state=json.loads((root/'synthetic-state.json').read_text())
 for label in ['a','b']:
  h={'Authorization':'Bearer '+state[label]}
  r=req('get','/api/auth/me',200,headers=h)
  check('restart identity '+label,r.json()['email']==label+'@example.com')
  rows=req('get','/api/watchlist',200,headers=h).json()
  check('restart tenant watchlist '+label,len(rows)==1 and rows[0]['target_price']==({'a':2.0,'b':3.0}[label]))
 print(json.dumps({'phase':'restart','checks':len(results),'pass':True}))
 sys.exit(0)
with db.SessionLocal() as s:
 s.add(db.Product(upc='000000000001',name='Synthetic QA product',source='synthetic-test'));s.commit()
req('get','/api/watchlist',401)
req('post','/api/auth/register',422,json={'email':'invalid-address','password':'good-password'})
for pwd in ['short','é'*37,'good-pass'+chr(0)+'tail']:
 req('post','/api/auth/register',422,json={'email':'invalid@example.com','password':pwd})
tokens={}
for label in ['a','b']:
 tokens[label]=req('post','/api/auth/register',200,json={'email':label+'@example.com','password':'synthetic-password-123'}) .json()['access_token']
req('post','/api/auth/register',409,json={'email':'a@example.com','password':'synthetic-password-123'})
req('post','/api/auth/login',401,data={'username':'a@example.com','password':'wrong-password'})
req('post','/api/auth/login',200,data={'username':'a@example.com','password':'synthetic-password-123'})
with db.SessionLocal() as s:
 u=s.query(db.User).filter_by(email='a@example.com').one()
 check('real bcrypt persisted hash',u.password_hash.startswith('$2b$') and u.password_hash!='synthetic-password-123' and main.bcrypt.verify('synthetic-password-123',u.password_hash))
 aid=u.id
ha={'Authorization':'Bearer '+tokens['a']};hb={'Authorization':'Bearer '+tokens['b']}
req('get','/api/auth/me',200,headers=ha)
for payload in [{'sub':str(aid)},{'sub':str(aid),'exp':(datetime.now(timezone.utc)-timedelta(seconds=10)).timestamp()},{'sub':True,'exp':(datetime.now(timezone.utc)+timedelta(hours=1)).timestamp()},{'sub':str(aid),'exp':True}]:
 t=jwt.encode(payload,main.JWT_SECRET,algorithm='HS256')
 req('get','/api/auth/me',401,headers={'Authorization':'Bearer '+t})
req('post','/api/watchlist',201,headers=ha,json={'upc':'000000000001','target_price':2.0})
req('post','/api/watchlist',409,headers=ha,json={'upc':'000000000001','target_price':2.0})
a_rows=req('get','/api/watchlist',200,headers=ha).json()
b_rows=req('get','/api/watchlist',200,headers=hb).json()
check('A item invisible to B',len(a_rows)==1 and b_rows==[])
req('delete','/api/watchlist/'+str(a_rows[0]['id']),404,headers=hb)
req('post','/api/watchlist',201,headers=hb,json={'upc':'000000000001','target_price':3.0})
export_a=req('get','/api/privacy/export',200,headers=ha).json()
export_b=req('get','/api/privacy/export',200,headers=hb).json()
check('export tenant isolation',export_a['account']['email']=='a@example.com' and export_a['watchlist'][0]['target_price']==2.0 and export_b['account']['email']=='b@example.com' and export_b['watchlist'][0]['target_price']==3.0)
req('post','/api/prices',401,json={'upc':'000000000001','store_name':'Synthetic QA Store','price':2.5})
req('post','/api/prices',422,headers=ha,json={'upc':'000000000001','store_name':'Synthetic QA Store','price':-1})
req('post','/api/prices',201,headers=ha,json={'upc':'000000000001','store_name':'Synthetic QA Store','price':2.5})
comparison=req('get','/api/products/by-upc/000000000001/comparison',200).json()
check('unverified observation stays unknown',comparison['fairness']['verdict']=='unknown' and comparison['best_nearby'] is None and comparison['offers'][0]['source']=='user' and comparison['offers'][0]['verification']=='unverified')
(root/'synthetic-state.json').write_text(json.dumps(tokens))
restart=subprocess.run([sys.executable,'-I',str(Path(__file__).resolve()),'--restart-check'],capture_output=True,text=True,timeout=20)
(root/'restart.log').write_text(restart.stdout+restart.stderr)
check('fresh process HTTP and SQLite persistence',restart.returncode==0,{'exit_code':restart.returncode})
req('delete','/api/auth/account',200,headers=ha)
req('get','/api/auth/me',401,headers=ha)
req('get','/api/watchlist',401,headers=ha)
req('post','/api/auth/login',401,data={'username':'a@example.com','password':'synthetic-password-123'})
check('B remains isolated after A deletion',len(req('get','/api/watchlist',200,headers=hb).json())==1)
(root/'results.json').write_text(json.dumps({'verdict':'PASS','checks':results,'scope':'Real FastAPI ASGI TestClient, SQLAlchemy SQLite file, bcrypt, Pydantic EmailStr, JWT, two synthetic accounts, fresh Python process persistence. No network listener, live APIs, customer data, PostgreSQL or native Expo.'},indent=2))
print(json.dumps({'verdict':'PASS','checks':len(results),'evidence':str(root)}))
