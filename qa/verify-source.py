from pathlib import Path
import hashlib,json,sys
repo=Path(__file__).resolve().parents[1]
manifest=json.loads((repo/'qa/evidence/2026-12-10/source-hashes.json').read_text())
failures=[]
for relative,expected in manifest['source_files'].items():
 path=repo/relative
 if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=expected:failures.append(relative)
print(json.dumps({'recorded_files':len(manifest['source_files']),'mismatches':failures},indent=2))
sys.exit(bool(failures))
