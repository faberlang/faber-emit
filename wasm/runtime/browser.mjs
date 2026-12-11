// Browser / AudioWorklet ES-module entry point for `faber-emit-wasm`.
// Re-exports the unified zero-dependency host from `./core.mjs`.

export { instantiateFaber, buildFaberHost } from "./core.mjs";
