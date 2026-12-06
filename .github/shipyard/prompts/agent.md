### Faber Emitter Plugin Lane Rules

- **Prebuilt compiler:** Do not rebuild the compiler from source. The runner exposes the prebuilt compiler as `faber` on `PATH` and as `$FABER_BIN` (via `.github/shipyard/setup-env`).
- **Verification:** Run `faber check odin/src/main.fab` and `FABER="${FABER_BIN:-faber}" python3 odin/tests/verify.py` (or the relevant `<target>/tests/verify.py`), and report real output in `.done-when`.
- **Golden and protocol parity:** Preserve byte-identical golden output (`odin/tests/fixtures/run/scalars.odin`), exact refusal JSON schemas and construct labels, and native `faber build --target clif` compilation with zero Rust/Cargo dependencies.
