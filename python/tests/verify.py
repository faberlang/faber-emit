#!/usr/bin/env python3
"""Exercise HIR 161, package dispatch, build, and explicit refusals."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "target/faber-emit-python"
FABER = os.environ.get("FABER", "faber")


def run(*cmd, data=None, env=None, status=0):
    result = subprocess.run(cmd, input=data, capture_output=True, text=True,
                            env=env, timeout=60)
    assert result.returncode == status, (cmd, result.returncode, result.stderr)
    return result


def refuse(doc):
    result = run(PLUGIN, "emit", data=doc, status=2)
    assert result.stdout == ""
    assert json.loads(result.stderr)["issue"] == "python_unsupported"


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    caps = json.loads(run(PLUGIN, "capabilities").stdout)
    assert caps["schema_versions"] == {"hir": 161}
    assert caps["supports_package"] and caps["supports_build"]
    assert caps["distinct_build_verb"] and not caps["supports_run"]
    source = root / "main.fab"
    source.write_text('''import from "norma:console"
fn greeting() → string { return "hello" }
main { console.out ⇇ "§\\n"(greeting()) }
''')
    hir = run(FABER, "emit", "--target", "hir", source).stdout
    code = run(PLUGIN, "emit", data=hir).stdout
    script = root / "program.py"
    script.write_text(code)
    assert run("python3", script).stdout == "hello\n"
    assert run(FABER, "run", source).stdout == "hello\n"
    assert run(PLUGIN, "build", data=hir).stdout == code
    scalar = root / "scalar.fab"
    scalar.write_text("fn twice(int n) → int { return n * 2 }\nmain { let int x ← twice(21) }\n")
    scalar_hir = run(FABER, "emit", "--target", "hir", scalar).stdout
    scalar_script = root / "scalar.py"
    scalar_script.write_text(run(PLUGIN, "emit", data=scalar_hir).stdout)
    check = "import runpy,sys; m=runpy.run_path(sys.argv[1]); assert m['fab_4096'](21)==42"
    run("python3", "-c", check, scalar_script)
    refuse(hir.replace("(header 161 ", "(header 999 ", 1))
    refuse(hir + hir)
    refuse(hir.replace("+++ sexp hir sha256:", "+++ sexp hir sha256:bad", 1))
    refuse("+++ sexp hir\n(artifact)")
    unsupported = root / "unsupported.fab"
    unsupported.write_text('main { let float x ← 1.5 }\n')
    refuse(run(FABER, "emit", "--target", "hir", unsupported).stdout)

    # Probe dispatch without assuming the compiler has released this target.
    caps["target"] = "pyprobe"
    probe = root / "faber-emit-pyprobe"
    probe.write_text('''#!/bin/sh
set -eu
if [ "$1" = capabilities ]; then
  printf '%s\\n' "$CAPS"
elif [ "$#" = 2 ]; then
  cp -R "$2" "$CAPTURE"
  exec "$PLUGIN" "$1" "$2"
else
  exec "$PLUGIN" "$1"
fi
''')
    probe.chmod(0o755)
    env = dict(os.environ, PATH=str(root) + os.pathsep + os.environ["PATH"],
               CAPS=json.dumps(caps), PLUGIN=str(PLUGIN), CAPTURE=str(root / "bundle"))
    package = root / "package"
    (package / "src").mkdir(parents=True)
    (package / "faber.toml").write_text('[package]\nname = "sample"\n[paths]\nsource = "src"\nentry = "main.fab"\n')
    (package / "src/main.fab").write_text(source.read_text())
    emitted = run(FABER, "emit", "--package", "--target", "pyprobe", package, env=env)
    assert emitted.stdout == code
    assert run(PLUGIN, "emit", root / "bundle").stdout == code
    assert run(PLUGIN, "build", root / "bundle").stdout == code
    metadata = root / "bundle/package.json"
    package_data = json.loads(metadata.read_text())
    package_data["modules"].append(package_data["modules"][0])
    metadata.write_text(json.dumps(package_data))
    refused = run(PLUGIN, "emit", root / "bundle", status=2)
    assert not refused.stdout and json.loads(refused.stderr)["issue"] == "python_unsupported"
    # Capture only once; the build probe does not need to preserve a second bundle.
    env["CAPTURE"] = str(root / "build-bundle")
    result = run(FABER, "build", "--target", "pyprobe", "--out-dir", root, package, env=env)
    artifact = root / "package.py"
    assert artifact.read_text() == code
    assert os.access(artifact, os.X_OK)
    assert run(artifact).stdout == "hello\n"
    corpus = os.environ.get("FABER_CORPUS")
    if corpus:
        for name in ["reference/case/sections/toml-faber-stdout.fab",
                     "behavior/textus/carriage-return-escape-prints-the-carriage-return/main.fab"]:
            case = Path(corpus) / name
            doc = run(FABER, "emit", "--target", "hir", case).stdout
            program = root / "corpus.py"
            program.write_text(run(PLUGIN, "emit", data=doc).stdout)
            reference = run(FABER, "run", case)
            generated = run("python3", program)
            assert generated.stdout == reference.stdout and not generated.stderr, (name, generated, reference)
        print("Two corpus cases matched the host output")
    print("HIR 161 single-file and package emit/build execution and refusals passed")
