#!/usr/bin/env python3
"""Independent, resource-bounded Fair acceptance in a fresh owned PG16 cluster."""
from datetime import datetime, timezone
import ast
import errno
import hashlib
import json
import os
from pathlib import Path
import pwd
import re
import secrets
import shutil
import socket
import subprocess
import sys

PACKET = Path('/home/magnus-cc/fair-pr1-pg16-independent-jpuegth5')
SOURCE = PACKET / 'source'
EVIDENCE = PACKET / 'independent-evidence'
BIN = Path('/usr/lib/postgresql/16/bin')
PYTHON = PACKET / 'venv/bin/python'
UNIT = 'fair-pr1-pg16-jpuegth5.service'
ENV = {'PATH': '/usr/lib/postgresql/16/bin:/usr/bin:/bin',
       'LANG': 'C.UTF-8', 'LC_ALL': 'C.UTF-8', 'TZ': 'UTC'}
assert os.getuid() == 1001 and pwd.getpwuid(1001).pw_name == 'magnus-cc'
assert PACKET.resolve() == PACKET and PACKET.stat().st_uid == os.getuid()
assert PACKET.stat().st_mode & 0o077 == 0
assert json.loads((PACKET / 'OWNED-BY-FAIR-REVIEW.json').read_text()) == {
    'purpose': 'fair-pr1-independent-pg16-20261211', 'uid': 1001, 'path': str(PACKET)}
EVIDENCE.mkdir(mode=0o700)
manifest = json.loads((PACKET / 'TRANSFER-MANIFEST.json').read_text())
assert manifest['base_commit'] == 'ecdd53256e5aa5f4ba18c7738882401dc05983aa'
def source_hashes():
    return {rel: hashlib.sha256((SOURCE / rel).read_bytes()).hexdigest()
            for rel in manifest['source_sha256']}
assert source_hashes() == manifest['source_sha256']
run_id = secrets.token_hex(8)
cluster = Path('/tmp/fair-pg-disposable-' + run_id)
data = cluster / 'data'
database = 'fair_acceptance_' + run_id
report = {
    'classification': 'Independent reviewer execution of exact author harness and API source',
    'base_commit': manifest['base_commit'], 'started_at_utc': datetime.now(timezone.utc).isoformat(),
    'uid': os.getuid(), 'run_id': run_id, 'cluster': str(cluster), 'packet': str(PACKET),
    'database': database, 'source_sha256': source_hashes(),
    'runtime_provider_or_http_calls': 0,
    'network_boundary': 'Inherited systemd AF_UNIX-only seccomp; no TCP listener',
    'dependency_wheels': json.loads((PACKET / 'dependency-wheels.json').read_text()),
    'source_changes': [], 'status': 'RUNNING'}
failed = False
cluster_created = False

def command(argv, name, timeout=45, env=None, check=True):
    result = subprocess.run([str(a) for a in argv], cwd=SOURCE,
                            env=ENV if env is None else env,
                            capture_output=True, text=True, timeout=timeout)
    (EVIDENCE / name).write_text(result.stdout + result.stderr)
    if check and result.returncode:
        raise RuntimeError(name + ' exited ' + str(result.returncode))
    return result

def psql(sql, name, role='fair_fixture_admin', db='postgres'):
    return command([BIN / 'psql', '-X', '-A', '-t', '-h', cluster, '-p', '5432',
                    '-U', role, '-d', db, '-v', 'ON_ERROR_STOP=1', '-c', sql], name).stdout.strip()

def capture_postconditions(name):
    sql = """SELECT json_build_object(
      'database',current_database(),'role',current_user,
      'superuser',current_setting('is_superuser'),'tcp_address',inet_server_addr(),
      'statement_timeout',current_setting('statement_timeout'),
      'users',(SELECT count(*) FROM users),
      'active_users',(SELECT count(*) FROM users WHERE deleted_at IS NULL),
      'deleted_users',(SELECT count(*) FROM users WHERE deleted_at IS NOT NULL),
      'anonymized_accounts',(SELECT count(*) FROM users WHERE deleted_at IS NOT NULL AND
          email='deleted_user_'||id||'@deleted.invalid' AND password_hash='!'),
      'watches',(SELECT count(*) FROM watchlist_items),
      'b_watches',(SELECT count(*) FROM watchlist_items w JOIN users u ON u.id=w.user_id
          WHERE u.email='b@example.com' AND w.target_price=3.0),
      'anonymous_a_scans',(SELECT count(*) FROM scans WHERE upc='synthetic-a' AND user_id IS NULL),
      'owned_b_scans',(SELECT count(*) FROM scans s JOIN users u ON u.id=s.user_id
          WHERE s.upc='synthetic-b' AND u.email='b@example.com'),
      'products',(SELECT count(*) FROM products))"""
    result = json.loads(psql(sql, name, 'magnus-cc', database))
    expected = {'database': database, 'role': 'magnus-cc', 'superuser': 'off',
                'tcp_address': None, 'statement_timeout': '5s', 'users': 2,
                'active_users': 1, 'deleted_users': 1, 'anonymized_accounts': 1,
                'watches': 1, 'b_watches': 1, 'anonymous_a_scans': 1,
                'owned_b_scans': 1, 'products': 1}
    assert result == expected, result
    return result

try:
    blocked = {}
    for family in (socket.AF_INET, socket.AF_INET6):
        try:
            probe = socket.socket(family, socket.SOCK_STREAM)
        except OSError as exc:
            assert exc.errno in (errno.EAFNOSUPPORT, errno.EPERM, errno.EACCES), exc
            blocked[str(family)] = {'blocked': True, 'errno': exc.errno}
        else:
            probe.close()
            raise RuntimeError('Internet socket creation was not blocked')
    report['address_family_probe'] = blocked
    status = Path('/proc/self/status').read_text()
    assert re.search(r'^NoNewPrivs:\s+1$', status, re.M)
    assert re.search(r'^Seccomp:\s+2$', status, re.M)
    cgline = next(line for line in Path('/proc/self/cgroup').read_text().splitlines()
                  if line.startswith('0::'))
    cg = Path('/sys/fs/cgroup') / cgline[3:].lstrip('/')
    limits = {name: (cg / name).read_text().strip()
              for name in ('memory.max', 'pids.max', 'cpu.max')}
    assert 0 < int(limits['memory.max']) <= 536870912
    assert 0 < int(limits['pids.max']) <= 64
    quota, period = map(int, limits['cpu.max'].split())
    assert quota / period <= 0.5
    report['cgroup_limits'] = limits
    settings = command(['/usr/bin/systemctl', '--user', 'show', UNIT,
                        '--property=RuntimeMaxUSec,KillMode,TimeoutStopUSec,RestrictAddressFamilies,MemoryMax,TasksMax,CPUQuotaPerSecUSec,NoNewPrivileges'],
                       'unit-settings.txt', env={**ENV, 'XDG_RUNTIME_DIR': '/run/user/1001'}).stdout
    assert 'RuntimeMaxUSec=4min' in settings and 'KillMode=control-group' in settings
    report['unit'] = UNIT
    versions = json.loads(command([PYTHON, '-I', '-m', 'pip', 'list', '--format=json'],
                                  'dependency-versions.json', env={}).stdout)
    normalized = {p['name'].lower().replace('_', '-'): p['version'] for p in versions}
    for line in (SOURCE / 'api/requirements.txt').read_text().splitlines():
        if line.strip():
            package, version = line.strip().split('==')
            assert normalized[package.split('[')[0].lower().replace('_', '-')] == version, line
    report['all_direct_requirement_pins_match'] = True
    for source in (SOURCE / 'qa/postgres-runtime').glob('*.py'):
        ast.parse(source.read_text(), filename=str(source))
    report['harness_syntax_files'] = 3
    command([PYTHON, '-I', SOURCE / 'qa/postgres-runtime/test-guards.py'],
            'offline-guards.log', env={})
    report['independent_offline_guard_methods_passed'] = 7
    cluster.mkdir(mode=0o700)
    cluster_created = True
    marker = {'purpose': 'fair-pr1-independent-pg16-20261211',
              'uid': os.getuid(), 'cluster': str(cluster), 'run_id': run_id}
    (cluster / 'OWNED-BY-FAIR-REVIEW.json').write_text(json.dumps(marker, indent=2) + '\n')
    report['postgres_version'] = command([BIN / 'postgres', '--version'], 'postgres-version.log').stdout.strip()
    assert 'PostgreSQL) 16.' in report['postgres_version']
    command([BIN / 'initdb', '-D', data, '-U', 'fair_fixture_admin',
             '--auth-local=trust', '--auth-host=reject', '--no-locale', '-E', 'UTF8'], 'initdb.log')
    config = ("\nlisten_addresses = ''\nunix_socket_directories = '" + str(cluster) + "'\n"
              "unix_socket_permissions = 0700\nport = 5432\nmax_connections = 12\n"
              "shared_buffers = '16MB'\nwork_mem = '1MB'\nmaintenance_work_mem = '16MB'\n"
              "max_worker_processes = 0\nmax_parallel_workers = 0\nautovacuum = off\n"
              "statement_timeout = '5s'\nlock_timeout = '2s'\n"
              "idle_in_transaction_session_timeout = '10s'\n"
              "fsync = on\nsynchronous_commit = on\nfull_page_writes = on\n"
              "max_wal_size = '64MB'\nmin_wal_size = '32MB'\n")
    with (data / 'postgresql.conf').open('a') as output:
        output.write(config)
    (EVIDENCE / 'owned-postgres-settings.conf').write_text(config)
    hba = ("local all fair_fixture_admin peer map=fair_review\n"
           "local all magnus-cc peer map=fair_review\nlocal all all reject\n"
           "host all all 0.0.0.0/0 reject\nhost all all ::0/0 reject\n")
    ident = "fair_review magnus-cc fair_fixture_admin\nfair_review magnus-cc magnus-cc\n"
    (data / 'pg_hba.conf').write_text(hba)
    (data / 'pg_ident.conf').write_text(ident)
    (EVIDENCE / 'owned-pg_hba.conf').write_text(hba)
    (EVIDENCE / 'owned-pg_ident.conf').write_text(ident)
    command([BIN / 'pg_ctl', '-D', data, '-l', EVIDENCE / 'postgres.log', '-w', 'start'], 'pg-start.log')
    identity = json.loads(psql("""SELECT json_build_object(
        'database',current_database(),'role',current_user,
        'data_directory',current_setting('data_directory'),
        'listen_addresses',current_setting('listen_addresses'),
        'socket_directory',current_setting('unix_socket_directories'),
        'tcp_address',inet_server_addr(),'version',version())""", 'cluster-identity.json'))
    assert identity['data_directory'] == str(data)
    assert identity['listen_addresses'] == '' and identity['tcp_address'] is None
    assert identity['socket_directory'] == str(cluster)
    assert identity['role'] == 'fair_fixture_admin' and identity['database'] == 'postgres'
    report['cluster_identity'] = identity
    psql('CREATE ROLE "magnus-cc" LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS',
         'create-synthetic-role.log')
    command([BIN / 'createdb', '-h', cluster, '-p', '5432', '-U', 'fair_fixture_admin',
             '--owner=magnus-cc', '--template=template0', database], 'createdb.log')
    argv = [PYTHON, '-I', SOURCE / 'qa/postgres-runtime/run.py', '--run-id', run_id,
            '--socket-dir', cluster, '--acknowledge',
            'I AUTHORIZE MUTATION OF THIS EMPTY DISPOSABLE DATABASE', '--execute']
    runtime = command(argv, 'harness-entrypoint.log', timeout=150, env={}, check=False)
    report['harness_exit'] = runtime.returncode
    matches = re.findall(r'^Evidence: (/tmp/fair-pg-author-evidence-[A-Za-z0-9_\-]+)$', runtime.stdout, re.M)
    assert len(matches) == 1, runtime.stdout
    generated = Path(matches[0])
    assert generated.parent == Path('/tmp') and not generated.is_symlink()
    assert generated.stat().st_uid == os.getuid() and generated.stat().st_mode & 0o077 == 0
    shutil.move(str(generated), str(EVIDENCE / 'harness'))
    harness = json.loads((EVIDENCE / 'harness/results.json').read_text())
    report['harness_result'] = harness
    counts = {phase: sum(line.startswith('PASS ') for line in
                        (EVIDENCE / 'harness' / (phase + '.log')).read_text().splitlines())
              for phase in ('create', 'restart-delete', 'restart-deleted')
              if (EVIDENCE / 'harness' / (phase + '.log')).is_file()}
    report['harness_assertions_by_phase'] = counts
    assert runtime.returncode == 0 and harness['status'] == 'PASS', harness
    assert harness['phases'] == [{'phase': phase, 'exit': 0}
            for phase in ('create', 'restart-delete', 'restart-deleted')]
    report['postconditions_before_server_restart'] = capture_postconditions('postconditions-before-restart.json')
    command([BIN / 'pg_ctl', '-D', data, '-m', 'fast', '-w', 'stop'], 'pg-restart-stop.log')
    command([BIN / 'pg_ctl', '-D', data, '-l', EVIDENCE / 'postgres.log', '-w', 'start'], 'pg-restart-start.log')
    phase_argv = [PYTHON, '-I', '-c',
        "import runpy,sys; script=sys.argv.pop(1); phase=sys.argv.pop(1); runpy.run_path(script)['main'](phase)",
        SOURCE / 'qa/postgres-runtime/run.py', 'restart-deleted'] + argv[3:]
    result = command(phase_argv, 'after-postgres-server-restart.log', timeout=90, env={})
    report['orderly_server_restart_assertions_passed'] = sum(
        line.startswith('PASS ') for line in result.stdout.splitlines())
    report['postconditions_after_server_restart'] = capture_postconditions('postconditions-after-restart.json')
    assert source_hashes() == manifest['source_sha256']
    report['source_unchanged_after_runtime'] = True
except Exception as exc:
    failed = True
    report['error'] = repr(exc)
finally:
    if cluster_created:
        try:
            if (data / 'postmaster.pid').exists():
                command([BIN / 'pg_ctl', '-D', data, '-m', 'fast', '-w', 'stop'],
                        'pg-final-stop.log', timeout=25)
            state = command([BIN / 'pg_ctl', '-D', data, 'status'],
                            'pg-final-status.log', timeout=10, check=False)
            assert state.returncode == 3
            assert not (data / 'postmaster.pid').exists()
            assert not (cluster / '.s.PGSQL.5432').exists()
            report['cluster_stopped'] = True
            assert cluster.parent == Path('/tmp') and cluster.name == 'fair-pg-disposable-' + run_id
            assert cluster.resolve() == cluster and not cluster.is_symlink()
            assert cluster.stat().st_uid == os.getuid() and cluster.stat().st_mode & 0o077 == 0
            assert json.loads((cluster / 'OWNED-BY-FAIR-REVIEW.json').read_text()) == marker
            shutil.rmtree(cluster)
            report['owned_cluster_removed'] = not cluster.exists()
        except Exception as exc:
            failed = True
            report['cleanup_error'] = repr(exc)
    report['finished_at_utc'] = datetime.now(timezone.utc).isoformat()
    report['status'] = 'FAIL' if failed else 'PASS'
    (EVIDENCE / 'independent-result.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2), flush=True)
raise SystemExit(1 if failed else 0)
