from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile
REPO=Path(__file__).resolve().parents[2]
IGNORE=shutil.ignore_patterns('.env','.env.*','node_modules','.expo','__pycache__','*.pyc','*.db','*.sqlite','ios','android','dist')

parser=argparse.ArgumentParser(description='Run real ASGI/SQLite checks with two synthetic accounts in a fresh directory.')
parser.add_argument('--python',default=sys.executable,help='Python environment with the pinned API requirements installed')
parser.add_argument('--prepare-only',action='store_true')
args=parser.parse_args();here=Path(__file__).resolve().parent
stage=Path(tempfile.mkdtemp(prefix='fair-http-sqlite-qa-'))
shutil.copytree(REPO/'api',stage/'api',ignore=IGNORE)
shutil.copy2(here/'verify.py',stage/'verify.py')
print('Isolated evidence directory:',stage,flush=True)
if args.prepare_only:sys.exit(0)
try:
 with (stage/'verification.txt').open('w') as out:r=subprocess.run([args.python,'-I',str(stage/'verify.py')],cwd=stage,stdout=out,stderr=subprocess.STDOUT,timeout=60)
 result={'exit':r.returncode}
except subprocess.TimeoutExpired:result={'exit':None,'error':'Timed out; subprocess killed and reaped'}
(stage/'run-results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
raise SystemExit(result.get('exit')!=0)
