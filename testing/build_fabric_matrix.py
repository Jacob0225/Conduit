"""Build candidate families sequentially, preserving per-family compiler logs."""
import json
import os
from pathlib import Path
import subprocess
import sys
import test_matrix as harness

root = Path(__file__).resolve().parent.parent
project = root / 'Conduit Fabric/current'
matrix = json.loads((root / 'testing/blockus-matrix.json').read_text())
evidence = root / 'testing/blockus-results'
evidence.mkdir(exist_ok=True)
selected = set(sys.argv[1:])
assemble_only = '--assemble' in selected
selected.discard('--assemble')
result_file = evidence / 'build-results.json'
results = json.loads(result_file.read_text()) if result_file.exists() else []
results = [r for r in results if any(g['id'] == r['group'] for g in matrix['groups'])]
java = next((p for p in harness.java_candidates(25) if p.is_file() and harness.java_major(p) == 25), None)
if java is None:
    raise RuntimeError('Java 25 is required to build the Fabric matrix; set JAVA_25_HOME')
for group in matrix['groups']:
    if selected and group['id'] not in selected:
        continue
    log = evidence / ('build-' + group['id'] + '.log')
    env = dict(os.environ, JAVA_HOME=str(java.resolve().parent.parent))
    with log.open('w') as out:
        run = subprocess.run(['./gradlew', 'assemble' if assemble_only else 'build', '-PcompatGroup=' + group['id']],
                             cwd=project, env=env, stdout=out, stderr=subprocess.STDOUT)
    result = dict(group=group['id'], exit_code=run.returncode, log=str(log.relative_to(root)))
    results = [r for r in results if r['group'] != group['id']] + [result]
    result_file.write_text(json.dumps(results, indent=2) + '\n')
    print(json.dumps(result), flush=True)
result_file.write_text(json.dumps(results, indent=2) + '\n')
raise SystemExit(any(r['exit_code'] for r in results))
