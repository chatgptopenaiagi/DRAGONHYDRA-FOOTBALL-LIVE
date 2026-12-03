"""Build the Go Mobile binding with versioned module metadata free of local source paths."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def build(gomobile, output):
    module_file = (ROOT / "go.mod").read_text(encoding="utf-8")
    module = next(line.split()[1] for line in module_file.splitlines() if line.startswith("module "))
    sources = [ROOT / name for name in ("go.mod", "go.sum", "manifest.go", "RUNTIME-MANIFEST.json")]
    for directory in ("native/living", "native/mobile"):
        sources.extend(sorted((ROOT / directory).glob("*.go")))
    digest = hashlib.sha256()
    for source in sources:
        digest.update(source.relative_to(ROOT).as_posix().encode() + b"\0")
        digest.update(hashlib.sha256(source.read_bytes()).digest())
    version = "v0.1.0-beta.1-repaired.1.src." + digest.hexdigest()[:16]
    # gomobile translates a main module into an absolute replace directive. Supply
    # a versioned dependency from a private file proxy so the build info is portable.
    with tempfile.TemporaryDirectory(prefix="dhfl-mobile-") as directory:
        base = Path(directory)
        proxy = base / "proxy"
        versions = proxy / module / "@v"
        versions.mkdir(parents=True)
        (versions / (version + ".mod")).write_bytes((ROOT / "go.mod").read_bytes())
        (versions / (version + ".info")).write_text(json.dumps({"Version": version, "Time": "1970-01-01T00:00:00Z"}))
        (versions / "list").write_text(version + "\n")
        with zipfile.ZipFile(versions / (version + ".zip"), "w", zipfile.ZIP_DEFLATED) as archive:
            for source in sources:
                archive.write(source, module + "@" + version + "/" + source.relative_to(ROOT).as_posix())
        host = base / "host"
        host.mkdir()
        host_mod = module_file.replace("module " + module, "module dhfl.local/bindhost", 1)
        (host / "go.mod").write_text(host_mod + f"\nrequire {module} {version}\n", encoding="utf-8")
        shutil.copyfile(ROOT / "go.sum", host / "go.sum")
        upstream = subprocess.check_output(["go", "env", "GOPROXY"], text=True).strip()
        env = dict(os.environ, GOPROXY=proxy.as_uri() + "," + upstream, GOWORK="off",
                   GONOSUMDB=",".join(filter(None, [os.environ.get("GONOSUMDB"), module])))
        subprocess.run(["go", "mod", "download", module], env=env, cwd=host, check=True)
        subprocess.run([gomobile, "bind", "-target=android", "-androidapi", "26", "-trimpath",
                        "-ldflags=-s -w", "-o", str(output), module + "/native/mobile"],
                       env=env, cwd=host, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--gomobile", default="gomobile")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    build(shutil.which(args.gomobile) or args.gomobile, args.out.resolve())
