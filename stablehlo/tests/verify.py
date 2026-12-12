"""Run with Faber 1.36 on PATH, including its AIR and StableHLO targets."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run(*args, **kwargs):
    return subprocess.run(args, check=True, stdout=subprocess.PIPE, **kwargs).stdout


def refuse(plugin, document, reason):
    result = subprocess.run([plugin, "emit", "-"], input=document, capture_output=True)
    assert result.returncode == 2 and not result.stdout, result
    error = json.loads(result.stderr)
    assert error["kind"] == "refusal" and error["target"] == "stablehlo", error
    assert reason in error["message"], error


def verify(directory):
    run("faber", "check", ROOT, "--deny-warnings")
    run("faber", "build", ROOT, "-o", directory)
    plugin = directory / "faber-emit-stablehlo"
    info = json.loads(run(plugin, "capabilities"))
    assert info["target"] == "stablehlo" and info["output_extension"] == "mlir"
    assert info["input_tiers"] == ["air"] and info["schema_versions"] == {"air": 1}
    assert not any(info["supports_" + key] for key in ("package", "build", "run"))

    # Use a fresh name for the external route while the compiler owns stablehlo.
    alias = directory / "faber-emit-hloprobe"
    alias.write_text('''#!/bin/sh
if [ "$1" = capabilities ]; then
    faber-emit-stablehlo capabilities | sed 's/"stablehlo"/"hloprobe"/'
else
    exec faber-emit-stablehlo "$@"
fi
''')
    alias.chmod(0o755)
    env = dict(os.environ, PATH=str(directory) + os.pathsep + os.environ["PATH"])
    for name in ("backward", "control", "indexed", "learning", "numerics"):
        source = ROOT / "tests" / (name + ".fab")
        air = run("faber", "emit", "-t", "air", source)
        expected = run("faber", "emit", "-t", "stablehlo", source)
        assert b"stablehlo." in expected
        path = directory / (name + ".air")
        path.write_bytes(air)
        assert run(plugin, "emit", path) == expected, name
        assert run(plugin, "emit", "-", input=air) == expected, name
        assert run("faber", "emit", "-t", "hloprobe", source, env=env) == expected, name
        print(name, "matches on file, stdin and external discovery")

    refuse(plugin, b"+++ sexp hir\n(hir)", "missing AIR")
    refuse(plugin, air + b"\n" + air, "duplicate AIR")
    refuse(plugin, air.replace(b"+++ sexp air", b"+++ sexp air sha256:bad"), "invalid AIR marker")
    refuse(plugin, air.replace(b"(schema 1)", b"(schema 1) (schema 2)"), "duplicate AIR field")
    refuse(plugin, air.replace(b"(schema 1)", b"(schema 2)"), "schema 1")
    refuse(plugin, air.replace(b"matmul", b"unknown-op"), "unknown-op")
    refuse(plugin, air.replace(b"matmul v0", b"matmul v999"), "undefined AIR value")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        verify(Path(tmp))
