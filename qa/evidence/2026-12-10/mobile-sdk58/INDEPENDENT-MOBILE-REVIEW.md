# Fair independent mobile verification — December10,2026

Verdict: PASS for the complete TypeScript check, exact installed dependency tree, official Expo compatibility check, and six actual React lifecycle/rendering cases. Native device/SecureStore acceptance remains open.

## Source and runtime
The reviewed candidate comes from /tmp/fair-session-repair-20261210.ght7p4/candidate/mobile-demo. All source files remain byte-identical except this isolated package.json. No tracked application, active worktree, production service or native installation was changed.

The GitHub main tree624f8eb5ca83b4650369706fdf5af497f06cf0bd and phase-1 treee7e65a8cb66e2b6f62fe157378e39a12e45ff227 contain wildcard mobile dependencies and no lockfile. App configuration has no SDK pin. This reproducibility gap is verified, not assumed. The isolated test runtime therefore uses an explicit SDK58 decision backed by the official Expo compatibility map and TypeScript template. This does not approve a production SDK migration.

The locked runtime uses Expo58.1.2,React19.3.0,ReactNative0.88.2,TypeScript6.0.3,@types/react19.3.3. Every direct dependency has an exact version and package-lock.json pins transitive versions with integrity values. Expo Router's initially selected ReactDOM19.3.1 conflicted with the SDK's React19.3.0. Explicit ReactDOM19.3.0 from the same compatibility map resolved it without force or legacy-peer bypasses.

## Actual verification
- npm ci installed543packages with lifecycle scripts disabled. A disk-probe timeout stopped the first wrapper before it captured npm's exit. The installer completed and exited independently. No orphan or paused process remained. The replacement verifier confirmed every installed direct version against the lock and npm ls exited0.
- Full TypeScript tsc --noEmit exited0 in6.69seconds.
- Official Expo compatibility validation with normal public metadata access exited0 and reported dependencies up to date. The earlier offline warning was resolved with this online read-only check.
- Actual React19.3.0 StrictMode/AuthProvider/ProductScreen tests:6passed,0failed. Cases cover signout/remount while login stalls; signout/remount while profile stalls; old delayed credential writes followed by replacement provider and accountB; rendered watch/share/draft reset across accounts; stale accountA error JSON after accountB; late watch success after UPC change.
- Recorded workspace size658160KiB, approximately643MiB, below the2GiB budget.

The renderer exercised actual compiled TSX components and React effects, rather than extracted pre-JSX code or a hook simulator. Native components, SecureStore, router and network were controlled fixtures. React test renderer emits its deprecation warning; this is a bounded independent regression fixture, not the proposed permanent app test framework.

## Remaining gates and next action
Physical-device behavior, native SecureStore crash/deletion guarantees, native Expo build and store distribution remain unverified. PostgreSQL validation remains separate from the earlier successful FastAPI/SQLite checks. Preserve the candidate's existing unknown fairness/provenance behavior.

Integrate the reviewed source corrections plus an explicitly reviewed SDK/lock decision into the project's isolated git branch, then exercise the real native boundary on an existing configured test device. Do not report this report as native acceptance. No test link or production release was issued.

## Reproduction
The exact dependency set is app/package.json plus app/package-lock.json. npm ci --ignore-scripts --no-audit --no-fund installs it in a fresh isolated copy. resume-mobile-validation.py validates an existing installed tree and records stages/results with bounded subprocess cleanup. verify-react-lifecycle.cjs contains the actual React fixture. The original run-mobile-verification.py is retained only as failed-wrapper history and must not be used as the current continuation.
