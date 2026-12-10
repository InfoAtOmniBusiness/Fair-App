# Fair session repair — independent QA handoff

Candidate-only repair of the four findings in `review-verdict.txt`. This package is implementation evidence for the next independent reviewer, not an independent acceptance verdict.

## Changes

- `mobile-demo/lib/session.ts`: only credential operations occupy a shared queue. Login and profile requests run outside it. Ownership fences obsolete adoption, errors, and suspension. Cleanup of an in-flight obsolete write finishes inside its storage transaction before a newer write can start. Signout deletion remains ordered before immediate restart reads.
- `mobile-demo/lib/auth.tsx`: one module-scoped coordinator for `fair_token`, reused across provider instances.
- `mobile-demo/lib/api.ts`: protected error decoding, malformed bodies, and rejected transports now receive the same session fence as successful decoding. Current-account conflict details and explicit-token profile validation retain their behavior.
- `mobile-demo/app/product/[upc].tsx`: a child keyed by account ID and UPC resets watch/shared flags, busy state, drafts, and comparison state on identity changes. Unmounted handlers discard late success/error/UI side effects.
- `review-tests/mobile/race-test.mjs`: the same race assertions run against either tree.

API/backend, price parsing, price provenance, and fairness policy are unchanged. No new dependencies, live APIs, customer data, credential reads, or deployment were used. All created/changed files are within this isolated directory.

## Reproduction and results

Run from the isolated directory:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 evidence/run-regressions.py
shasum -a 256 -c baseline.sha256
shasum -a 256 -c SHA256SUMS
```

The runner records exact commands and exit statuses in `results.json`; baseline race exit 1 is expected. Baseline: 4 race checks pass, 15 fail. Candidate: all 19 pass. Each of the four findings is reproduced against baseline, including the previously source-only product state finding using executed extracted screen logic.

Both trees also pass the existing suites: mobile parser/wiring 47; session 12; API session 9; auth constraints 37; comparison provenance 9; network guard 7. See individual captured output files. The auth suite substitutes EmailStr and uses synthetic DB callbacks; it does not prove HTTP validation, bcrypt, or transactions.

Race evidence includes unresolved login and profile calls, delayed storage writes, old rejection cleanup, obsolete suspension, immediate restore, deferred successful/error JSON decoding, rejected fetch/decode, account and UPC switching, and late watch/share callbacks. A fresh Node subprocess restores from a synthetic file after signout while login remains unresolved in the original process. This establishes file-backed restart behavior of the controller, not SecureStore crash durability. Controller suspension/remount is simulated; real provider mounting is not executed.

The product fixture executes the actual pre-JSX screen handlers with a small hook simulator and source-derived key detection. It simulates keyed reconciliation and effect cleanup; it is not React, React Native, Expo, or a rendered device test. Current-session conflict behavior and successful watch/share actions are retained in these fixtures.

## Exact outstanding gates

Local module discovery is captured in `mobile-tooling.txt` and `python-tooling.json`.

- Device/provider lifecycle, rendered product switching, and SecureStore integration: React, react-test-renderer, React Native, Expo, and expo-secure-store are unavailable. An installed compatible Expo SDK/runtime and native test device/simulator are required; no packages were installed here.
- Full TypeScript/TSX typecheck: TypeScript is unavailable. Node v22.23.1 executes stripped TypeScript controller/client code and extracted screen logic; this is not a full typecheck.
- Real HTTP/database authorization and restart tests: FastAPI, SQLAlchemy, passlib, bcrypt, email-validator, psycopg, and psycopg2 are unavailable. HTTPX is installed, but is insufficient to boot this API. A provisioned isolated synthetic database plus the API dependencies and hashing backend are required. No DB service or live endpoint was contacted.
- SecureStore deletion failure remains an explicit failure with retry messaging, as in baseline. No claim of durable revocation is made when deletion fails, storage never settles, or the process is killed before storage completion. Signout no longer waits for authentication network calls, but necessarily waits for earlier storage writes. Server-side revocation is outside these four repairs.

## Next independent review

1. Verify `SHA256SUMS`, `baseline.sha256`, and patch reconstruction; compare candidate to the preserved baseline. Hashes demonstrate package consistency, not independent baseline authenticity.
2. Rerun the runner; confirm the expected baseline failures and candidate passes. Review the fixture boundaries above rather than treating extracted code as device coverage.
3. In a provisioned local test runtime, mount/unmount actual AuthProviders with delayed SecureStore writes; sign out with login and /me unresolved; restart after deletion completes; verify B survives old A cleanup and old error callbacks.
4. Retain the actual product route across A → signed out → B and UPC changes. Resolve/reject A's watch/share requests after switching; assert B's actions remain enabled, drafts reset, and no stale alerts/navigation occur. Include React StrictMode effect replay.
5. After the HTTP/DB gate is satisfied, run synthetic account isolation, real hashing, and database restart fixtures with external catalog calls denied. Preserve the existing unknown fairness verdict and unverified price provenance.

Stop after recording that evidence; no feature expansion or production deploy is authorized by this handoff.
