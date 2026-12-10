# Reviewed Fair corrections and bounded QA

This branch integrates the independently reviewed API/mobile corrections onto `phase-1` commit `e7e65a8cb66e2b6f62fe157378e39a12e45ff227`. It does not merge into main, release a native build, or establish a ready test link.

## Behavior repaired

- Signout clears the active session immediately and removes persisted credentials without waiting for login/profile network requests. Credential operations share ordering across provider lifetimes. Old writes are cleaned up before a newer account writes its token.
- Protected responses, including delayed error JSON and rejected transports, are checked against the current session before reaching UI state.
- Product watch/share/draft state resets by account and UPC. Unmounted callbacks discard later results and UI effects.
- Watchlist/account state follows authentication changes. Prices require a positive decimal input. Passwords, JWT subjects/expiry, and API price fields receive explicit validation.
- API startup requires an explicitly configured JWT secret of at least 32 UTF-8 bytes. Empty or legacy demo secrets fail startup. Existing `DATABASE_URL` takes precedence over the serverless demo fallback.
- Comparison responses identify observation time/source and retain an unknown fairness verdict while observations/store locations remain unverified.

## Verified evidence

The December 10 snapshot in `evidence/2026-12-10` records these completed gates:

| Gate | Verified result | Boundary |
|---|---|---|
| Focused original regression suites | 121 assertions passed | Synthetic source/controller fixtures |
| Four-repair race cases |19 passed; unchanged baseline 4 pass / 15 fail | Controlled async storage/network and extracted screen logic |
| Independent source review | Four reported defects repaired | Code inspection and exact source hashes |
| Real HTTP/database layer |38 assertions plus 8 fresh-process assertions passed | FastAPI ASGI, SQLAlchemy file SQLite, real bcrypt/EmailStr/JWT, two synthetic accounts |
| Full TypeScript | `tsc --noEmit` passed | Explicit isolated SDK 58 runtime |
| Dependency validation | Exact lock/install validation and official Expo online compatibility check passed | QA runtime only |
| Actual React lifecycle |6 passed / 0 failed | React StrictMode and compiled AuthProvider/ProductScreen; native APIs/router/network controlled |

Native Expo/SecureStore crash and deletion behavior, physical-device acceptance, a native build, release preflight, PostgreSQL runtime acceptance, and verified retailer-price/location ingestion remain open. No live customer/payment action was used by these fixtures. Source evidence is independent of a production deployment.

The main/phase-1 mobile manifests contain wildcard dependencies and no lock. `mobile-sdk58` is an explicitly isolated reproducible verification runtime based on Expo 58.1.2's published compatibility map and its official TypeScript template. Its exact manifest/lock does not replace `mobile-demo/package.json`. Production SDK selection requires a separate explicit integration decision.

## Reproduce selected gates

Use Node 22.13 or newer on the 22 line, or another SDK 58-supported Node version. The recorded run used Node 22.23.1. Use a Python environment containing the pinned API requirements for Python/HTTP checks. These commands create fresh temporary source copies and retain their evidence directories. They do not read `.env` files or the bundled demo database.

```sh
python3 qa/verify-source.py
python3 qa/run-focused.py --python /path/to/api-venv/bin/python
python3 qa/http-sqlite/run.py --python /path/to/api-venv/bin/python
npm ci --ignore-scripts --no-audit --no-fund --prefix qa/mobile-sdk58
python3 qa/mobile-sdk58/run.py
```

`--prepare-only` on each runner verifies and prepares its isolated source layout without rerunning completed checks. The HTTP runner uses two synthetic accounts and blocks outbound socket connections. The mobile fixture mocks network/native boundaries and does not start Metro, an Expo build, a simulator or a device session. The official Expo compatibility check reads public dependency metadata with telemetry disabled.

The version-specific React renderer emits its deprecation warning. It is a bounded review fixture, not a proposed permanent native test architecture. Passlib also logs a trapped bcrypt-version warning even though actual hashing and verification passed. Both are recorded rather than hidden.

`source-hashes.json` identifies exact integrated source files. Original manifest/checksum records under each evidence group describe the original full isolated packages, including files intentionally omitted from Git. `COMMITTED-EVIDENCE-SHA256SUMS.txt` describes the files included in this commit. No local dependency tree, npm cache, database, synthetic token state or credential file is committed.
