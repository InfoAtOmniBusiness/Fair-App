"""Opt-in author acceptance harness. No provisioning, migration or teardown."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import socket

sys.path.insert(0, str(Path(__file__).resolve().parent))
from guard import validate

REPO = Path(__file__).resolve().parents[2]

def main(phase=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run-id', required=True)
    p.add_argument('--socket-dir', required=True)
    p.add_argument('--acknowledge', required=True)
    p.add_argument('--execute', action='store_true')
    args = p.parse_args()
    target = validate(args.run_id, args.socket_dir, args.acknowledge, os.environ)
    if not args.execute:
        raise ValueError('Runtime disabled: --execute is required')
    # Every subprocess revalidates before importing any third-party/API modules.
    if not phase:
        evidence = Path(tempfile.mkdtemp(prefix='fair-pg-author-evidence-'))
        hashes = {str(f.relative_to(REPO)): hashlib.sha256(f.read_bytes()).hexdigest()
                  for folder in ['api', 'qa/postgres-runtime']
                  for f in sorted((REPO / folder).glob('*.py'))}
        report = {'scope': 'author work, not independent QA', 'source_sha256': hashes,
                  'restart_boundary': 'API Python processes only; PostgreSQL server not restarted',
                  'phases': [], 'status': 'RUNNING'}
        print('Evidence:', evidence, flush=True)
        try:
            for phase in ['create', 'restart-delete', 'restart-deleted']:
                command = [sys.executable, '-I', '-c',
                           "import runpy,sys; script=sys.argv.pop(1); phase=sys.argv.pop(1); runpy.run_path(script)['main'](phase)",
                           str(Path(__file__).resolve()), phase,
                           '--run-id', args.run_id, '--socket-dir', args.socket_dir,
                           '--acknowledge', args.acknowledge, '--execute']
                with (evidence / (phase + '.log')).open('w') as out:
                    result = subprocess.run(command, env={}, stdout=out,
                                            stderr=subprocess.STDOUT, timeout=90)
                report['phases'].append({'phase': phase, 'exit': result.returncode})
                if result.returncode:
                    raise RuntimeError('Acceptance phase failed: ' + phase)
            report['status'] = 'PASS'
        finally:
            if report['status'] != 'PASS':
                report['status'] = 'FAIL'
            (evidence / 'results.json').write_text(json.dumps(report, indent=2) + '\n')
        return

    # libpq uses the exact Unix socket below, not Python sockets. Deny all
    # Python socket egress, including unexpected catalog/provider requests.
    def deny(*a, **kw):
        raise RuntimeError('Network forbidden in disposable acceptance fixture')
    socket.socket.connect = deny
    socket.socket.connect_ex = deny
    socket.create_connection = deny
    socket.getaddrinfo = deny
    os.environ.clear()  # no libpq service, passfile, role, host or SSL overrides
    os.environ['PGPASSFILE'] = '/dev/null'
    from sqlalchemy import create_engine, text
    from sqlalchemy.engine import URL
    url = URL.create('postgresql+psycopg', database=target['database'],
                     query={'host': target['socket'], 'port': '5432',
                            'connect_timeout': '5', 'passfile': '/dev/null'})
    engine = create_engine(url)
    with engine.connect() as conn:
        name, address, owner = conn.execute(text('SELECT current_database(), inet_server_addr(), '
            '(SELECT pg_get_userbyid(datdba) = current_user FROM pg_database WHERE datname=current_database())')).one()
        if name != target['database'] or address is not None or not owner:
            raise RuntimeError('Target identity / Unix socket / database ownership check failed')
        if phase == 'create':
            count = conn.execute(text("SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname !~ '^pg_' AND n.nspname <> 'information_schema'")).scalar_one()
            schemas = conn.execute(text("SELECT count(*) FROM pg_namespace WHERE nspname !~ '^pg_' AND nspname NOT IN ('public','information_schema')")).scalar_one()
            routines = conn.execute(text("SELECT count(*) FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname !~ '^pg_' AND n.nspname <> 'information_schema'")).scalar_one()
            types = conn.execute(text("SELECT count(*) FROM pg_type t JOIN pg_namespace n ON n.oid=t.typnamespace WHERE n.nspname !~ '^pg_' AND n.nspname <> 'information_schema'")).scalar_one()
            if count or schemas or routines or types:
                raise RuntimeError('Database must be empty; refusing existing application objects')
    engine.dispose()
    os.environ['DATABASE_URL'] = url.render_as_string(hide_password=False)
    os.environ['JWT_SECRET_KEY'] = 'synthetic-disposable-fair-acceptance-only-' + args.run_id
    sys.path.insert(0, str(REPO / 'api'))
    from fastapi.testclient import TestClient
    import main as api
    import db
    api.svc.fetch_openfoodfacts = deny
    client = TestClient(api.app)
    def check(condition, label):
        if not condition:
            raise AssertionError(label)
        print('PASS ' + label, flush=True)
    def request(method, path, status=200, token=None, **kwargs):
        headers = {'Authorization': 'Bearer ' + token} if token else {}
        response = client.request(method, path, headers=headers, **kwargs)
        check(response.status_code == status, method + ' ' + path + ' status ' + str(status))
        return response.json()
    password = 'synthetic-password-only-123'
    def login(label, status=200):
        return request('POST', '/api/auth/login', status, data={
            'username': label + '@example.com', 'password': password})
    if phase == 'create':
        with db.SessionLocal() as session:
            session.add(db.Product(upc='000000000001', name='Synthetic acceptance product', source='synthetic-test'))
            session.commit()
        request('GET', '/api/watchlist', 401)
        tokens = {}
        for label, price in [('a', 2.0), ('b', 3.0)]:
            tokens[label] = request('POST', '/api/auth/register', json={
                'email': label + '@example.com', 'password': password})['access_token']
            request('POST', '/api/watchlist', 201, tokens[label], json={'upc': '000000000001', 'target_price': price})
        request('POST', '/api/watchlist', 409, tokens['a'], json={'upc': '000000000001'})
        a = request('GET', '/api/watchlist', token=tokens['a'])
        request('DELETE', '/api/watchlist/' + str(a[0]['id']), 404, tokens['b'])
        with db.SessionLocal() as session:
            for label in ['a', 'b']:
                user = session.query(db.User).filter_by(email=label + '@example.com').one()
                check(api.bcrypt.verify(password, user.password_hash), 'persisted bcrypt ' + label)
                session.add(db.Scan(user_id=user.id, upc='synthetic-' + label, found=True))
            session.commit()
    else:
        b = login('b')['access_token']
        rows = request('GET', '/api/watchlist', token=b)
        check(len(rows) == 1 and rows[0]['target_price'] == 3.0, 'B watch survives restart isolated')
        if phase == 'restart-delete':
            a = login('a')['access_token']
            for label, token, price in [('a', a, 2.0), ('b', b, 3.0)]:
                data = request('GET', '/api/privacy/export', token=token)
                check(data['account']['email'] == label + '@example.com' and
                      len(data['watchlist']) == 1 and data['watchlist'][0]['target_price'] == price and
                      [s['upc'] for s in data['scans']] == ['synthetic-' + label], 'restart export isolation ' + label)
            item = request('GET', '/api/watchlist', token=a)[0]['id']
            request('DELETE', '/api/watchlist/' + str(item), token=a)
            check(request('GET', '/api/watchlist', token=a) == [], 'owner watch removal')
            request('POST', '/api/watchlist', 201, a, json={'upc': '000000000001', 'target_price': 2.0})
            request('DELETE', '/api/auth/account', token=a)
            for path in ['/api/auth/me', '/api/watchlist', '/api/privacy/export']:
                request('GET', path, 401, a)
        login('a', 401)
        with db.SessionLocal() as session:
            deleted = session.query(db.User).filter(db.User.deleted_at.is_not(None)).one()
            check(deleted.email == f'deleted_user_{deleted.id}@deleted.invalid' and deleted.password_hash == '!', 'persisted account anonymization')
            check(session.query(db.WatchlistItem).filter_by(user_id=deleted.id).count() == 0, 'deleted account watches removed')
            check(session.query(db.Scan).filter_by(upc='synthetic-a').one().user_id is None, 'deleted scan anonymized')
            if phase == 'restart-deleted':
                request('GET', '/api/auth/me', 401, api.make_token(deleted.id))
        data = request('GET', '/api/privacy/export', token=b)
        check(data['account']['email'] == 'b@example.com' and len(data['watchlist']) == 1 and
              [s['upc'] for s in data['scans']] == ['synthetic-b'], 'B preserved after deletion')
    client.close()
    db.engine.dispose()

if __name__ == '__main__':
    main()
