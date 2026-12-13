# Python emitter preview

`faber-emit-python` is a pure-Faber protocol 1 plugin. It emits a standalone
Python 3.9+ script for `emit` and `build`. It declares `supports_run: false`.
Installing the preview does not change the compiler's built-in Python route.

## Compatibility

Use a compiler that supplies `norma:ir/document`, `norma:ir/package`, and
HIR 164 with shape hash `17010403993399033230`. Inspect the `header` of a
compiler-generated HIR document to check both values. A schema match alone
is insufficient. The reader verifies a SHA-256 annotation when present.
An incompatible header, malformed package graph or unsupported operation
causes a structured `python_unsupported` refusal on stderr with exit 2.
The emitter assembles the script in memory before writing stdout.

Supported examples include scalar functions and calls, local assignments,
integer arithmetic and checked declaration stores, comparisons, conditional
branches, unguarded infinite loops with break, string indexing by Unicode
code point, simple formatting, console sinks and line input through EOF.
The package reader links direct namespace calls to public scalar functions
in sibling modules. Each module has a separate definition namespace.
The output is one executable script, including for packages.

The preview lacks transitive and selective imports, separate sibling files,
CLI annotations, mutable arguments, general collections, records and unions,
generic functions, error channels, async, tensor support and most conversions.
Integer widths, diagnostics and provider coverage remain incomplete.
The NumPy reference backend is outside this HIR plugin.

## Build and test

From the workspace root with the matching compiler on PATH, run

```sh
faber build --target clif --out-dir python/target python
python3 python/tests/verify.py
```

The test harness accepts `FABER` and `PYTHON_EMITTER` executable paths.
It uses a temporary `pyprobe` target to exercise compiler package transport.

## Install from the workspace

```sh
faber library install "$PWD" --member python --allow-leaves console,crypto,encoding,ir,process,sexp,value
faber library list
plugin="$HOME/.faber/emitters/faber-emit-python"
"$plugin" capabilities
faber emit --target hir example.fab > example.hir
"$plugin" emit < example.hir > example.py && python3 example.py
```

The plugin also accepts an HIR file path or a version 1 transport directory
containing `package.json` and compiler-emitted documents. Source directories
must first go through the compiler.
