# Disposable PostgreSQL acceptance (author work)

Prepared against Fair commit ecdd532. This harness is author implementation,
not independent QA. No PostgreSQL execution is claimed by adding these files.
Existing December 10 SQLite/mobile evidence is preserved and is not rerun.

## Safety and prerequisites

Runtime is opt-in with `--execute` plus an exact acknowledgement. Before importing
SQLAlchemy or the API, each process requires a 16-character lowercase hex run ID,
an existing user-owned mode-0700 directory `/tmp/fair-pg-disposable-<run-id>`, and
no ambient `PG*`, `DATABASE_URL`, or `JWT_SECRET_KEY` variables. It accepts no URL,
password, remote hostname, role, or provider configuration. Use `env -i`.

A separately provisioned, empty, disposable PostgreSQL database must already
exist as `fair_acceptance_<run-id>`. The server must expose its Unix socket only
in the specified directory at port 5432 and permit the OS user to connect without
passwords (for example peer authentication). That user must own the database.
The interpreter must already contain the pinned `api/requirements.txt`, including
psycopg. This harness does not provision servers, create/drop databases, install
packages, read .env files, or run production migrations. No provisioning command
was executed or is included here.

The first runtime phase checks actual database identity, Unix socket connection,
ownership, and absence of non-system relations, additional schemas, routines and
types before importing `main`, whose existing `init_db()` creates API tables.
The harness then writes synthetic users/products/scans/watchlists. Python socket
connections and catalog fetches are denied. libpq connects exclusively through the
validated socket, with an empty inherited environment and passfile `/dev/null`.
The socket directory/name/ownership and explicit operator acknowledgement are
safety boundaries, not proof that an operator has provisioned a disposable server.
Use a dedicated disposable server and do not expose it to concurrent writers.

No automatic teardown is attempted. Success or failure leaves synthetic data in
that disposable database for inspection; do not rerun against it. A fresh empty
database and run ID are required for another acceptance run. The operator owns
later disposal of the dedicated server/database. No production cleanup is allowed.

## Offline commands (no DB or runtime dependencies)

Run from the worktree root:

```sh
python3 -I qa/postgres-runtime/test-guards.py
python3 -I -c "import ast,pathlib; files=sorted(pathlib.Path('qa/postgres-runtime').glob('*.py')); [ast.parse(p.read_text(),filename=str(p)) for p in files]; print('Syntax PASS:', len(files), 'files')"
git diff --check
```

The suite covers valid target parsing, acknowledgement, malformed IDs, URL/remote
and wrong paths, missing directories, permissions, ownership, symlinks, ambient
libpq/JWT settings, and entrypoint rejection before runtime dependency imports or
socket connections. It does not test a real PostgreSQL server or SQL execution.

## Future opt-in runtime command (UNEXECUTED)

Only after separately provisioning the prerequisites above, replace the example
run ID with the exact ID used for that disposable database and socket. Set
`FAIR_PG_PYTHON` to the absolute path of an already provisioned interpreter.
These shell variables are inputs to the command, not credentials:

```sh
FAIR_PG_PYTHON=/absolute/path/to/existing/api-venv/bin/python
FAIR_PG_RUN_ID=0123456789abcdef
env -i "$FAIR_PG_PYTHON" -I qa/postgres-runtime/run.py \
  --run-id "$FAIR_PG_RUN_ID" \
  --socket-dir "/tmp/fair-pg-disposable-$FAIR_PG_RUN_ID" \
  --acknowledge 'I AUTHORIZE MUTATION OF THIS EMPTY DISPOSABLE DATABASE' \
  --execute
```

The runner prints a fresh `/tmp/fair-pg-author-evidence-*` directory and writes
phase logs plus results.json with source SHA-256 hashes and exit codes. Exceptions,
assertion failures and timeouts produce failure status; later phases do not run.
Synthetic passwords/tokens are not emitted as evidence. Runtime dependencies may
emit their own diagnostics. Evidence should be reviewed before distribution.

Three separate Python processes use real FastAPI ASGI TestClient, SQLAlchemy,
psycopg and PostgreSQL: create synthetic A/B with distinct watch targets; restart
and verify identity/export isolation, owner removal and account deletion; restart
again and verify deletion remains enforced while B's data persists. Scan rows are
inserted directly as fixtures because the current public product lookup records
anonymous scans. A valid synthetic token for the deleted ID tests the persisted
authorization denial after the second restart. This is API-process persistence,
not a PostgreSQL server restart, network HTTP listener or device test.

## Open gates

- This entire PostgreSQL runtime sequence, including SQL preflight and libpq
  behavior, remains unexecuted until the separately provisioned runtime is used.
- PostgreSQL server restart/crash durability, concurrent writes and independent
  review are not covered by this author harness.
- Native Expo/SecureStore crash/deletion behavior, physical-device acceptance,
  native build/release preflight and verified retailer/location ingestion remain
  open per the integrated QA README. Completed SQLite/mobile checks stay completed.
