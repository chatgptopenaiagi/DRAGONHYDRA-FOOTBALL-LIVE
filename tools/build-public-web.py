"""Assemble independent PHP hosting and static download distributions."""
import argparse
import re
import shutil
import zipfile
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "public-web"
FILES = [
    "README.md", "deployment/configure.php", "deployment/environment.example",
    "migrations/001-mysql.sql", "migrations/001-sqlite.sql", "server/storage.php",
    "server/import.php", "server/refresh.py", "www/api/fixtures.php", "www/config.json",
    "www/matches/index.html", "www/assets/reader.js", "www/index.html", "www/release.json",
    "www/assets/product.css", "www/assets/downloads.js", "www/assets/match-centre.png",
    "www/assets/football.ico",
]
STATIC = ["index.html", "release.json", "assets/product.css", "assets/downloads.js",
          "assets/match-centre.png", "assets/football.ico"]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--pages", type=Path, required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9]+[.][0-9]+[.][0-9]+-beta[.][0-9]+", args.version):
        parser.error("Expected a prerelease version")
    for target in (args.bundle, args.pages):
        if target.exists() and any(target.iterdir()):
            parser.error(f"Choose a fresh output directory: {target}")
    args.out.mkdir(exist_ok=True, parents=True)
    archive = args.out / f"DRAGONHYDRA-Football-Live-{args.version}-public-web.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as package:
        for rel in FILES:
            source = SOURCE / rel
            target = args.bundle / rel
            target.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(source, target)
            package.write(target, rel)
    for rel in STATIC:
        source = args.bundle / "www" / rel
        target = args.pages / rel
        target.parent.mkdir(exist_ok=True, parents=True)
        if rel == "index.html":
            html = re.sub(r'<a href="matches/" data-hosted-reader>Match centre</a>', "", source.read_text(encoding="utf-8"))
            target.write_text(html, encoding="utf-8")
        else:
            shutil.copyfile(source, target)
    (args.pages / ".nojekyll").touch()

if __name__ == "__main__":
    main()
