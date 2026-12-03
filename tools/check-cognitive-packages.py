"""Verify beta.4 package identities with the same checks before and after delivery."""
import argparse
import base64
import csv
from email import message_from_bytes
import hashlib
import io
import json
from pathlib import Path
import tarfile
import zipfile


def check(folder):
    def single(pattern):
        path, = folder.glob(pattern)
        return path

    def digest(reader):
        return hashlib.file_digest(reader, "sha256").digest()

    def same(z, member, local):
        with z.open(member) as nested, local.open("rb") as outer:
            assert digest(nested) == digest(outer), member

    wheel = single("*.whl")
    with zipfile.ZipFile(wheel) as z:
        meta, = (n for n in z.namelist() if n.endswith(".dist-info/METADATA"))
        assert message_from_bytes(z.read(meta))["Version"] == "0.1.0b5"
        record, = (n for n in z.namelist() if n.endswith(".dist-info/RECORD"))
        for name, value, size in csv.reader(io.StringIO(z.read(record).decode())):
            if name == record: continue
            with z.open(name) as f: actual = base64.urlsafe_b64encode(digest(f)).rstrip(b"=").decode()
            assert value == "sha256="+actual and z.getinfo(name).file_size == int(size), name
    with tarfile.open(single("*.tar.gz")) as archive:
        name = "dragonhydra_football_live-0.1.0b5/PKG-INFO"
        assert message_from_bytes(archive.extractfile(name).read())["Version"] == "0.1.0b5"
    portable = single("*-portable.zip")
    with zipfile.ZipFile(portable) as z:
        prefix = "DragonHydraFootballLive/"
        manifest = json.loads(z.read(prefix+"FILES-SHA256.json"))
        assert set(z.namelist()) == {prefix+n for n in manifest} | {prefix+"FILES-SHA256.json"}
        for name, expected in manifest.items():
            with z.open(prefix+name) as f: assert digest(f).hex() == expected, name
        package = json.loads(z.read(prefix+"browser/resources/app/package.json"))
        assert package["version"] == "0.1.0-beta.5"
        assert {"browser/electron.exe","browser/resources/app/main.cjs","browser/resources/app/codex.cjs","dhfl-runtime.exe"} <= manifest.keys()
    python = single("*-python-offline.zip")
    with zipfile.ZipFile(python) as z: same(z,"wheels/"+wheel.name,wheel)
    with zipfile.ZipFile(single("*-complete-offline-pack.zip")) as z:
        for local in (portable,single("*.apk"),python): same(z,local.name,local)
        assert {"xampp/api/v1/index.php","xampp/api/v1/openapi.json","docs/COGNITIVE-BROWSER.md"} <= set(z.namelist())
        assert all("local-config.php" not in n and not n.startswith(".work/") for n in z.namelist())
    return {"desktop_files":len(manifest),"electron":package["devDependencies"]["electron"],"wheel_record":"PASS","offline_nested":"PASS","sdist":"PASS"}


if __name__ == "__main__":
    args=argparse.ArgumentParser()
    args.add_argument("folder",type=Path)
    print(json.dumps(check(args.parse_args().folder)))
