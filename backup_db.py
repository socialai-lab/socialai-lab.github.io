"""Consistent SQLite snapshot; do not share private backup files."""
import argparse, sqlite3, os
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('destination');a=p.parse_args();src=Path(a.source).resolve();dst=Path(a.destination).resolve()
if not src.is_file() or dst.exists() or src==dst:raise SystemExit('Source must exist; destination must be a new path.')
dst.parent.mkdir(parents=True,exist_ok=True)
fd=os.open(dst,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
try:
 with sqlite3.connect(src.as_uri()+'?mode=ro',uri=True) as x, sqlite3.connect(dst) as y:
  x.backup(y);check=y.execute('PRAGMA integrity_check').fetchall();assert check==[('ok',)],check
except Exception:
 dst.unlink(missing_ok=True);raise
print('Verified SQLite backup:',dst)
