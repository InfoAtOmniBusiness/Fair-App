"""Offline tests: reject dependency imports and socket use before validation."""
import builtins
import contextlib
import io
import os
from pathlib import Path
import runpy
import socket
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent))
from guard import ACK, validate

class Guards(unittest.TestCase):
    def setUp(self):
        self.run_id = os.urandom(8).hex()
        self.path = Path('/tmp/fair-pg-disposable-' + self.run_id)
        self.path.mkdir(mode=0o700)
        self.addCleanup(self.path.rmdir)
    def valid(self, **changes):
        values = dict(run_id=self.run_id, socket_dir=str(self.path), acknowledgement=ACK, environ={})
        values.update(changes)
        return validate(**values)
    def test_valid_offline_target(self):
        self.assertEqual(self.valid()['database'], 'fair_acceptance_' + self.run_id)
    def test_rejected_inputs(self):
        cases = [dict(acknowledgement=''), dict(acknowledgement='yes'),
                 dict(run_id='production'), dict(run_id='../x'), dict(run_id='A'*16),
                 dict(socket_dir='/var/run/postgresql'), dict(socket_dir='localhost'),
                 dict(socket_dir='postgresql://user:password@host/db'),
                 dict(socket_dir=str(self.path) + '/..')]
        for key in ['DATABASE_URL', 'JWT_SECRET_KEY', 'PGHOST', 'PGSERVICE', 'PGPASSFILE', 'PGPASSWORD', 'PGOPTIONS', 'PGPORT', 'PGUSER']:
            cases.append(dict(environ={key: ''}))
        for case in cases:
            with self.subTest(case=case), self.assertRaises(ValueError):
                self.valid(**case)
    def test_permissions(self):
        self.path.chmod(0o755)
        with self.assertRaises(ValueError): self.valid()
    def test_missing_directory(self):
        with self.assertRaises(ValueError): self.valid(run_id='0'*16, socket_dir='/tmp/fair-pg-disposable-'+'0'*16)
    def test_symlink(self):
        self.path.rmdir()
        with tempfile.TemporaryDirectory() as target:
            self.path.symlink_to(target)
            try:
                with self.assertRaises(ValueError): self.valid()
            finally:
                self.path.unlink()
                self.path.mkdir(mode=0o700)
    def test_wrong_owner(self):
        with patch('guard.os.getuid', return_value=-1), self.assertRaises(ValueError): self.valid()
    def test_entrypoint_refuses_before_import_or_network(self):
        original_import = builtins.__import__
        def blocked(name, *a, **kw):
            if name.split('.')[0] in {'sqlalchemy', 'psycopg', 'fastapi', 'main', 'db'}:
                raise AssertionError('Runtime dependency imported in offline guard test: ' + name)
            return original_import(name, *a, **kw)
        base = ['run.py', '--run-id', self.run_id, '--socket-dir', str(self.path), '--acknowledge', ACK]
        cases = [(base, {}), (base + ['--execute'], {'PGHOST': 'production'}),
                 (['run.py', '--execute'], {})]
        for argv, env in cases:
            with self.subTest(argv=argv, env=env), patch.dict(os.environ, env, clear=True), patch.object(sys, 'argv', argv), patch('builtins.__import__', side_effect=blocked), patch.object(socket.socket, 'connect', side_effect=AssertionError('network')), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises((ValueError, SystemExit)):
                    runpy.run_path(str(Path(__file__).with_name('run.py')), run_name='__main__')

if __name__ == '__main__':
    unittest.main(verbosity=2)
