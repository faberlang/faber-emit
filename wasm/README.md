# `faber-emit-wasm`

Pure-Faber external emitter plugin targeting WebAssembly 1.0 (`.wasm` binary) with a unified zero-dependency JavaScript host (`runtime/core.mjs`, `runtime/browser.mjs`, `runtime/host.mjs`).

## Capabilities

- **Target**: `wasm`
- **Output extension**: `.wasm` (direct binary encoding — no external `wat2wasm` required)
- **Input tier**: `["hir"]` (schema `158`)
- **Host ABI**:
  - `faber_rt_v1`: diagnostics, printing, assertions, traps, full text/string suite, formatting, options, lists/arrays, maps, sets, arbitrary-precision `inf` integers
  - `faber_aggregate`: `genus_id`, `struct_<n>`, `field_i32_to_<carrier>`, `set_field_i32_<carrier>`
  - `tela` / `web` browser seams: `dom.scope`, `dom.text_set`, `canvas2d.context`, `canvas2d.fill_rect`, `audio.context`, `audio.play`, `audio.on_ended` (fail-closed on unknown imports)

## Running

```bash
faber emit --target wasm program.fab -o program.wasm
```

Execute the emitted `.wasm` module in Node or a browser:

```js
import { instantiateFaber } from "./runtime/host.mjs"; // or ./runtime/browser.mjs
const { exports } = instantiateFaber(wasmBytes, {
  onDiagnostic: (line) => console.log(line),
});
(exports.incipit ?? exports.main)();
```
