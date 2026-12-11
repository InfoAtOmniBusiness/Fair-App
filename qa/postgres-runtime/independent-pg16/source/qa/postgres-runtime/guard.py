"""Standard-library-only, fail-closed target validation; never opens a DB."""
import os
import re
from pathlib import Path

ACK = 'I AUTHORIZE MUTATION OF THIS EMPTY DISPOSABLE DATABASE'

def validate(run_id, socket_dir, acknowledgement, environ):
    if acknowledgement != ACK:
        raise ValueError('Explicit disposable-database acknowledgement required')
    if not re.fullmatch(r'[a-f0-9]{16}', run_id or ''):
        raise ValueError('Run ID must be exactly 16 lowercase hex characters')
    expected = Path('/tmp') / ('fair-pg-disposable-' + run_id)
    supplied = Path(socket_dir)
    if str(supplied) != str(expected) or supplied.is_symlink():
        raise ValueError('Only the exact per-run disposable Unix socket directory is allowed')
    if not supplied.is_dir() or supplied.resolve() != expected.resolve():
        raise ValueError('Disposable socket directory must already exist')
    if supplied.stat().st_uid != os.getuid() or supplied.stat().st_mode & 0o077:
        raise ValueError('Disposable socket directory must be owned by this user and mode 0700')
    if any(k.startswith('PG') or k in {'DATABASE_URL', 'JWT_SECRET_KEY'} for k in environ):
        raise ValueError('Ambient database/JWT configuration forbidden; use env -i')
    return {'database': 'fair_acceptance_' + run_id, 'socket': str(supplied), 'port': 5432}
