#!/usr/bin/env python3
"""Parity and live `odin run` verification suite for `faber-emit-odin`."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EMITTER = ROOT / "src" / "main.fab"
FIXTURES = ROOT / "tests" / "fixtures"
FABER = os.environ.get("FABER", "faber")
HAS_ODIN = shutil.which("odin") is not None


def emit_hir(fab_path: Path) -> str:
    proc = subprocess.run(
        [FABER, "emit", "--target", "hir", str(fab_path)],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise AssertionError(f"faber emit --target hir failed for {fab_path}:\n{proc.stderr}")
    return proc.stdout


def run_emitter(args: list[str], stdin_text: str | None = None) -> tuple[int, str, str]:
    proc = subprocess.run(
        [FABER, "run", str(EMITTER), "--", *args],
        input=stdin_text,
        capture_output=True,
        text=True,
    )
    return proc.returncode, proc.stdout, proc.stderr


def run_faber(fab_path: Path) -> str:
    proc = subprocess.run([FABER, "run", str(fab_path)], capture_output=True, text=True)
    if proc.returncode != 0:
        raise AssertionError(f"faber run failed for {fab_path}:\n{proc.stderr}")
    return proc.stdout


def run_odin(odin_code: str, tmpdir: Path, name: str) -> str:
    out_file = tmpdir / f"{name}.odin"
    out_file.write_text(odin_code)
    proc = subprocess.run(["odin", "run", str(out_file), "-file"], capture_output=True, text=True)
    if proc.returncode != 0:
        raise AssertionError(f"odin run failed for {name}:\n{proc.stderr}\n{odin_code}")
    return proc.stdout


def main() -> int:
    # 1. Capabilities handshake
    rc, cap_out, cap_err = run_emitter(["capabilities"])
    assert rc == 0, f"capabilities failed rc={rc}: {cap_err}"
    cap = json.loads(cap_out)
    assert cap["protocol_version"] == 1
    assert cap["target"] == "odin"
    assert cap["input_tiers"] == ["hir"]
    print("PASS capabilities handshake")

    with tempfile.TemporaryDirectory() as tmp_str:
        tmpdir = Path(tmp_str)

        # 2. Run fixtures
        for fab in sorted((FIXTURES / "run").glob("*.fab")):
            hir = emit_hir(fab)
            rc, odin_code, err = run_emitter(["emit"], hir)
            assert rc == 0, f"{fab.name} failed rc={rc}: {err}"
            golden = fab.with_suffix(".odin")
            if golden.exists():
                assert odin_code == golden.read_text(), f"golden mismatch for {fab.name}"
            if HAS_ODIN:
                assert run_odin(odin_code, tmpdir, fab.stem) == run_faber(fab)
            print(f"PASS run fixture: {fab.name}")

        # 3. Reject fixtures
        expected_rejects = {
            "bool_print.fab": "printing a boolean",
            "conditional.fab": "conditional",
            "float_print.fab": "float literal",
            "function.fab": "function declaration",
            "list_type.fab": "list type",
            "text_concat.fab": "arithmetic on a variable or text (exact model pending)",
        }
        for fab in sorted((FIXTURES / "reject").glob("*.fab")):
            hir = emit_hir(fab)
            rc, out, err = run_emitter(["emit"], hir)
            assert rc != 0 and out == "", f"{fab.name} unexpectedly succeeded"
            json_lines = [line for line in err.splitlines() if line.strip().startswith("{")]
            assert json_lines, f"missing JSON refusal for {fab.name}: {err!r}"
            rec = json.loads(json_lines[-1])
            assert rec["kind"] == "target_refusal", rec
            assert rec["shape"] == expected_rejects[fab.name], rec
            print(f"PASS reject fixture: {fab.name} -> {rec['shape']}")

        # 4. Exact-int, reduction, and range-walk cases
        extra_runs = {
            "exact_i64_plus_1": "main {\n    print 9223372036854775807 + 1\n}\n",
            "reductions": (
                "main {\n"
                "    print reduce via sum exclusive -3\n"
                "    print reduce via product inclusive 0\n"
                "    print reduce via sum inclusive 0 let k { return 7 }\n"
                "    print reduce via product from 3 … 1 step 2 let k { return k * k }\n"
                "    print reduce via count exclusive 5\n"
                "    print 1 + (reduce via sum exclusive 3)\n"
                '    print "first", (reduce via sum exclusive 3)\n'
                "}\n"
            ),
            "range_walks": (
                "main {\n"
                "    let int n ← 4\n"
                "    for exclusive n let i { print i }\n"
                "    for inclusive 0 let j { print j }\n"
                "    for range 10 … 0 step 5 let k { print k }\n"
                "    for exclusive 2, inclusive 1 let a, b { print a, b }\n"
                "    for exclusive 3 with inclusive 2 at [idx] let x with y { print idx, x, y }\n"
                "}\n"
            ),
            "odin_words_and_prefixes": (
                "main {\n"
                "    let int proc ← 1\n"
                '    let string context ← "x"\n'
                "    let int l_n ← 2\n"
                "    let int n ← 3\n"
                "    print proc, context, l_n, n\n"
                "}\n"
            ),
            "reduction_scope_restore": (
                "main {\n"
                "    let int k ← 9\n"
                "    print reduce via sum inclusive 0 let k { return k }\n"
                "    print k\n"
                "}\n"
            ),
        }
        for name, src in extra_runs.items():
            fab = tmpdir / f"{name}.fab"
            fab.write_text('+++ toml\nlocale = "en"\n\n+++ faber\n' + src)
            hir = emit_hir(fab)
            rc, odin_code, err = run_emitter(["emit"], hir)
            assert rc == 0, f"{name} failed rc={rc}: {err}"
            if HAS_ODIN:
                assert run_odin(odin_code, tmpdir, name) == run_faber(fab)
            print(f"PASS extra run: {name}")

    print("ALL ODIN EMITTER CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
