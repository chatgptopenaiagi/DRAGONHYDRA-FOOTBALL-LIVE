"""Verify downloaded assets against the release digest manifest."""
from pathlib import Path
import hashlib,sys
def main(folder):
    rows=(folder/"SHA256SUMS.txt").read_text().splitlines()
    for line in rows:
        digest,name=line.split("  ",1)
        if name!=Path(name).name:raise ValueError("Unexpected path")
        with (folder/name).open("rb") as f:
            if hashlib.file_digest(f,"sha256").hexdigest()!=digest:raise ValueError(name)
    print(len(rows),"asset hashes verified")
if __name__=="__main__":main(Path(sys.argv[1]))

