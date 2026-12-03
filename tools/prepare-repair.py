"""Export only committed repair sources and stamp the package and embedded Go contract."""
import argparse
import json
import subprocess
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TAG = "v0.1.0-beta.1"
RELEASE = TAG[1:]
ORIGINAL_COMMIT = "f9511b6d550a3ecd0fe40ae4e69af91277d17786"

def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()

def prepare(destination):
    historical = git("rev-parse", TAG + "^{commit}")
    if historical != ORIGINAL_COMMIT:
        raise ValueError("Historical source identity mismatch")
    commit = git("rev-parse", "HEAD")
    subprocess.run(["git", "merge-base", "--is-ancestor", "v0.1.0-beta.3", commit], cwd=ROOT, check=True)
    destination.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory() as directory:
        archive = Path(directory) / "source.zip"
        subprocess.run(["git", "archive", "--format=zip", "-o", archive, commit], cwd=ROOT, check=True)
        with zipfile.ZipFile(archive) as files:
            files.extractall(destination)
    identity = dict(release_version=RELEASE, build_revision="repair.1",
                    build_identity=RELEASE+"-repair.1", package_version=RELEASE+"-repaired.1",
                    historical_release_tag=TAG, historical_tag_commit=historical,
                    provenance_source_commit=commit)
    def write(relative, value):
        (destination / relative).write_text(json.dumps(value, indent=2)+"\n", encoding="utf-8")
    write("src/dragonhydra_football_live/data/build.json", identity)
    manifest = "RUNTIME-MANIFEST.json"
    write(manifest, dict(json.loads((destination/manifest).read_text()), **identity))
    return identity

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    print(json.dumps(prepare(parser.parse_args().destination.resolve()), indent=2))

