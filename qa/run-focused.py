from pathlib import Path
import argparse,json,shutil,subprocess,sys,tempfile
parser=argparse.ArgumentParser(description='Run the bounded 121+19 regression assertions against an isolated source copy.')
parser.add_argument('--python',default=sys.executable)
parser.add_argument('--prepare-only',action='store_true')
args=parser.parse_args();repo=Path(__file__).resolve().parents[1]
root=Path(tempfile.mkdtemp(prefix='fair-focused-qa-'));stage=root/'candidate';stage.mkdir();(root/'evidence').mkdir()
ignore=shutil.ignore_patterns('.env','.env.*','node_modules','.expo','__pycache__','*.pyc','*.db','*.sqlite','ios','android','dist')
for name in ['api','mobile-demo','review-tests']:shutil.copytree(repo/name,stage/name,ignore=ignore)
print('Isolated evidence directory:',root,flush=True)
if args.prepare_only:sys.exit(0)
jobs=[('parser',['node','review-tests/mobile/test.mjs']),('session',['node','review-tests/mobile/session-test.mjs']),('api-session',['node','review-tests/mobile/api-session-test.mjs']),('races',['node','review-tests/mobile/race-test.mjs',str(stage)]),('auth',[args.python,'review-tests/auth-constraints.py']),('provenance',[args.python,'review-tests/provenance-test.py']),('network-guard',[args.python,'review-tests/guard-test.py'])]
results={}
for name,cmd in jobs:
 try:
  with (root/'evidence'/(name+'.txt')).open('w') as out:r=subprocess.run(cmd,cwd=stage,stdout=out,stderr=subprocess.STDOUT,timeout=60)
  results[name]={'exit':r.returncode}
 except subprocess.TimeoutExpired:results[name]={'exit':None,'error':'Timed out; subprocess killed and reaped'}
 print(name,results[name],flush=True)
(root/'results.json').write_text(json.dumps(results,indent=2)+'\n')
raise SystemExit(any(x.get('exit')!=0 for x in results.values()))
