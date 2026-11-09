"""Foreground, disposable G16 backup verification; always removes its own container."""
import hashlib
import json
import subprocess
import time
from pathlib import Path

import migrate_domain_subject as migration
import store_pg as pg

IMAGE = 'public.ecr.aws/supabase/postgres:17.6.1.134'
NAME = 'lh-g16-backup-local'
BACKUP = Path.home() / '.local/share/lazy-harness-v2/backups/knowledge-20261009T112043Z.dump'
SHA = 'e082d5f252b5206ecbb8e88c0e478a81773c6a6b017a1f78bc45832b7237744d'
OUT = Path(__file__).resolve().parents[2] / '.local/g16'


def docker(*args, **kw):
    return subprocess.run(['docker', *args], check=True, capture_output=True, **kw)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    assert hashlib.sha256(BACKUP.read_bytes()).hexdigest() == SHA
    assert not docker('ps', '-a', '--filter', f'name=^/{NAME}$', '--format', '{{.Names}}').stdout.strip()
    docker('image', 'inspect', IMAGE)
    started = False
    try:
        docker('run', '-d', '--rm', '--name', NAME, '-p', '127.0.0.1::5432', '-e', 'POSTGRES_PASSWORD=localtest', IMAGE)
        started = True
        port = docker('port', NAME, '5432/tcp').stdout.decode().strip().rsplit(':', 1)[-1]
        dsn = f'postgresql://postgres:localtest@127.0.0.1:{port}/postgres'
        for _ in range(120):
            try:
                with pg.connect(dsn) as conn, conn.cursor() as cur:
                    cur.execute('select 1')
                break
            except pg.driver.Error:
                time.sleep(1)
        else:
            raise RuntimeError('local postgres did not start')
        with pg.connect(dsn) as conn, conn.cursor() as cur:
            cur.execute('create schema if not exists extensions; create extension if not exists vector with schema extensions; create extension if not exists pg_trgm with schema extensions')
        docker('cp', str(BACKUP), NAME + ':/tmp/g16.dump')
        restored = subprocess.run(['docker', 'exec', NAME, 'pg_restore', '-U', 'postgres', '-d', 'postgres',
                                  '--no-owner', '--no-privileges', '--exit-on-error', '/tmp/g16.dump'], capture_output=True)
        (OUT / 'restore.log').write_bytes(restored.stdout + restored.stderr)
        restored.check_returncode()
        with pg.connect(dsn) as conn, conn.cursor() as cur:
            before = migration.hashes(cur)
        dry = migration.migrate(dsn)
        with pg.connect(dsn) as conn, conn.cursor() as cur:
            cur.execute("select to_regclass('knowledge.g16_migration')")
            assert cur.fetchone()[0] is None, 'dry run leaked DDL'
            assert migration.hashes(cur) == before
        applied = migration.migrate(dsn, True)
        again = migration.migrate(dsn, True)
        assert again['already_applied']
        assert dry['report'] == applied['report']
        with pg.connect(dsn) as conn, conn.cursor() as cur:
            assert migration.hashes(cur) == before
        report = {'backup_sha256': SHA, 'image': IMAGE, 'dry_run_rollback': True,
                  'idempotent': True, **applied}
        (OUT / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps(report, ensure_ascii=False, indent=2))
    finally:
        if started:
            docker('rm', '-f', '-v', NAME)
            assert not docker('ps', '-a', '--filter', f'name=^/{NAME}$', '--format', '{{.Names}}').stdout.strip()
            print('disposable container removed')


if __name__ == '__main__':
    main()
