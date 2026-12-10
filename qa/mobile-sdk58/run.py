from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile
REPO=Path(__file__).resolve().parents[2]
IGNORE=shutil.ignore_patterns('.env','.env.*','node_modules','.expo','__pycache__','*.pyc','*.db','*.sqlite','ios','android','dist')

parser=argparse.ArgumentParser(description='Verify a temporary copy with the locked SDK58 QA runtime; no native build.')
parser.add_argument('--prepare-only',action='store_true')
args=parser.parse_args();here=Path(__file__).resolve().parent
stage=Path(tempfile.mkdtemp(prefix='fair-mobile-sdk58-qa-'));app=stage/'app'
shutil.copytree(REPO/'mobile-demo',app,ignore=IGNORE)
shutil.copy2(here/'package.json',app/'package.json')
shutil.copy2(here/'verify-react-lifecycle.cjs',stage/'verify-react-lifecycle.cjs')
print('Isolated evidence directory:',stage,flush=True)
if args.prepare_only:sys.exit(0)
if not (here/'node_modules/typescript/bin/tsc').is_file():
 raise SystemExit('Install the locked QA dependencies first: npm ci --ignore-scripts --no-audit --no-fund --prefix qa/mobile-sdk58')
(app/'node_modules').symlink_to(here/'node_modules',target_is_directory=True)
env=os.environ.copy();env.update({'EXPO_NO_TELEMETRY':'1','CI':'1'})
jobs=[('typecheck',['node','--max-old-space-size=1536',str(here/'node_modules/typescript/bin/tsc'),'--noEmit'],90),('expo-compatibility',['node',str(here/'node_modules/expo/bin/cli'),'install','--check'],30),('react-lifecycle',['node',str(stage/'verify-react-lifecycle.cjs')],60)]
results={}
for name,command,timeout in jobs:
 try:
  with (stage/(name+'.txt')).open('w') as out:r=subprocess.run(command,cwd=app,env=env,stdout=out,stderr=subprocess.STDOUT,timeout=timeout)
  results[name]={'exit':r.returncode}
 except subprocess.TimeoutExpired:results[name]={'exit':None,'error':'Timed out; subprocess killed and reaped'}
 print(name,results[name],flush=True)
(stage/'run-results.json').write_text(json.dumps(results,indent=2)+'\n')
raise SystemExit(any(x.get('exit')!=0 for x in results.values()))
