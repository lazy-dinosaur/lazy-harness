"""Explicit owned-local integration: python3 probe_validation_receipts_pg.py --run-owned-local.

No pytest/conftest import, config lookup, service startup or DB work at import time.
Only the cached sanctioned image is used; no existing DSN is accepted.
Artifacts contain synthetic probe results/ownership/hashes, never passwords or DSNs.
"""
import argparse
import contextlib
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import time
from unittest.mock import Mock, patch
from uuid import uuid4

IMAGE = 'public.ecr.aws/supabase/postgres:17.6.1.134'
LABEL = 'lazy-harness.g16-receipt-probe'
RUNNER = Path(__file__).resolve().parent
ROOT = RUNNER.parents[1]
ARTIFACTS = ROOT / '.local/g16-tool-enforcement-pg-integration'
MIGRATIONS = (
    '0001_knowledge_init', '0002_search_and_cost', '0003_embedding_hybrid',
    '0004_work_unit_baseline', '0005_domain_type', '0006_rules',
    '0007_harness_rules_out', '0008_embedding_any_dim', '0009_subject_dictionary',
    '0010_fact_form', '0011_structure_fill_once', '0012_contradiction_resolution',
    '0013_declared_alias', '0014_subject_merge', '0015_source_review_receipt',
    '0016_source_correction', '0017_source_hint_resolution', '0018_source_metadata_repair',
    '0019_domain_subject', '0020_partition_actor', '0021_subject_type', '0022_subject_parent')
SOURCE_FILES = ('write_contract.py', 'validation_receipts.py', 'store_pg.py',
                'knowledge_cli.py', 'store.py', 'worktime_driver.py',
                'migrations/0023_validation_receipt.sql')
RECORD = '.lazy-harness/spec/v2-knowledge-module-schema-delta.md'


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str) + '\n')


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def protected_run5_hashes():
    home = RUNNER / 'scale-04/pilot-area-10/state'
    names = ('plan.json', 'place-write-complete.json', 'readback.json', 'database.dump', 'paid.jsonl')
    return {str((home / n).relative_to(ROOT)): sha(home / n) for n in names}


class OwnedFixture:
    def __init__(self, out):
        self.out = out
        self.job = uuid4().hex
        self.name = 'lh-g16-receipt-' + self.job
        self.cid = None
        self.port = None
        self.volumes = []
        self.docker_path = shutil.which('docker')
        self.context = None
        self.endpoint = None
        self.image_id = None
        self.allowed_process = None
        self.raw_driver_connect = None
        self.allowed_dsns = set()
        self.manifest = dict(job=self.job, label={LABEL: self.job}, name=self.name,
                             cleanup={'status': 'not-created'})

    def docker(self, *args, timeout=30, env=None, check=True, input_sql=None):
        if self.endpoint:
            cmd = [self.docker_path, '--host', self.endpoint, *args]
        else:
            cmd = [self.docker_path, *args]
        self.allowed_process = tuple(cmd)
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                                    env=env or self.process_env, input=input_sql)
        finally:
            self.allowed_process = None
        if check and result.returncode:
            raise RuntimeError('docker ' + args[0] + ' failed (output withheld; no credentials logged)')
        return result

    def preflight(self):
        if not self.docker_path or not importlib.util.find_spec('psycopg2'):
            raise RuntimeError('required installed Docker/psycopg2 missing')
        # Retain only local process necessities; do not forward personal DSNs/keys/config.
        self.process_env = {k: os.environ[k] for k in ('PATH', 'HOME', 'LANG') if k in os.environ}
        self.context = self.docker('context', 'show').stdout.strip()
        # Explicit context prevents environment DOCKER_HOST/DOCKER_CONTEXT overrides.
        self.endpoint = self.docker('context', 'inspect', self.context,
                                    '--format', '{{.Endpoints.docker.Host}}').stdout.strip()
        if not self.endpoint.startswith('unix:///'):
            raise RuntimeError('STOP: Docker context is not a local unix endpoint')
        self.image_id = self.docker('image', 'inspect', IMAGE, '--format', '{{.Id}}').stdout.strip()
        self.docker('info', '--format', '{{.ServerVersion}}')
        self.manifest.update(context=self.context, endpoint=self.endpoint, image=IMAGE, image_id=self.image_id,
                             driver='psycopg2', pull='never', conftest_imported=False)
        save(self.out / 'resource-manifest.json', self.manifest)

    def inspect_owned(self, *, allow_port_change=False):
        if not self.cid:
            raise AssertionError('fixture not created')
        data = json.loads(self.docker('inspect', self.cid).stdout)[0]
        assert data['Id'] == self.cid and data['Name'] == '/' + self.name, 'fixture ID/name mismatch'
        assert data['Config']['Labels'].get(LABEL) == self.job, 'fixture label mismatch'
        assert data['Image'] == self.image_id, 'fixture image mismatch'
        assert not data['HostConfig']['Binds'] and not data['HostConfig']['Privileged'], 'unsafe mount/privilege'
        assert all(m['Type'] == 'volume' for m in data['Mounts']), 'unowned mount'
        ports = data['NetworkSettings']['Ports'].get('5432/tcp')
        assert ports and len(ports) == 1 and ports[0]['HostIp'] == '127.0.0.1', 'non-loopback port'
        port = int(ports[0]['HostPort'])
        if self.port is not None and not allow_port_change:
            assert port == self.port, 'mapped port changed'
        self.port = port
        self.volumes = [m['Name'] for m in data['Mounts']]
        return data

    def create(self):
        password = secrets.token_urlsafe(30)
        env = dict(self.process_env, POSTGRES_PASSWORD=password)
        result = self.docker('run', '--pull=never', '-d', '--name', self.name,
                             '--label', LABEL + '=' + self.job, '-p', '127.0.0.1::5432',
                             '-e', 'POSTGRES_PASSWORD', self.image_id, timeout=45, env=env)
        self.cid = result.stdout.strip()
        assert len(self.cid) == 64 and all(c in '0123456789abcdef' for c in self.cid), 'invalid container id'
        self.inspect_owned()
        self.manifest.update(container_id=self.cid, port=self.port, volumes=self.volumes,
                             cleanup={'status': 'pending'})
        save(self.out / 'resource-manifest.json', self.manifest)
        import psycopg2
        from psycopg2 import sql
        self.raw_driver_connect = psycopg2.connect
        options = '-c statement_timeout=10000 -c lock_timeout=3000'
        admin = psycopg2.extensions.make_dsn(host='127.0.0.1', port=self.port, dbname='postgres',
                    user='postgres', password=password, connect_timeout=2, options=options)
        self.allowed_dsns.add(admin)
        self.wait_ready(admin)
        user = 'probe_' + self.job
        db = 'receipt_' + self.job
        own_password = secrets.token_urlsafe(30)
        # Supabase's postgres login is not a superuser. Use ONLY this owned
        # container's trusted local socket admin to bootstrap the disposable owner.
        # Password SQL goes through stdin, never process arguments or saved logs.
        with contextlib.closing(self.guarded_connect(admin)) as conn:
            setup = sql.SQL('create role {} login superuser password {}; create database {} owner {};').format(
                sql.Identifier(user), sql.Literal(own_password), sql.Identifier(db), sql.Identifier(user)).as_string(conn)
        self.inspect_owned()
        self.docker('exec', '-i', self.cid, 'psql', '-X', '-v', 'ON_ERROR_STOP=1',
                    '-U', 'supabase_admin', '-d', 'postgres', input_sql=setup)
        with contextlib.closing(self.guarded_connect(admin)) as conn:
            with conn, conn.cursor() as cur:
                for role in ('anon', 'authenticated'):
                    cur.execute('select 1 from pg_roles where rolname=%s', (role,))
                    if cur.fetchone() is None:
                        cur.execute(sql.SQL('create role {} nologin').format(sql.Identifier(role)))
        self.dsn = psycopg2.extensions.make_dsn(host='127.0.0.1', port=self.port, dbname=db,
                    user=user, password=own_password, connect_timeout=2, options=options)
        self.allowed_dsns = {self.dsn}
        self.manifest.update(container_id=self.cid, port=self.port, database=db, user=user,
                             volumes=self.volumes, role_note='fixture-only superuser; NOT product writer-role split',
                             cleanup={'status': 'pending'})
        save(self.out / 'resource-manifest.json', self.manifest)

    def guarded_connect(self, dsn, *args, **kwargs):
        assert not args and not kwargs and isinstance(dsn, str) and dsn in self.allowed_dsns, 'foreign DSN refused'
        self.inspect_owned()  # immutable ID+label+image+binding, not DSN substring matching
        conn = self.raw_driver_connect(dsn)
        with conn.cursor() as cur:
            cur.execute('select current_database(),current_user,inet_server_port()')
            db, user, port = cur.fetchone()
            import psycopg2
            parsed = psycopg2.extensions.parse_dsn(dsn)
            assert (db, user, port) == (parsed['dbname'], parsed['user'], 5432), 'connected identity mismatch'
        return conn

    def wait_ready(self, dsn):
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            try:
                with contextlib.closing(self.guarded_connect(dsn)) as conn:
                    with conn.cursor() as cur:
                        cur.execute('select 1')
                return
            except Exception as exc:
                import psycopg2
                if not isinstance(exc, psycopg2.OperationalError):
                    raise
                time.sleep(.5)
        raise TimeoutError('owned PostgreSQL readiness deadline')

    def audit(self, event, args):
        if event == 'subprocess.Popen':
            assert tuple(args[1]) == self.allowed_process, 'application/model child forbidden'
        elif event == 'socket.connect':
            address = args[1]
            assert isinstance(address, tuple) and address[:2] == ('127.0.0.1', self.port), 'non-fixture network forbidden'
        elif event == 'socket.getaddrinfo':
            assert args[0] == '127.0.0.1' and int(args[1]) == self.port, 'foreign DNS forbidden'
        elif event == 'os.system':
            raise AssertionError('shell forbidden')

    def cleanup(self):
        if not self.cid:
            return
        self.inspect_owned(allow_port_change=True)  # cleanup owns ID+label, not an ephemeral port
        self.docker('rm', '-f', '-v', self.cid, timeout=30)
        assert self.docker('inspect', self.cid, check=False).returncode != 0, 'container remains'
        for volume in self.volumes:
            assert self.docker('volume', 'inspect', volume, check=False).returncode != 0, 'owned anonymous volume remains'
        self.manifest['cleanup'] = dict(status='confirmed', container_absent=True,
                                         owned_volumes_absent=True, volumes=self.volumes)
        save(self.out / 'resource-manifest.json', self.manifest)


def run_probes(fx, out, result):
    import config
    # No original config.load call, even during embed import; never acquire an existing DSN.
    synthetic = dict(default_host='probe-' + fx.job, embed_provider='local', embed_model_dir=str(out / 'no-model'))
    os.environ['LH_EMBED_PROVIDER'] = 'local'
    os.environ.pop('LH_EMBED_CACHE_DIR', None)
    os.environ['HF_HUB_OFFLINE'] = '1'
    os.environ['TRANSFORMERS_OFFLINE'] = '1'
    with patch.object(config, 'load', return_value=synthetic):
        import store_pg as pg
        import knowledge_cli as cli
        import write_contract as wc
        import validation_receipts as vr
        import worktime_driver as wd
        import embed
        assert 'conftest' not in sys.modules
        denied = Mock(side_effect=AssertionError('model/embedding invocation forbidden'))
        with contextlib.ExitStack() as stack:
            stack.enter_context(patch.object(pg.driver, 'connect', side_effect=fx.guarded_connect))
            for name in ('encode_query', 'encode_queries', 'encode_passages'):
                stack.enter_context(patch.object(embed, name, denied))
            dsn, host = fx.dsn, synthetic['default_host']

            def query(sql, args=()):
                with pg.connect(dsn) as conn, conn.cursor() as cur:
                    cur.execute(sql, args)
                    return cur.fetchall() if cur.description else []

            def probe(name, fn):
                started = time.monotonic()
                result['active_probe'] = name
                fn()
                result['probes'].append(dict(name=name, status='passed', seconds=round(time.monotonic()-started, 4)))
                save(out / 'result.json', result)

            def fact(**updates):
                return dict(operation='add', fact='저장소는 기록을 보존한다.', reason='원문 보존', kind='fact',
                            subject='저장소', subject_type='데이터', subject_description='기록 저장 대상',
                            evidence_source='official_doc', evidence_quote='저장소는 기록을 보존한다.', keywords=['저장소'],
                            evidence_refs=[dict(type='official_doc', locator='synthetic#L1', quote='저장소는 기록을 보존한다.')], **updates)

            def body(facts=None):
                return dict(host_id=host, partition_key='기록', work_unit_id=str(uuid4()),
                            judgement_id=str(uuid4()), version=1, facts=[fact()] if facts is None else facts)

            def state(eid):
                return query('select state::text from knowledge.ledger_entry where entry_id=%s', (eid,))[0][0]

            def events(eid):
                return query('select "to"::text from knowledge.ledger_entry_event where entry_id=%s order by event_id', (eid,))

            def migrate(name):
                path = RUNNER / 'migrations' / (name + '.sql')
                with pg.connect(dsn) as conn, conn.cursor() as cur:
                    cur.execute(path.read_text())
                result.setdefault('migrations', []).append(dict(file=path.name, sha256=sha(path)))

            query('create schema if not exists extensions')
            for name in MIGRATIONS:
                migrate(name)
            query('insert into knowledge.host(host_id,name,repo_locator) values (%s,%s,%s)', (host, host, 'owned-synthetic'))
            bad = body([{**fact(), 'kind': 'invalid-kind'}])
            entry = pg.register(dsn, bad)

            def missing_migration():
                valid_entry = pg.register(dsn, body())
                assert state(valid_entry['entry_id']) == 'proposed'
                assert events(valid_entry['entry_id']) == [('proposed',)]
                result['postgres_version'] = query('show server_version')[0][0]
                assert state(entry['entry_id']) == 'proposed'
                before = events(entry['entry_id'])
                try:
                    pg.batch(dsn, 1, {}, entry_ids=[entry['entry_id']])
                except vr.ValidationReceiptMigrationRequired as exc:
                    assert exc.errors[0]['code'] == 'E_MIGRATION_REQUIRED'
                else:
                    raise AssertionError('missing migration silently accepted')
                assert state(entry['entry_id']) == 'proposed' and events(entry['entry_id']) == before
                assert query("select to_regclass('knowledge.validation_receipt')") == [(None,)]
            probe('baseline_registration_and_missing0023_rollback', missing_migration)
            migrate('0023_validation_receipt')

            def catalog():
                assert query("select relrowsecurity from pg_class where oid='knowledge.validation_receipt'::regclass") == [(True,)]
                assert query("select count(*) from pg_trigger where tgrelid='knowledge.validation_receipt'::regclass and tgname='validation_receipt_append_only' and not tgisinternal")[0][0] == 1
                assert query("select count(*) from pg_constraint where conrelid='knowledge.ledger_entry_event'::regclass and confrelid='knowledge.validation_receipt'::regclass and contype='f'")[0][0] == 1
                assert query("select count(*) from pg_constraint where conrelid='knowledge.validation_receipt'::regclass and confrelid='knowledge.ledger_entry'::regclass and contype='f'")[0][0] == 1
            probe('0023_real_catalog_table_fk_trigger_rls', catalog)
            outcome = {}

            def receipt_persistence():
                outcome.update(pg.batch(dsn, 1, {}, entry_ids=[entry['entry_id']])[0])
                assert outcome['state'] == 'rejected_input'
                saved = vr.read(dsn, entry_id=entry['entry_id'])[0]
                assert str(saved['receipt_id']) == outcome['validation_receipt_id']
                assert saved['payload'] == bad and saved['payload_digest'] == wc.digest(bad)
                assert saved['checked_digest'] == wc.digest(saved['checked_payload'])
                expected_checked = [dict(fact_index=0, fact=bad['facts'][0], fixture=None, target=None)]
                assert saved['checked_payload'] == expected_checked
                assert saved['checked_digest'] == wc.digest(expected_checked)
                assert (saved['judgement_id'], saved['judgement_version'], saved['host_id'], saved['work_unit_id']) == (bad['judgement_id'],1,host,bad['work_unit_id'])
                assert saved['errors'] and all(e['fact_index'] == 0 for e in saved['errors'])
                assert query('select validation_receipt_ref::text,receipt_ref from knowledge.ledger_entry_event where entry_id=%s and "to"=\'rejected_input\'', (entry['entry_id'],)) == [(outcome['validation_receipt_id'], None)]
                assert state(entry['entry_id']) == 'rejected_input'
                save(out / 'synthetic-receipt.json', saved)
            probe('actual_batch_typed_receipt_event_digests_context', receipt_persistence)

            def reconnect():
                # Every pg.connect above closes its connection, including vr.read.
                rows = vr.read(dsn, request_id=outcome['request_id'], host=host)
                assert len(rows) == 1 and str(rows[0]['receipt_id']) == outcome['validation_receipt_id']
            probe('closed_connection_reconnect_read_api', reconnect)

            def rollback():
                attempted = body([{**fact(), 'kind': 'invalid-kind'}])
                ent = pg.register(dsn, attempted)
                before_events = events(ent['entry_id'])
                ids = []
                original_transition = pg._transition
                class InjectedBeforeCommit(Exception):
                    pass
                def fail_after_transition(cur, ent, *args, **kwargs):
                    original_transition(cur, ent, *args, **kwargs)
                    ids.append(kwargs['validation_receipt_ref'])
                    cur.execute('select state::text from knowledge.ledger_entry where entry_id=%s', (ent['entry_id'],))
                    assert cur.fetchone()[0] == 'rejected_input'
                    cur.execute('select count(*) from knowledge.validation_receipt where receipt_id=%s', (ids[0],))
                    assert cur.fetchone()[0] == 1
                    raise InjectedBeforeCommit()
                with patch.object(pg, '_transition', side_effect=fail_after_transition):
                    try:
                        pg.batch(dsn, 1, {}, entry_ids=[ent['entry_id']])
                    except InjectedBeforeCommit:
                        pass
                    else:
                        raise AssertionError('injection did not run')
                assert len(ids) == 1 and state(ent['entry_id']) == 'proposed'
                assert events(ent['entry_id']) == before_events
                assert not vr.read(dsn, entry_id=ent['entry_id'])
                assert query('select count(*) from knowledge.validation_receipt where receipt_id=%s', (ids[0],)) == [(0,)]
            probe('after_insert_transition_before_commit_real_rollback', rollback)

            def blocked_sql(sql, args, code):
                try:
                    query(sql, args)
                except pg.driver.Error as exc:
                    assert exc.pgcode == code, (exc.pgcode, code)
                else:
                    raise AssertionError('database accepted forbidden mutation')
            probe('append_only_update_blocked', lambda: blocked_sql('update knowledge.validation_receipt set stage=stage where receipt_id=%s', (outcome['validation_receipt_id'],), 'P0001'))
            probe('append_only_delete_blocked', lambda: blocked_sql('delete from knowledge.validation_receipt where receipt_id=%s', (outcome['validation_receipt_id'],), 'P0001'))
            probe('event_nonexistent_receipt_fk_blocked', lambda: blocked_sql('insert into knowledge.ledger_entry_event(entry_id,"to",actor,validation_receipt_ref) values (%s,\'rejected_input\',\'runner\',%s)', (entry['entry_id'],str(uuid4())), '23503'))

            def privileges():
                for role in ('anon', 'authenticated'):
                    for privilege in ('SELECT','INSERT','UPDATE','DELETE','TRUNCATE','REFERENCES','TRIGGER'):
                        assert query("select has_table_privilege(%s,'knowledge.validation_receipt',%s)", (role, privilege)) == [(False,)]
                    blocked_sql('set local role ' + role + '; select * from knowledge.validation_receipt', (), '42501')
                assert query("select count(*) from pg_class c, lateral aclexplode(coalesce(c.relacl,acldefault('r',c.relowner))) a where c.oid='knowledge.validation_receipt'::regclass and a.grantee=0") == [(0,)]
            probe('anon_authenticated_public_receipt_privileges_revoked', privileges)

            def malformed_parent():
                # Admission correctly refuses this malformed shape on new writes.
                # Seed a legacy stored body only in our synthetic owned fixture,
                # then exercise the actual worktime pre-warm guard and batch.
                legacy = body([{**fact(), 'parent_subject': ['bad']}])
                valid = {**legacy, 'facts': [fact()]}
                ent = pg.register(dsn, valid)
                query('update knowledge.ledger_entry set judgement_body=%s::jsonb where entry_id=%s',
                      (json.dumps(legacy), ent['entry_id']))
                judge = Mock(side_effect=AssertionError('judge must not run'))
                with patch('embedding_inputs.warm') as warm:
                    outp = wd.run_worktime(dsn, 1, judge, entry_ids=[ent['entry_id']])
                assert outp['results'][0]['state'] == 'rejected_input'
                warm.assert_not_called(); judge.assert_not_called()
                assert any(e['code']=='E_SCHEMA' and e['where']=='parent_subject' for e in vr.read(dsn, entry_id=ent['entry_id'])[0]['errors'])
            probe('malformed_parent_rejected_before_warm_judge', malformed_parent)

            def public_without_entry():
                data = dict(host_id=host, partition_key='기록', facts=[])
                res = cli.record(dsn, data)
                assert not res['ok']
                r = vr.read(dsn, request_id=res['request_id'])[0]
                assert r['entry_id'] is None and r['payload'] == data
            probe('public_rejection_without_entry_persists', public_without_entry)

            def valid_batch():
                f = fact()
                ent = pg.register(dsn, body([f]))
                packet = wd.build_packet(f, '')
                answers = {'is_new': {'type':'noul','noul':.96},
                           'durability': {'type':'choice','choice':'durable_fact','probabilities':{'durable_fact':.96,'none_or_uncertain':.04}},
                           'should_record': {'type':'noul','noul':.95}}
                fixtures = {ent['entry_id']: [dict(packet=packet, answers=answers, subject_generation_seen=0)]}
                r = pg.batch(dsn, 1, fixtures, entry_ids=[ent['entry_id']])[0]
                assert r['state'] == 'provisional', r
                assert not vr.read(dsn, entry_id=ent['entry_id'])
                assert query('select count(*) from knowledge.check_receipt where entry_id=%s', (ent['entry_id'],)) == [(1,)]
            probe('normal_registration_worktime_valid_path', valid_batch)

            def public_partial(fail_save=False):
                data = dict(host_id=host, partition_key='기록', work_unit_id=str(uuid4()),
                            facts=[{**fact(), 'reason':7}, fact(), None])
                before = copy.deepcopy(data)
                # Actual DB registration/subject resolver/snapshot; no fake storage adapter.
                with contextlib.ExitStack() as local:
                    if fail_save:
                        local.enter_context(patch.object(vr, 'save', side_effect=OSError('synthetic diagnostic failure')))
                    try:
                        res = cli.record(dsn, data, isolate_invalid=True, leaf_references=False)
                    except wc.WriteContractError as exc:
                        if not fail_save:
                            raise
                        res = exc.as_result()
                assert data == before
                assert res['recorded_indices'] == [1] and [f['fact_index'] for f in res['held_facts']] == [0,2], res
                assert state(res['entry_id']) == 'proposed'
                row = query('select judgement_body from knowledge.ledger_entry where entry_id=%s', (res['entry_id'],))[0][0]
                assert len(row['facts']) == 1 and row['area_validation']['recorded_indices'] == [1]
                if fail_save:
                    assert res['registration_committed'] and res['resubmit_record'] is False and not res['ok']
                    assert res['work_unit_id'] == data['work_unit_id']
                    assert res['errors'][0]['code'] == 'E_RECEIPT_PERSISTENCE'
                    assert not vr.read(dsn, entry_id=res['entry_id'])
                else:
                    r = vr.read(dsn, request_id=res['request_id'])[0]
                    assert str(r['entry_id']) == res['entry_id']
                    assert {e['fact_index'] for e in r['errors']} == {0,2}
            probe('real_public_partial_isolation_original_indices', public_partial)
            probe('real_committed_registration_diagnostic_failure_flags', lambda: public_partial(True))

            def restart_readback():
                nonlocal dsn
                fx.inspect_owned()
                old_port = fx.port
                fx.docker('restart', '--time', '10', fx.cid, timeout=45)
                # Docker can reassign an ephemeral host port on restart. Accept
                # only the new loopback binding inspected on the SAME ID+label.
                fx.inspect_owned(allow_port_change=True)
                parsed = pg.driver.extensions.parse_dsn(dsn)
                parsed['port'] = str(fx.port)
                dsn = pg.driver.extensions.make_dsn(**parsed)
                fx.dsn = dsn
                fx.allowed_dsns = {dsn}
                fx.manifest.update(port=fx.port, restart_ports=[old_port, fx.port])
                save(out / 'resource-manifest.json', fx.manifest)
                fx.wait_ready(dsn)
                reconnect()
                assert state(entry['entry_id']) == 'rejected_input'
                assert query('select validation_receipt_ref::text from knowledge.ledger_entry_event where entry_id=%s and "to"=\'rejected_input\'', (entry['entry_id'],)) == [(outcome['validation_receipt_id'],)]
            probe('owned_postgres_restart_read_api_event_state_durable', restart_readback)
            denied.assert_not_called()
            result['network_model_guard'] = 'exact owned DSN+immutable ID+label; Python network audit; subprocess allowlist; model callbacks blocked'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-owned-local', action='store_true', required=True)
    parser.parse_args()
    os.umask(0o077)
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    out = ARTIFACTS / ('job-' + uuid4().hex)
    out.mkdir()
    started = time.monotonic()
    result = dict(status='running', probes=[], output=str(out.relative_to(ROOT)),
                  script_sha256=sha(Path(__file__)), python=sys.version.split()[0])
    fx = OwnedFixture(out)
    before = None
    originals = {str(RUNNER / p): sha(RUNNER / p) for p in SOURCE_FILES}
    originals[str(ROOT / RECORD)] = sha(ROOT / RECORD)
    for filename in originals:
        src = Path(filename)
        dest = out / 'before' / src.relative_to(ROOT)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
    save(out / 'source-before.sha256.json', {str(Path(k).relative_to(ROOT)):v for k,v in originals.items()})
    # Whole-program finite deadline, with finally cleanup even on SIGTERM/time budget.
    def timeout(_sig, _frame):
        raise TimeoutError('bounded fixture lifetime exceeded')
    signal.signal(signal.SIGALRM, timeout)
    signal.signal(signal.SIGTERM, timeout)
    signal.alarm(360)
    try:
        before = protected_run5_hashes()
        save(out / 'run5-before.sha256.json', before)
        fx.preflight()
        sys.addaudithook(fx.audit)
        fx.create()
        run_probes(fx, out, result)
        result['status'] = 'passed'
    except BaseException as exc:
        result.update(status='failed', error_type=type(exc).__name__, sqlstate=getattr(exc, 'pgcode', None))
        # Never print driver/process exception text or connection strings.
        result['failure_location'] = [dict(file=Path(f.filename).name, line=f.lineno, function=f.name)
                                      for f in __import__('traceback').extract_tb(exc.__traceback__)]
        if isinstance(exc, AssertionError) and exc.args and isinstance(exc.args[0], str):
            result['assertion'] = exc.args[0][:200]
    finally:
        signal.alarm(45)
        try:
            fx.cleanup()
        except BaseException as exc:
            result.update(status='failed', cleanup_error_type=type(exc).__name__)
        after = protected_run5_hashes()
        save(out / 'run5-after.sha256.json', after)
        result['run5_hashes_unchanged'] = before == after
        result['source_bytes_unchanged'] = all(sha(Path(k)) == v for k,v in originals.items())
        if not result['run5_hashes_unchanged'] or not result['source_bytes_unchanged']:
            result['status'] = 'failed'
        result.update(seconds=round(time.monotonic()-started,4), probe_count=len(result['probes']),
                      cleanup=fx.manifest['cleanup'])
        save(out / 'result.json', result)
        signal.alarm(0)
    print(json.dumps({k:result[k] for k in ('status','probe_count','seconds','output','cleanup')}, ensure_ascii=False))
    return 0 if result['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
