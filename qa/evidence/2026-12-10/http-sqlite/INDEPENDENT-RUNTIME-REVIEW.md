# Fair independent runtime verification — December 10, 2026

Verdict: PASS within the real FastAPI ASGI / file-backed SQLite boundary.

Recovered an existing provisioned Python runtime at /tmp/fair-qa-20261209.7myrTN/venv/bin/python. Reused it read-only. Copied candidate/api without modifying the original. All copied source hashes match the candidate exactly.

Completed 38 parent assertions and 8 additional assertions in a fresh Python process. Verification covers real FastAPI request validation, actual bcrypt hashing/verification, Pydantic EmailStr, JWT rejection, two-account watchlist/export isolation, cross-account deletion denial, account deletion invalidating auth, persisted data after restart, and unknown fairness for unverified observations. No database model or auth dependency was substituted. Requests used ASGI TestClient without opening a network listener. Outbound socket connections were explicitly denied.

Installed versions: FastAPI 0.115.6, SQLAlchemy 2.0.36, passlib 1.7.4, bcrypt 4.2.1, email-validator 2.2.0, httpx 0.28.1, pydantic 2.10.4, pydantic-settings 2.7.0, PyJWT 2.10.1, python-multipart 0.0.20, uvicorn 0.32.1.

Passlib logs a trapped bcrypt-version AttributeError. Hashing and verification both succeeded. This warning remains a compatibility maintenance issue, not a failed assertion.

Remaining gates: PostgreSQL (psycopg absent), real React/Expo rendering/provider lifecycle, native SecureStore crash/failure behavior, full TypeScript check, and physical-device testing. Prior Fair mobile directories contain dataless node_modules files: macOS reports compressed,dataless and reads return Errno 11 Resource deadlock avoided. The FABLE mobile-demo copy has no installed packages. Known global and current artifact runtime module roots contain no usable React/Expo/TypeScript packages. No installation, hydration, existing worktree mutation, or live endpoint call was attempted.

To reproduce: copy verify.py and the api directory into a fresh empty isolated directory, then invoke the existing venv Python with -I on that directory's verify.py. The script creates synthetic state and SQLite files locally; do not rerun against an existing evidence database. Synthetic tokens in synthetic-state.json are test fixtures only and never leave the isolated directory.
