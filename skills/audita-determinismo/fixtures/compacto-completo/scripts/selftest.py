import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXIT = {'PASS': 0, 'FAIL': 1, 'NOT_RUN': 2}
ok = True
for case in json.loads((HERE.parent / 'evals' / 'casos.json').read_text(encoding='utf-8')):
    run = subprocess.run([sys.executable, str(HERE / 'cuenta.py'), str(HERE.parent / case['archivo'])], capture_output=True)
    ok &= run.returncode == EXIT[case['espera']]
print('selftest:', 'PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)
