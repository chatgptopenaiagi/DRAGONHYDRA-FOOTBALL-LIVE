"""Check native runtime identity and relocatability across the staged distributions."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PyInstaller.archive.readers import CArchiveReader

ABIS = {"armeabi-v7a", "arm64-v8a", "x86", "x86_64"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("packages", type=Path)
    parser.add_argument("--forbid-path", action="append", type=Path, default=[])
    args = parser.parse_args()
    packages = args.packages.resolve()
    roots = [Path(__file__).resolve().parents[1], Path.home(), *args.forbid_path]
    needles = {form.encode(encoding).lower() for root in roots
               for form in (root.as_posix(), str(root).replace("/", "\\"))
               for encoding in ("utf-8", "utf-16le")}

    def check(name, content):
        lower = content.lower()
        if any(value in lower for value in needles):
            raise ValueError(f"Build machine path embedded in {name}")

    def single(pattern):
        path, = packages.glob(pattern)
        return path

    with ZipFile(single("*.apk")) as apk, ZipFile(single("*.aar")) as binding:
        android = {name for name in apk.namelist() if name.startswith("lib/")}
        expected = {f"lib/{abi}/libgojni.so" for abi in ABIS}
        if android != expected:
            raise ValueError("Unexpected Android native payload")
        for name in sorted(expected):
            data = apk.read(name)
            if data != binding.read("jni/" + name.removeprefix("lib/")):
                raise ValueError(f"{name} differs from the binding")
            check(name, data)
        if any(name.lower().endswith(".exe") for name in apk.namelist()):
            raise ValueError("Unexpected Windows executable in APK")

    portable = single("*windows-x64-portable.zip")
    setup = CArchiveReader(str(single("*windows-x64-setup.exe")))
    payload, = (key for key in setup.toc if key.replace("\\", "/").endswith("/portable.zip"))
    if setup.extract(payload) != portable.read_bytes():
        raise ValueError("Installed and portable payloads differ")
    with TemporaryDirectory() as folder, ZipFile(portable) as files:
        helper, = (name for name in files.namelist() if name.endswith("/dhfl-runtime.exe"))
        native = files.read(helper)
        if native != single("dhfl-runtime.exe").read_bytes():
            raise ValueError("Windows native helper differs")
        check(helper, native)
        launcher, = (name for name in files.namelist() if name.endswith("/DragonHydraFootballLive.exe"))
        exe = Path(folder) / "launcher.exe"
        exe.write_bytes(files.read(launcher))
        archive = CArchiveReader(str(exe))
        for name in archive.toc:
            check(name, archive.extract(name))
            if name.lower().endswith("direct_url.json"):
                raise ValueError("Build environment distribution metadata in launcher")
    print(json.dumps({"abis": sorted(ABIS), "apk_matches_aar": True,
                      "installer_matches_portable": True, "private_build_paths": 0,
                      "native_sha256": hashlib.sha256(native).hexdigest()}))


if __name__ == "__main__":
    main()
