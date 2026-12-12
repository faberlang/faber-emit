# StableHLO emitter

This pure-Faber plugin reads compiler-validated AIR schema 1 and writes a single
MLIR module. It emits text only. Faber 1.36 still reserves the target name
`stablehlo`, so use the plugin directly from this directory.

```sh
faber build . -o target
target/faber-emit-stablehlo capabilities
faber emit -t air tests/numerics.fab | target/faber-emit-stablehlo emit - > target/model.mlir
python3 tests/verify.py
```

The verifier builds a fresh binary and compares file input, stdin and plugin
discovery against Faber 1.36's StableHLO output. A temporary alias changes
only the advertised target name for discovery. The verifier also checks JSON
refusals and empty stdout on failure.

## Preview coverage

- Scalar arithmetic, comparisons, conditional regions, calls, tuple construction and returns.
- Tensor arithmetic, scalar and bias broadcasting, matrix products, transposes,
  gathers, indexed scatter policies and rank-one scans.
- Widened reductions, ReLU, GELU, softmax, affine layer normalization, RMS
  normalization, causal and full grouped attention, dense and integer-label
  cross-entropy, log-sum-exp and generated backward functions.

The plugin requests `standalone_air` for source dispatch. Compilers implementing
that profile reject host declarations and project structural records to tuples
in lexical field order. With older compilers or direct AIR input, use AIR-only
sources. The emitter cannot diagnose declarations omitted from its input.

Preview limitations include rotary embeddings, some narrow floating-point
operations and layouts outside the tested tensor shapes. Unsupported operations
produce a JSON refusal.

## Optional XLA CPU verification

Run `uv run --python 3.12 --with jax==0.12.1 python tests/verify_xla.py`
from this directory. The test builds the plugin, compiles its output on XLA
CPU, and checks shapes, f32 types and values against NumPy. It exercises
both conditional branches, large positive and negative logits, and both
gradients with a non-unit seed. The gradient test adds a small MLIR entry
point to unpack the tuple for PJRT.
