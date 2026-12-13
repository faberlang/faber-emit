#!/usr/bin/env python3
"""End-to-end verification suite for faber-emit-wasm and its unified JS host."""

import json
import os
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
WASM_DIR = HERE.parent
RUNTIME_DIR = WASM_DIR / "runtime"
FIX_DIR = HERE / "fixtures"

FABER = os.environ.get("FABER", "faber")
PLUGIN = os.environ.get(
    "FABER_EMIT_WASM_BIN",
    os.environ.get("WASM_PLUGIN", "faber-emit-wasm"),
)
NODE = os.environ.get("NODE", "node")


def run_node_wasm(host_mjs: pathlib.Path, wasm_path: pathlib.Path) -> str:
    script = f"""
import fs from "node:fs";
import {{ instantiateFaber }} from {json.dumps(str(host_mjs))};
const bytes = fs.readFileSync({json.dumps(str(wasm_path))});
const lines = [];
const {{ exports }} = instantiateFaber(bytes, {{ onDiagnostic: (l) => lines.push(l) }});
(exports.incipit ?? exports.main)();
process.stdout.write(lines.join("\\n") + (lines.length ? "\\n" : ""));
"""
    r = subprocess.run([NODE, "--input-type=module", "-e", script], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"node failed ({host_mjs.name} on {wasm_path.name}):\n{r.stderr}")
    return r.stdout


def test_capabilities():
    r = subprocess.run([PLUGIN, "capabilities"], capture_output=True, text=True, check=True)
    cap = json.loads(r.stdout)
    assert cap["target"] == "wasm", cap
    assert cap["output_extension"] == "wasm", cap
    assert cap["supports_build"] is True, cap
    assert cap["input_tiers"] == ["hir"], cap
    assert cap["schema_versions"]["hir"] == 164, cap
    print("[PASS] capabilities handshake")


def test_fixtures_parity():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)
        for name in [
            "arithmetic",
            "floor_div_mod",
            "range_sum",
            "step_and_desc_range",
            "records",
            "strings_and_lists",
            "short_circuit_and_strings",
            "float_lists",
            "list_text_slice",
            "maps_sets_text",
            "option_format_assert",
            "leftovers_inf_diag",
            "control_for_escapes",
        ]:
            fab = FIX_DIR / f"{name}.fab"
            # 1. Ground-truth stdout from `faber run`
            ref = subprocess.run([FABER, "run", str(fab)], capture_output=True, text=True, check=True)
            expected = ref.stdout

            # 2. Emit HIR and compile to .wasm via faber-emit-wasm
            hir = subprocess.run([FABER, "emit", "--target", "hir", str(fab)], capture_output=True, check=True)
            em = subprocess.run([PLUGIN, "emit", "-"], input=hir.stdout, capture_output=True)
            if em.returncode != 0:
                raise RuntimeError(f"emit failed for {name}: rc={em.returncode}\n{em.stderr.decode()}")

            wasm_bytes = em.stdout
            assert wasm_bytes[:8] == b"\x00asm\x01\x00\x00\x00", f"bad wasm header for {name}"
            wasm_path = tmp_dir / f"{name}.wasm"
            wasm_path.write_bytes(wasm_bytes)

            # 3. Execute live in Node via BOTH host.mjs and browser.mjs
            out_host = run_node_wasm(RUNTIME_DIR / "host.mjs", wasm_path)
            out_browser = run_node_wasm(RUNTIME_DIR / "browser.mjs", wasm_path)

            assert out_host == expected, f"{name} host.mjs mismatch:\nGOT:\n{out_host!r}\nEXP:\n{expected!r}"
            assert out_browser == expected, f"{name} browser.mjs mismatch:\nGOT:\n{out_browser!r}\nEXP:\n{expected!r}"
            print(f"[PASS] {name}.fab -> {len(wasm_bytes)}B .wasm (exact parity on host.mjs & browser.mjs)")


def test_refusal():
    for name, expected_issue in [
        ("reject_union", "wasm_unsupported_item"),
        ("reject_record_eq", "wasm_unsupported_binop"),
        ("reject_float_option", "wasm_unsupported_option"),
        ("reject_inf_bigint", "wasm_unsupported_inf"),
        ("reject_inf_arith", "wasm_unsupported_inf"),
        ("reject_unsupported_type", "wasm_unsupported_type"),
    ]:
        fab = FIX_DIR / f"{name}.fab"
        hir = subprocess.run([FABER, "emit", "--target", "hir", str(fab)], capture_output=True, check=True)
        em = subprocess.run([PLUGIN, "emit", "-"], input=hir.stdout, capture_output=True)
        assert em.returncode == 2, f"expected exit 2 for {name}, got {em.returncode}"
        refusal = json.loads(em.stderr.decode().strip().splitlines()[-1])
        assert refusal["kind"] == "refusal", refusal
        assert refusal["target"] == "wasm", refusal
        assert refusal["issue"] == expected_issue, refusal
        print(f"[PASS] {name}.fab refused cleanly (exit 2, issue={refusal['issue']})")


def test_browser_seams_and_fail_closed():
    """GAP-HOST-2: closed seam install, content shapes, missing-provider, faber_external."""
    script = WASM_DIR / "tests" / "seams_host.mjs"
    r = subprocess.run([NODE, str(script)], capture_output=True, text=True, cwd=str(WASM_DIR))
    if r.returncode != 0:
        raise RuntimeError(f"seam test failed:\n{r.stderr}\n{r.stdout}")
    print(r.stdout.strip())


def test_call_answer_routes():
    """Verify `call 'route'` and `@ answer 'route'` lowering across sync/async hosts."""
    script = WASM_DIR / "tests" / "call_answer_host.mjs"
    env = os.environ.copy()
    env["FABER"] = FABER
    env["FABER_EMIT_WASM_BIN"] = PLUGIN
    r = subprocess.run([NODE, str(script)], capture_output=True, text=True, cwd=str(WASM_DIR), env=env)
    if r.returncode != 0:
        raise RuntimeError(f"call/answer test failed:\n{r.stderr}\n{r.stdout}")
    print(r.stdout.strip())


# Host rows intentionally never admitted by emit (device/memory specialized).
HOST_ONLY_ALLOWLIST = {
    "__faber_rt_v1_f64_slice_write",
}


def test_host_emit_import_contract():
    """Every __faber_rt_v1_* import registered in module_builder.fab must exist on core.mjs."""
    builder = (WASM_DIR / "src" / "module_builder.fab").read_text()
    host = (RUNTIME_DIR / "core.mjs").read_text()
    import re

    admitted = sorted(set(re.findall(r'"(__faber_rt_v1_[A-Za-z0-9_]+)"', builder)))
    implemented = set(re.findall(r"(__faber_rt_v1_[A-Za-z0-9_]+)\s*\(", host))
    missing = [s for s in admitted if s not in implemented]
    host_only = sorted(s for s in implemented if s not in admitted)
    unexpected_host_only = [s for s in host_only if s not in HOST_ONLY_ALLOWLIST]
    assert admitted, "no emit-admitted faber_rt_v1 imports found in module_builder.fab"
    assert not missing, f"host missing emit-admitted imports: {missing}"
    assert not unexpected_host_only, (
        f"host-only rows not on allowlist (admit or document): {unexpected_host_only}"
    )
    print(
        f"[PASS] host↔emit contract: {len(admitted)} admitted, "
        f"{len(host_only)} host-only allowlisted ({', '.join(host_only) or 'none'})"
    )


if __name__ == "__main__":
    test_host_emit_import_contract()
    test_capabilities()
    test_fixtures_parity()
    test_refusal()
    test_browser_seams_and_fail_closed()
    test_call_answer_routes()
    print("ALL WASM VERIFICATION TESTS PASSED!")
