# Independent source review — December 10, 2026

Verdict: PASS for the four previously reported session/product defects. The review inspected the actual candidate source and its targeted fixtures. It did not infer completion from a worker PID or passing test count alone.

1. session.ts places login and profile network requests outside the credential queue. Signout deletion therefore waits only on earlier storage operations. A hanging network request does not hold the deletion queue.
2. auth.tsx supplies one module-scoped coordinator for the shared credential key. session.ts keeps obsolete write cleanup inside the same storage transaction, before the newer account's write. Obsolete callbacks and suspension are ownership-fenced.
3. api.ts checks the captured session version after protected error JSON decoding and after transport/decode rejection, as well as successful responses. Old conflict details are not delivered as current-account errors.
4. ProductScreen keys ProductSession by account ID and UPC, resets account/product-local state through actual remounting, and drops late callback UI effects after cleanup.

The exact integrated source hashes are in ../source-hashes.json. Subsequent actual React StrictMode/provider/product verification passed six cases; its native/router/storage/network boundaries remain controlled. The real ASGI/SQLite report independently validates the backend boundary. Neither establishes native SecureStore crash durability, PostgreSQL acceptance or physical-device readiness.

Known boundary: a SecureStore deletion failure is explicitly surfaced while in-memory state is cleared. Durable revocation is not claimed when native deletion fails, never completes, or the process dies before completion. The permanent test architecture also remains distinct from the bounded version-specific React test renderer fixture.
