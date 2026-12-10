"""Execute exact source functions/schema with synthetic DB; no API runtime claims."""
import network_guard  # before third-party/application imports
import ast
import math
import re
import pathlib
import sys
import types
import jwt
from pydantic import BaseModel, Field, field_validator

path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else 'api/main.py')
tree = ast.parse(path.read_text())
selected = []
for node in tree.body:
    if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in {
        'valid_password', 'RegisterIn', 'current_user', 'login'}:
        if isinstance(node, ast.FunctionDef):
            node.decorator_list = []
            node.returns = None
            node.args.defaults = []
            for arg in node.args.args: arg.annotation = None
        selected.append(node)
class Denied(Exception): pass
class NoDB:
    def query(self, *args): raise AssertionError('invalid password reached database')
key = 'synthetic-only-signing-key-0123456789abcdef'
user = types.SimpleNamespace(id=1, deleted_at=None)
db = types.SimpleNamespace(get=lambda model, uid: user if uid == 1 else None)
ns = dict(math=math, re=re, jwt=jwt, JWT_SECRET=key, JWT_ALG='HS256', User=object,
          HTTPException=Denied, BaseModel=BaseModel, EmailStr=str,
          Field=Field, field_validator=field_validator)
exec(compile(ast.Module(body=selected, type_ignores=[]), str(path), 'exec'), ns)
failed = []; checks = 0
def check(label, passed):
    global checks
    checks += 1
    print(('PASS ' if passed else 'FAIL ') + label)
    if not passed: failed.append(label)
for value, expected in [('', False), ('short', False), ('1234567', False),
                        ('12345678', True), ('x'*72, True), ('x'*73, False),
                        ('é'*36, True), ('é'*37, False), ('abc\x00defgh', False)]:
    try: ns['RegisterIn'](email='synthetic@example.com', password=value); accepted=True
    except ValueError: accepted=False
    check('registration '+repr(value), accepted == expected)
for value in ['', 'short', 'x'*73, 'é'*37, 'abc\x00defgh']:
    try: ns['login']('synthetic@example.com', value, NoDB()); denied=False
    except Denied: denied=True
    except Exception: denied=False
    check('login rejects before DB '+repr(value), denied)
future=4102444800
cases=[('valid', {'sub':'1','exp':future}, True),
       ('missing exp', {'sub':'1'}, False), ('missing sub', {'exp':future}, False),
       ('expired', {'sub':'1','exp':1}, False)]
for sub in ['01','+1',' 1','1.0','0','-1','١',1,True,None,'']:
    cases.append(('subject '+repr(sub), {'sub':sub,'exp':future}, False))
for exp in [None,True,'4102444800',float('inf'),float('nan')]:
    cases.append(('expiration '+repr(exp), {'sub':'1','exp':exp}, False))
for label, payload, expected in cases:
    token=jwt.encode(payload,key,algorithm='HS256')
    try: accepted=ns['current_user'](token,db) is user
    except Denied: accepted=False
    check(label, accepted == expected)
for label, token in [('wrong signature',jwt.encode({'sub':'1','exp':future},'other-synthetic-only-key-0123456789',algorithm='HS256')),('malformed','not-a-token')]:
    try: ns['current_user'](token,db); denied=False
    except Denied: denied=True
    check(label,denied)
user.deleted_at='synthetic deletion'
try: ns['current_user'](jwt.encode({'sub':'1','exp':future},key,algorithm='HS256'),db); denied=False
except Denied: denied=True
check('deleted user',denied)
print(f'{checks-len(failed)}/{checks} focused checks passed; EmailStr substituted with str; no HTTP or hashing runtime')
sys.exit(bool(failed))
