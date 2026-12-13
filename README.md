# `faber-emit`

Official pure-Faber external emitter plugins (`faber-emit-<target>`) for the [Faber](https://github.com/faberlang/faber) compiler.

Each top-level `<target>/` directory is a standalone pure-Faber package that consumes versioned `+++ sexp hir`, `+++ sexp mir`, or `+++ sexp air` documents using `norma:sexp` — zero Rust crates, instant iteration via `fsh`, and native compilation via `faber build --target clif`.

## Layout

Each workspace member lives at top-level `<target>/` with its own `faber.toml`:

| Directory | Binary | IR Tier | Status |
| --- | --- | --- | --- |
| `odin/` | `faber-emit-odin` | `+++ sexp hir` | Implemented |
| `basic/` | `faber-emit-basic` | `+++ sexp hir` + `+++ sexp mir` | Implemented |
| `evm/` | `faber-emit-evm` | `+++ sexp hir` + `+++ sexp mir` | Implemented |
| `cobol/` | `faber-emit-cobol` | `+++ sexp hir` | Implemented |
| `pascal/` | `faber-emit-pascal` | `+++ sexp hir` | Implemented |
| `fortran/` | `faber-emit-fortran` | `+++ sexp hir` | Implemented |
| `haskell/` | `faber-emit-haskell` | `+++ sexp hir` | Implemented |
| `wgsl/` | `faber-emit-wgsl` | `+++ sexp hir` | Implemented |
| `wasm/` | `faber-emit-wasm` | `+++ sexp hir` (`.wasm` + JS host) | Implemented |
| [`stablehlo/`](stablehlo/) | `faber-emit-stablehlo` | `+++ sexp air` | Preview, emit only |
| [`python/`](python/) | `faber-emit-python` | `+++ sexp hir` | Preview, scalar subset |
| [`sexp/`](sexp/) | `faber-emit-sexp` | `+++ sexp hir` + `+++ sexp mir` | Racket validation subset |

Wave-1 members (all implemented):
- **HIR (`+++ sexp hir`):** `odin/`, `cobol/`, `pascal/`, `haskell/`, `fortran/`, `wgsl/`, `wasm/`
- **MIR (`+++ sexp hir` + `+++ sexp mir`):** `basic/`, `evm/`

## Installing

Once `faber library install` is available:

```bash
# Official shorthand (resolves faberlang/faber-emit/<target>)
faber library install odin
faber library install basic

# Explicit workspace member spec
faber library install faberlang/faber-emit/odin
```

## License

Dual-licensed under [MIT](LICENSE-MIT) or [Apache-2.0](LICENSE-APACHE), at your option.
