# Python emitter preview

`faber-emit-python` is a pure-Faber protocol 1 plugin consuming HIR 161 and
emitting a standalone Python 3 script. It supports `emit` and `build` for a
single HIR document or a single-module package transport. Build returns a
script with a Python shebang. It is a preview, not a replacement for the full
Python target.

The currently supported subset covers scalar `int`, `bool`, and `string`
functions, calls and local bindings; integer addition, subtraction and
multiplication; boolean and integer comparisons; and console `out` and `err`
sinks for strings. Unsupported constructs produce a structured refusal.
Integer trap behavior and diagnostic wording are not yet at parity. Modules
with imports other than the console provider, multi-module packages, CLI
annotations, mutable arguments, control flow, collections, tensors, and
most conversions are not supported. MIR and the separate NumPy reference
backend are outside this HIR emitter's scope.

Build and run the integration tests with a compiler that emits HIR 161:

```sh
faber build --target clif --out-dir python/target python
FABER=/path/to/faber python3 python/tests/verify.py
```

Direct use accepts the compiler's portable document, not Faber source:

```sh
python/target/faber-emit-python capabilities
python/target/faber-emit-python emit < input.hir > program.py
python3 program.py
```
