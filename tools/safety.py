"""Inspect tracked distribution inputs for credentials and private runtime payloads."""
import re,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    tracked=subprocess.check_output(["git","ls-files","-z"],cwd=ROOT).decode().split("\0")
    failures=[]
    patterns=[rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",rb"(?:gh[pousr]_|github_pat_)[a-zA-Z0-9_]{24,}",rb"sk-(?:proj-)?[A-Za-z0-9_-]{28,}"]
    for rel in filter(None,tracked):
        p=ROOT/rel
        if not p.is_file():continue
        if p.suffix.lower() in (".db",".sqlite",".sqlite3",".keystore",".gguf",".pem",".pfx") or rel.startswith((".work/","state/","dist/")):failures.append(rel)
        if any(re.search(pattern,p.read_bytes()) for pattern in patterns):failures.append(rel)
    if failures:raise SystemExit("Private release inputs: "+", ".join(failures))
    print("Repository safety checks passed")
if __name__=="__main__":main()

