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
- Elementwise tensor operations, scalar broadcasts, matrix products and
  rank-two gathers with a vector of indices.
- f32 sum and mean with f64 accumulation, last-axis softmax and RMS normalization,
  dense cross-entropy and the weighted mean backward program in the tests.

This subset does not cover the complete AIR operation set. Examples outside
it include record projection, scans, scatter and attention. Use AIR-only source
files. A host entry point or host function can be omitted when Faber produces
AIR, and the plugin cannot diagnose source declarations absent from its input.

## Optional XLA CPU verification

Run `uv run --python 3.12 --with jax==0.12.1 python tests/verify_xla.py`
from this directory. The test builds the plugin, compiles its output on XLA
CPU, and checks shapes, f32 types and values against NumPy. It exercises
both conditional branches, large positive and negative logits, and both
gradients with a non-unit seed. The gradient test adds a small MLIR entry
point to unpack the tuple for PJRT.
