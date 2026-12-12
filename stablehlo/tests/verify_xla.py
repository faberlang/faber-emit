"""Execute freshly emitted MLIR on CPU. Requires JAX and NumPy."""
from pathlib import Path
import subprocess
import tempfile

import jax
from jax.extend import backend
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def emit(plugin, name):
    air = subprocess.check_output(["faber", "emit", "-t", "air", ROOT / "tests" / f"{name}.fab"])
    return subprocess.check_output([plugin, "emit", "-"], input=air).decode()


def check(module, name, args, *expected):
    # PJRT needs a main entry and flat results. Keep the generated functions
    # intact and call the gradient through a tuple-unpacking entry point.
    if name == "weighted_backward":
        entry = """
  func.func public @main(%x: tensor<7xf32>, %w: tensor<7xf32>, %seed: tensor<f32>) -> (tensor<7xf32>, tensor<7xf32>) {
    %pair = func.call @"weighted_backward"(%x, %w, %seed) : (tensor<7xf32>, tensor<7xf32>, tensor<f32>) -> tuple<tensor<7xf32>, tensor<7xf32>>
    %dx = stablehlo.get_tuple_element %pair[0] : (tuple<tensor<7xf32>, tensor<7xf32>>) -> tensor<7xf32>
    %dw = stablehlo.get_tuple_element %pair[1] : (tuple<tensor<7xf32>, tensor<7xf32>>) -> tensor<7xf32>
    return %dx, %dw : tensor<7xf32>, tensor<7xf32>
  }
"""
        module = module[:module.rindex("}")] + entry + "}"
    else:
        module = module.replace(f'func.func public @"{name}"(', "func.func public @main(")
    client = backend.get_backend("cpu")
    device = client.local_devices()[0]
    program = client.compile_and_load(module, [device])
    results = program.execute([jax.device_put(arg, device) for arg in args])
    for result, reference in zip(results, expected, strict=True):
        actual = np.asarray(result)
        np.testing.assert_equal(actual.shape, np.shape(reference))
        np.testing.assert_equal(actual.dtype, np.dtype("float32"))
        np.testing.assert_allclose(actual, reference, rtol=1e-5, atol=1e-6, equal_nan=False)
    print(name, "passed")


def verify(plugin):
    model = emit(plugin, "numerics")
    x = np.arange(12, dtype=np.float32).reshape(3, 4) - 4
    weights = np.arange(8, dtype=np.float32).reshape(4, 2)
    check(model, "project", [x, weights], x @ weights)
    scale = np.array([2, -1, 3, 0.5], dtype=np.float32)
    check(model, "normalize", [x, scale], x * scale / np.sqrt((x*x).mean(1, keepdims=True) + 1e-5))
    indices = np.array([2, 0], dtype=np.int32)
    check(model, "rows", [x, indices], x[indices])
    logits = x + np.array([[1000], [-1000], [0]], dtype=np.float32)
    exp = np.exp(logits - logits.max(1, keepdims=True))
    probs = exp / exp.sum(1, keepdims=True)
    check(model, "scores", [logits], probs)
    labels = np.eye(3, 4, dtype=np.float32)
    check(model, "objective", [logits, labels], -(labels * np.log(probs + 1e-7)).sum() / 3)

    control = emit(plugin, "control")
    check(control, "bounded", [np.float32(2), np.float32(6)], 4)
    check(control, "bounded", [np.float32(6), np.float32(2)], 2)
    check(control, "scale", [x, np.float32(-2)], -2*x)

    grad = emit(plugin, "backward")
    samples = np.arange(7, dtype=np.float32)
    coefficients = samples[::-1].copy()
    check(grad, "weighted", [samples, coefficients], (samples * coefficients).mean())
    check(grad, "weighted_backward", [samples, coefficients, np.float32(2)],
          2 * coefficients / 7, 2 * samples / 7)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["faber", "build", ROOT, "-o", tmp], check=True)
        verify(Path(tmp) / "faber-emit-stablehlo")
