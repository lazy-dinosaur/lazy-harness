"""Only Task314 independent-review R1/R2 changes; no actual grant or paid egress."""
import copy
from contextlib import contextmanager
from pathlib import Path
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
E=ROOT/'.local/g16-p6-minlive/unit1-local-operator-01/task306-actual-coverage-01'
sys.path.insert(0,str(E))
import task314_host as h
from task314_pg_guard import guarded_connect, guarded_driver_connect, GuardedConnection


class RawCursor:
    def __init__(self,conn):self.connection=conn;self.rows=iter([(1,)])
    def execute(self,query,params=None,**kw):self.connection.events.append(('sql',query,params));return self
    def executemany(self,query,params,**kw):return self.execute(query,params,**kw)
    def __enter__(self):return self
    def __exit__(self,*args):pass
    def __iter__(self):return self
    def __next__(self):return next(self.rows)
    def fetchone(self):return (1,)


class RawTransaction:
    def __init__(self,conn,force_rollback=False):self.connection=conn;self.force_rollback=force_rollback
    def __enter__(self):self.connection.events.append('tx-enter');return self
    def __exit__(self,kind,*args):self.connection.events.append('tx-rollback' if kind or self.force_rollback else 'tx-commit')


class RawConnection:
    def __init__(self):self.events=[];self.autocommit=False
    def cursor(self,*args,**kw):return RawCursor(self)
    def execute(self,*args,**kw):return self.cursor().execute(*args,**kw)
    def commit(self):self.events.append('commit')
    def rollback(self):self.events.append('rollback')
    def close(self):self.events.append('close')
    def __enter__(self):return self
    def __exit__(self,kind,*args):self.events.append('context-rollback' if kind else 'context-commit')
    def transaction(self,*args,**kw):return RawTransaction(self,**kw)


def fixture():
    raw=RawConnection();checks=[]
    a=SimpleNamespace(active='namespace',before={'actual':0},write_end=time.time()+900,
        check=lambda:True,_dependencies=lambda:checks.append('dependencies'),
        validate_delta=lambda phase,before,after:checks.append(('delta',after)))
    return raw,a,checks


class GuardRoutes(unittest.TestCase):
    def test_foreign_DSN_both_routes_before_raw_connect(self):
        raw,a,_=fixture();calls=[]
        def connect(dsn):calls.append(dsn);return raw
        for route in ('normal','direct'):
            with self.assertRaisesRegex(ValueError,'foreign DSN'):
                if route=='direct':guarded_driver_connect(connect,'foreign',a,lambda c:{},owned_dsn='owned')
                else:
                    with guarded_connect(connect,'foreign',a,lambda c:{},owned_dsn='owned'):pass
        self.assertEqual(calls,[])

    def test_positive_exact_current_resource_and_cursor_semantics(self):
        raw,a,checks=fixture()
        with guarded_connect(lambda d:raw,'fresh-ephemeral',a,lambda c:{'actual':1},owned_dsn='fresh-ephemeral') as conn:
            with conn.cursor() as cur:
                self.assertIs(cur.connection,conn)
                self.assertIs(cur.execute('select %s',(1,)),cur)
                self.assertEqual(list(cur),[(1,)])
                self.assertIs(cur.executemany('select %s',[(1,)]),cur)
            self.assertIs(conn.execute('select 1').connection,conn)
            conn.cursor().connection.commit()
        self.assertEqual(raw.events.count('commit'),1)
        self.assertEqual(raw.events[-1],'context-commit')
        self.assertEqual(sum(isinstance(v,tuple) for v in checks),2)

    def test_deadline_all_normal_commit_routes_no_early_commit(self):
        for route in ('cursor','execute','context','transaction','outer'):
            with self.subTest(route=route):
                raw,a,_=fixture()
                with self.assertRaisesRegex(ValueError,'expired BEFORE PG commit'):
                    with guarded_connect(lambda d:raw,'owned',a,lambda c:{},owned_dsn='owned') as conn:
                        cursor=conn.execute('select 1');a.write_end=0
                        if route=='cursor':conn.cursor().connection.commit()
                        elif route=='execute':cursor.connection.commit()
                        elif route=='context':
                            with conn as entered:self.assertIs(entered,conn)
                        elif route=='transaction':
                            with conn.transaction() as tx:self.assertIs(tx.connection,conn)
                self.assertFalse(any(v in raw.events for v in ('commit','context-commit','tx-commit')))
                self.assertIn('context-rollback',raw.events)

    def test_unplanned_partial_write_set_prevents_all_commit_routes(self):
        for route in ('cursor','execute','transaction','outer'):
            raw,a,_=fixture()
            def reject(*args):raise ValueError('protected21/unplanned partial write')
            a.validate_delta=reject
            with self.assertRaisesRegex(ValueError,'protected21'):
                with guarded_connect(lambda d:raw,'owned',a,lambda c:{'bad':1},owned_dsn='owned') as conn:
                    if route=='cursor':conn.cursor().connection.commit()
                    elif route=='execute':conn.execute('select 1').connection.commit()
                    elif route=='transaction':
                        with conn.transaction():pass
            self.assertNotIn('commit',raw.events);self.assertNotIn('tx-commit',raw.events)

    def test_transaction_force_rollback_and_success_use_native_semantics(self):
        raw,a,checks=fixture()
        with guarded_connect(lambda d:raw,'owned',a,lambda c:{'actual':1},owned_dsn='owned') as conn:
            with conn.transaction():pass
            with conn.transaction(force_rollback=True):pass
            conn.rollback()
        self.assertIn('tx-commit',raw.events);self.assertIn('tx-rollback',raw.events);self.assertIn('rollback',raw.events)
        self.assertEqual(sum(isinstance(v,tuple) for v in checks),2)

    def test_autocommit_and_SQL_control_routes_fail_closed(self):
        raw,a,_=fixture();conn=GuardedConnection(raw,a,lambda c:{})
        for query in ('COMMIT','-- comment\n END','select 1; COMMIT','/* c */ COMMIT PREPARED \'x\'',
                      'SET SESSION CHARACTERISTICS AS TRANSACTION READ WRITE','RESET ALL; BEGIN','/* outer /* inner */ tail */ COMMIT',
                      'DO $$BEGIN COMMIT; END$$','EXECUTE prepared_commit','CALL procedure_commit()'):
            with self.subTest(query=query),self.assertRaises(ValueError):conn.execute(query)
        with self.assertRaises(ValueError):conn.autocommit=True
        with self.assertRaises(ValueError):conn.set_autocommit(True)
        with self.assertRaises(ValueError):_ = conn.pgconn
        self.assertEqual(raw.events,[])
        conn.execute("select 'COMMIT' -- quoted data is not control")

    def test_direct_driver_ordinary_advisory_route_is_bound_and_restricted(self):
        raw,a,_=fixture();conn=guarded_driver_connect(lambda d:raw,'owned',a,lambda c:{},owned_dsn='owned',lock_only=True)
        conn.autocommit=True
        for query in ('select host_id from knowledge.work_unit where work_unit_id=%s',
                      'select pg_advisory_lock(hashtextextended(%s,0))','select pg_advisory_unlock(hashtextextended(%s,0))'):
            conn.execute(query,('unit',))
        with self.assertRaises(ValueError):conn.execute('insert into knowledge.fragment values(1)')
        with self.assertRaises(ValueError):conn.execute('COMMIT')
        conn.close();self.assertEqual(raw.events[-1],'close')

    def test_handle_outside_active_phase_cannot_commit_pending_writes(self):
        raw,a,_=fixture();conn=GuardedConnection(raw,a,lambda c:{'uncommitted':1});a.active=None
        with self.assertRaisesRegex(ValueError,'no active effect'):conn.commit()
        self.assertNotIn('commit',raw.events)


class CatalogPrerequisites(unittest.TestCase):
    def setUp(self):
        self.catalog=h.load(h.R/'catalog-before.json');self.namespace=h.load(h.PRIOR/'namespace-plan.json')
    def test_approved_carrier_and_current_plan_new_business_not_exclusive(self):
        with tempfile.TemporaryDirectory() as tmp:
            value=h.install_prerequisites(Path(tmp),self.catalog,self.namespace)
            self.assertEqual((value['approved_seed_count'],len(value['current_catalog'])),(10,13))
            self.assertFalse(value['exclusive_area_allowlist'])
            self.assertEqual(value['plan_binding'],'be576aee1d8878c3be0edd8a6fe5f61c7610eb213164e67073e31c11024d5866')
            self.assertEqual(h.ev.file_sha(Path(tmp)/'install-home/state/area-catalog.json'),h.ev.file_sha(h.CATALOG_CARRIER))
            self.assertEqual(self.namespace['domain']['name'],'검색초기화')
    def test_missing_catalog_and_wrong_plan_fail_before_install_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing=Path(tmp)/'absent';out=Path(tmp)/'out';out.mkdir()
            with patch.object(h,'CATALOG_CARRIER',missing),self.assertRaises(BaseException):h.install_prerequisites(out,self.catalog,self.namespace)
            wrong=Path(tmp)/'wrong-plan.json';wrong.write_text('{}')
            with patch.object(h,'INSTALL_PLAN',wrong),self.assertRaisesRegex(ValueError,'installer plan'):h.install_prerequisites(out,self.catalog,self.namespace)
            self.assertFalse((out/'install-home').exists())
    def test_wrong_hash_or_current13_identity_fail_before_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);first=root/'first';first.mkdir();expected=h.install_prerequisites(first,self.catalog,self.namespace)
            for change in ('hash','catalog'):
                out=root/change;out.mkdir();bad=copy.deepcopy(expected);catalog=copy.deepcopy(self.catalog)
                if change=='hash':bad['carrier_sha']='0'*64
                else:catalog[0]['description']='wrong current13'
                with self.assertRaises(ValueError):h.install_prerequisites(out,catalog,self.namespace,bad)
                self.assertFalse((out/'install-home').exists())


def actual_rollback_probe(dsn,raw_connect):
    """Actual installed driver API, TEMP only, explicit rollback; never a grant."""
    results={};driver=None
    for route in ('cursor','execute','context','transaction','positive-rollback','SQL-autocommit'):
        raw=raw_connect(dsn);driver=type(raw).__module__
        # Diagnostic setup only: PG forbids CREATE even TEMP under default RO.
        # This isolated native connection performs only these literal TEMP writes;
        # callbacks still receive guarded handles, and finally explicitly rolls back.
        if hasattr(raw,'set_session'):raw.set_session(readonly=False)
        else:raw.read_only=False
        try:
            if route in ('execute','transaction') and not hasattr(raw,route):
                results[route]='not provided by actual driver; mediated psycopg3-style fixture covered separately'
                continue
            with raw.cursor() as cur:
                cur.execute('create temp table task314_guard_probe(n integer)')
                cur.execute('insert into task314_guard_probe values(1)')
            a=SimpleNamespace(active='namespace',before={},write_end=time.time()+60,check=lambda:True,
                              _dependencies=lambda:None,validate_delta=lambda *args:None)
            conn=GuardedConnection(raw,a,lambda c:{})
            try:
                if route=='positive-rollback':
                    conn._before_commit();conn.rollback()
                    results[route]='guard passed; explicit rollback, no commit'
                elif route=='SQL-autocommit':
                    for query in ('COMMIT','select 1; END','SET SESSION CHARACTERISTICS AS TRANSACTION READ WRITE'):
                        try:conn.cursor().execute(query)
                        except ValueError:pass
                        else:raise AssertionError('SQL commit bypass')
                    try:conn.autocommit=True
                    except ValueError:pass
                    else:raise AssertionError('autocommit bypass')
                    conn.rollback();results[route]='all rejected before driver; explicit rollback'
                else:
                    a.write_end=0
                    if route=='cursor':conn.cursor().connection.commit()
                    elif route=='execute':conn.execute('select 1').connection.commit()
                    elif route=='context':
                        with conn:pass
                    else:
                        with conn.transaction():pass
                    raise AssertionError('unguarded commit route '+route)
            except ValueError as exc:
                assert route not in ('positive-rollback','SQL-autocommit') and 'expired BEFORE PG commit' in str(exc)
                results[route]='rejected before actual commit; rolled back'
        finally:
            if not raw.closed:raw.rollback()
            raw.close()
    return {'status':'PASS','driver':driver,'routes':results,'canonical_writes':0,'diagnostic':'TEMP table only; explicit rollback; no committed fixture','new_authority':False}


def actual_binding_probe(g,dsn,case,broker,policies,checks,out):
    """Exercise actual bind_pipeline connectors without calling run/effect/reserve."""
    checks.transaction_snapshot=lambda conn:h.snapshot(dsn,conn)
    with h.bound.bind_pipeline(g,dsn,case,broker,policies,checks,out,expected_placements=h.load(h.PRIOR/'namespace-plan.json')):
        for kind in ('normal','driver'):
            try:
                if kind=='driver':g.x.pg.driver.connect('foreign-review-DSN')
                else:
                    with g.x.pg.connect('foreign-review-DSN'):pass
            except ValueError as exc:assert 'foreign DSN' in str(exc)
            else:raise AssertionError('actual pipeline accepted foreign DSN')
        with g.x.pg.connect(dsn) as conn,conn.cursor() as cur:
            assert cur.connection is conn
            cur.execute('select 1');assert cur.fetchone()==(1,)
            cur.connection.commit()
        lock=g.x.pg.driver.connect(dsn)
        try:
            lock.autocommit=True
            with lock.cursor() as cur:
                cur.execute('select host_id from knowledge.work_unit where work_unit_id=%s',(case['unit']['unit_id'],))
        finally:lock.close()
    return {'status':'PASS','actual_bind_pipeline_connectors':True,'foreign_DSN_rejected_before_connect':True,
            'normal_cursor_connection_guarded':True,'direct_driver_ordinary_lock_read':True,
            'authority_issued':False,'business_effects':0}


def packet_receipt():
    """Deterministic current frozen-pin recheck; no DB, grant, MODEL or egress."""
    packet=h.load(h.F/'packet.json');manifest=h.load(h.F/'source-manifest.json')
    drift=[p for p,sha in manifest['pins'].items() if h.ev.file_sha(ROOT/p)!=sha]
    assert not drift,drift
    for name,sha in packet['manifests'].items():assert h.ev.file_sha(h.F/name)==sha,name
    for name,sha in h.load(h.F/'semantic-manifest.json')['files'].items():assert h.ev.file_sha(h.F/name)==sha,name
    assert h.ev.file_sha(h.F/'preflight-result.json')==packet['preflight_sha']
    for name in ('request-byte-comparison.json','actual-sdk-wire-comparison.json','pg-before.json','namespace-plan.json'):
        assert h.load(h.F/name)==h.load(h.PRIOR/name),name
    assert h.ev.file_sha(h.PRIOR/'packet.json')=='eb00442b34237eaf3dbc3f1a14b704f321c5d9c50428fa2d3b8dcc403a5af572'
    assert not h.LIVE.exists() and not (ROOT/h.ex.EXECUTION_DIRECTORY).exists()
    assert not h.command('docker','ps','-aq','--filter','name=^/lh-g16-task314-').strip()
    ready=h.load(h.F/'ready.json');proofs=h.load(h.F/'static-evidence-proofs.json')
    value={'status':'PASS_CURRENT_FROZEN_PINS','packet_sha':h.ev.file_sha(h.F/'packet.json'),
           'pin_count':len(manifest['pins']),'drift':drift,'manifest_and_semantic_hashes_exact':True,
           'requests_actual_SDK_wire_prestate_namespace_equal_bound05':True,
           'old_bound05_packet_unchanged':True,'old_review_sha':h.ev.file_sha(E/'task314-parent-review-01/report.json'),
           'source_hashes':{p:sha for p,sha in manifest['pins'].items() if p.endswith(('task314_host.py','task314_pg_guard.py','task314_pipeline.py','test_task314_repair_offline.py'))},
           'catalog_binding':h.load(h.F/'install-prerequisites.json'),
           'owned_PGs':0,'live_output_absent':True,'execution_store_absent':True,'new_grants_paid_business_calls':0}
    # Unsigned schema/data interface ONLY. External Parent chooses actual reviewer,
    # current expiry and explicit liability ceiling AFTER independent successor PASS.
    body={'operation':h.ev.OPERATION,'root':str(ROOT),'packet_sha':value['packet_sha'],
          'reviewer':'<independent Parent identity>','evidence_hashes':{r:v['evidence_hash'] for r,v in proofs.items()},
          'prestate':ready['prestate'],'expires':'<Parent integer epoch: now < expires <= now+900>',
          'cash_limit':'<Parent explicit finite nonnegative absolute cumulative liability ceiling>',
          'write_seconds':900,'physical_seconds':3600,'caps':h.bound.CAPS,'read_http_reserve':130}
    handoff={'status':'FAILED_ITEMS_INDEPENDENT_RECHECK_REQUIRED','grant':'NOT_ISSUED','live':'NOT_RUN',
             'packet':str((h.F/'packet.json').relative_to(ROOT)),'packet_sha':value['packet_sha'],
             'external_grant_envelope':{'body':body,'mac':'<external HMAC-SHA256; this interface is NOT a signed grant>'},
             'signing':'HMAC-SHA256(trusted Parent HOST key, durable_role_review.canonical(body).encode()).hexdigest(); controller has no signer',
             'verify_command':'cd experiments/v2-knowledge-module-runner-01 && python3 -c "from test_task314_repair_offline import packet_receipt; packet_receipt()"',
             'execute_after_successor_PASS_and_external_grant_only':'python3 '+str(Path(h.__file__).relative_to(ROOT))+' execute --grant /absolute/Parent-owned-grant.json --trusted-grant-key-file /absolute/Parent-owned-host-key',
             'future_live_ready':str((h.LIVE/'ready.json').relative_to(ROOT)),
             'connection_plan':'fresh owned_pg inspected container/image/no mounts/local ephemeral port; exact current DSN admission before rawconnect, never old fixed port'}
    for name,data in (('pin-verification.json',value),('review-handoff.json',handoff)):
        if (h.F/name).exists():assert h.load(h.F/name)==data,name
        else:h.put(h.F,name,data)
    print(__import__('json').dumps({k:v for k,v in value.items() if k not in ('catalog_binding','source_hashes')},sort_keys=True))


if __name__=='__main__':unittest.main()
