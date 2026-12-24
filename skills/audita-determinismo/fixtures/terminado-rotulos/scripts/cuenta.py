import sys
from pathlib import Path

path = Path(sys.argv[1])
if not path.is_file():
    sys.exit(2)
rows = path.read_text(encoding='utf-8').splitlines()
print(len(rows))
sys.exit(0 if rows else 1)
