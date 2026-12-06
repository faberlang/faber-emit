# `faber-emit-odin`

Pure-Faber Odin emitter plugin for the [Faber](https://github.com/faberlang/faber) compiler (`faber emit --target odin`).

- **IR tier:** `+++ sexp hir` (parsed via `norma:sexp` and `norma:emitter`)
- **Dependencies:** Zero Rust crates; pure Faber targeting Cranelift (`clif` / `fsh`)
- **Output:** Self-contained Odin (`package main`) with inline `core:fmt` and exact-integer helpers emitted only when used

## Commands

```bash
# 1. Inspect plugin capabilities
faber run odin/src/main.fab -- capabilities

# 2. Emit Odin from a +++ sexp hir document (pipe or file path)
faber emit --target hir odin/tests/fixtures/run/scalars.fab \
  | faber run odin/src/main.fab -- emit

# 3. Build a standalone native binary
faber build --target clif odin/src/main.fab -o bin/faber-emit-odin
```

## Verification

```bash
python3 odin/tests/verify.py
```

Override the compiler binary with `FABER=/path/to/faber python3 odin/tests/verify.py`.
