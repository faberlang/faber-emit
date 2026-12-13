# `faber-emit-wasm`

Pure-Faber external emitter plugin targeting WebAssembly 1.0 (`.wasm` binary) with a unified zero-dependency JavaScript host (`runtime/core.mjs`, `runtime/browser.mjs`, `runtime/host.mjs`).

## Capabilities

- **Target**: `wasm`
- **Output extension**: `.wasm` (direct binary encoding — no external `wat2wasm` required)
- **Input tier**: `["hir"]` (schema `164`, `supports_package: true`, `supports_build: true`)
- **Host ABI**:
  - `faber_rt_v1`: diagnostics, printing, assertions, traps, full text/string suite, formatting, options, lists/arrays, maps, sets, arbitrary-precision `inf` integers
  - `faber_aggregate`: `genus_id`, `struct_<n>`, `field_i32_to_<carrier>`, `set_field_i32_<carrier>`
  - `tela` / `web` browser seams (closed set): `dom.scope`, `dom.text_set`, `canvas2d.context`, `canvas2d.fill_rect`, `audio.context`, `audio.play`, `audio.on_ended`
  - `faber_external`: bind only via `options.external` aliases; otherwise refuse by identity

## Installation

Install a prebuilt release binary (Linux `x86_64` or macOS `arm64`) into `~/.faber/emitters/faber-emit-wasm` so `faber emit --target wasm` and `faber build --target wasm` discover it automatically:

```bash
TAG="wasm-v0.1.0"
TRIPLE="aarch64-apple-darwin" # or x86_64-unknown-linux-gnu
gh release download "$TAG" --repo faberlang/faber-emit \
  --pattern "faber-emit-wasm-v*-${TRIPLE}.tar.gz" \
  --pattern "faber-emit-wasm-v*-${TRIPLE}.tar.gz.sha256"
if command -v sha256sum >/dev/null 2>&1; then
  sha256sum -c faber-emit-wasm-v*-"${TRIPLE}".tar.gz.sha256
else
  shasum -a 256 -c faber-emit-wasm-v*-"${TRIPLE}".tar.gz.sha256
fi
mkdir -p ~/.faber/emitters
tar xzf faber-emit-wasm-v*-"${TRIPLE}".tar.gz -C /tmp
install -m 0755 /tmp/bin/faber-emit-wasm ~/.faber/emitters/faber-emit-wasm
```

Or build from source:

```bash
(cd wasm && faber build --release .)
mkdir -p ~/.faber/emitters
install -m 0755 wasm/target/release/faber-emit-wasm ~/.faber/emitters/faber-emit-wasm
```

## Running

```bash
faber emit --target wasm program.fab -o program.wasm
faber build --target wasm .
```

Execute the emitted `.wasm` module in Node or a browser via `instantiateFaber`:

```js
import { instantiateFaber } from "./runtime/browser.mjs"; // or ./runtime/host.mjs

const { exports } = instantiateFaber(wasmBytes, {
  onDiagnostic: (line) => console.log(line),

  // Closed tela|web seams — flat or nested under the module name.
  seams: {
    // Flat (shared by tela and web):
    dom: {
      scope: (selector) => document.querySelector(selector),
      text_set: (node, text) => { node.textContent = text; },
    },
    canvas2d: {
      context: (canvas) => canvas.getContext("2d"),
      fill_rect: (ctx, x, y, w, h) => ctx.fillRect(x, y, w, h),
    },
    audio: {
      context: () => new AudioContext(),
      play: (ctx, samples /* Float64Array */) => { /* enqueue */ },
      on_ended: (ctx, cb) => { /* register cb */ },
    },
    // Or nested: seams: { tela: { dom: { scope, text_set }, ... } }
  },

  // Optional sibling-alias surface for faber_external::* imports.
  external: {
    // sibling_hook: (arg) => { ... },
  },
});

(exports.incipit ?? exports.main)();
```

### Seam / external fail-closed identities

| Condition | Error |
| --- | --- |
| Unknown `tela`/`web` field (not in closed set) | `host does not implement: <mod>::<field>` |
| Closed seam field with no provider function | `host seam provider missing: <mod>::<field>` |
| `faber_external::<name>` without `options.external[name]` | `host faber_external refused: <name>` |
| Existing `WebAssembly.Instance` passed in | `TypeError` |

Providers receive decoded host values (JS strings, seam objects, `Float64Array` views over exported `memory`, and callbacks via exported `faber_callables` when present).

## Native encoding and crypto

The emitter compiles the Faber implementations of hex, Base64, URL encoding,
SHA-256/384/512, HMAC and Ed25519 verification. Each concrete digest policy
selects its own function body during reachability analysis. The JavaScript
runtime supplies generic UTF-8, list and integer operations, including BigInt
for widened intermediates. No Web Crypto or Node crypto provider is required.

Use the matching `runtime/core.mjs` with newly emitted modules. The parity
fixtures cover UTF-8 and arbitrary bytes, RFC 4231 long-key HMAC, RFC 8032
verification with altered input, and integer widths through 512 bits.

## Verification

```bash
python3 wasm/tests/verify.py          # fixtures + contract + seams_host.mjs
node wasm/tests/seams_host.mjs        # GAP-HOST-2 seam proofs alone
```
