"""Standalone offline contract/receipt probes. No pytest collection or real DB."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / 'scale-04'))
import test_offline  # mandatory network/process guard BEFORE application imports
import copy
import importlib
import json
import tempfile
import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

import write_contract as wc
import validation_receipts as vr
import knowledge_cli as cli
import store
import store_pg as pg
import subject_dict as sd
import worktime_driver as wd
from test_store_pg import fixture

HOST, UNIT, SID = 'offline-host', str(uuid4()), str(uuid4())


def fact(**changes):
    return dict(operation='add', fact='저장소는 기록을 보존한다.', reason='원문 보존', kind='fact',
                subject='저장소', subject_type='데이터', subject_description='기록 저장 대상',
                evidence_source='official_doc', evidence_quote='저장소는 기록을 보존한다.', keywords=['저장소'],
                evidence_refs=[dict(type='official_doc', locator='spec#L1', quote='저장소는 기록을 보존한다.')], **changes)


DEFAULT_FACTS = object()


def body(facts=DEFAULT_FACTS):
    return dict(host_id=HOST, partition_key='기록', work_unit_id=UNIT, judgement_id=str(uuid4()),
                version=1, facts=[fact()] if facts is DEFAULT_FACTS else facts)


def entry(value=None):
    value = body() if value is None else value
    return dict(entry_id=str(uuid4()), host_id=HOST, partition_key='기록', work_unit_id=UNIT,
                judgement_id=value['judgement_id'], judgement_version=value['version'],
                judgement_body=value, state='proposed')


class FakeDB:
    """Disk-backed fake transaction adapter; SQL is explicit, unknown statements fail.

    This tests application SQL arguments, ordering, readback and rollback, NOT PG DDL,
    RLS, trigger behavior or actual database durability.
    """
    def __init__(self, path):
        self.path = path
        self.calls = []
        if not path.exists():
            path.write_text(json.dumps(dict(entries=[], receipts=[], events=[], units={}, migrated=True, fragments=[])))
    def connect(self, _dsn):
        return Tx(self)
    def state(self):
        return json.loads(self.path.read_text())
    def seed(self, **values):
        state = self.state(); state.update(values); self.path.write_text(json.dumps(state))


class Tx:
    def __init__(self, db):
        self.db, self.state = db, db.state()
    def __enter__(self): return self
    def __exit__(self, kind, *_):
        if kind is None: self.db.path.write_text(json.dumps(self.state))
        return False
    def cursor(self): return Cursor(self)


class Cursor:
    def __init__(self, tx):
        self.tx, self.result, self.description = tx, [], []
    def __enter__(self): return self
    def __exit__(self, *_): return False
    def fetchone(self): return self.result.pop(0) if self.result else None
    def fetchall(self): result, self.result = self.result, []; return result
    def table(self, rows):
        keys = list(rows[0]) if rows else []
        self.description = [(k,) for k in keys]
        self.result = [tuple(r[k] for k in keys) for r in rows]
    def execute(self, sql, args=()):
        q = ' '.join(sql.split()); state = self.tx.state
        self.tx.db.calls.append((q, copy.deepcopy(args))); self.result = []
        if q.startswith("select to_regclass("):
            self.result = [('knowledge.validation_receipt' if state['migrated'] else None,)]; return
        if q.startswith('insert into knowledge.validation_receipt'):
            columns = q.split('(', 1)[1].split(')', 1)[0].split(',')
            r = dict(zip(columns, args))
            for k in ('payload', 'checked_payload', 'errors'): r[k] = json.loads(r[k])
            state['receipts'].append(r); return
        if q.startswith('select * from knowledge.validation_receipt'):
            request, _, eid, _, host, _ = args
            self.table([r for r in state['receipts'] if (not request or r['request_id'] == request)
                        and (not eid or r['entry_id'] == eid) and (not host or r['host_id'] == host)]); return
        if q.startswith('select work_unit_id from knowledge.work_unit'): return
        if q.startswith('select entry_id::text,host_id,partition_key,work_unit_id::text,judgement_id, judgement_version,judgement_body,state::text'):
            self.table([r for r in state['entries'] if r['state'] == 'proposed']); return
        if q.startswith('select state::text from knowledge.ledger_entry'):
            self.result = [(next(e for e in state['entries'] if e['entry_id'] == args[0])['state'],)]; return
        if q.startswith('update knowledge.ledger_entry set state='):
            next(e for e in state['entries'] if e['entry_id'] == args[1])['state'] = args[0]; return
        if q.startswith('insert into knowledge.ledger_entry_event'):
            state['events'].append(list(args)); return
        if q.startswith('select status::text from knowledge.work_unit'):
            self.result = [('active',)]; return
        if q.startswith('select host_id,partition_key from knowledge.work_unit'):
            unit = state['units'].get(args[0]); self.table([unit] if unit else []); return
        if q.startswith('select id::text,revision,text,active from knowledge.fragment'):
            self.table([r for r in state['fragments'] if r['id'] == args[0] and r['host_id'] == args[1] and r['active']]); return
        raise AssertionError('unexpected fake SQL: ' + q)


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name); self.db = FakeDB(self.root / 'fake-db.json')
        self.guard = patch.object(pg, 'connect', side_effect=self.db.connect)
        self.guard.start(); self.addCleanup(self.guard.stop)
    def batch(self, ent, fixtures=None):
        self.db.seed(entries=[copy.deepcopy(ent)])
        with patch.object(sd, 'with_known_aliases', side_effect=lambda cur,host,f,domain:f):
            return pg.batch('fake', 1, fixtures or {})
    def test_public_empty_and_malformed_attempts_are_restart_readable(self):
        for facts in ([], None, 'oops', [None], [{'fact': 3}], [{'keywords': None}]):
            with self.subTest(facts=facts):
                data = dict(host_id=HOST, partition_key='기록', facts=facts)
                before = copy.deepcopy(data)
                result = cli.record('fake', data)
                self.assertFalse(result['ok']); self.assertEqual(data, before)
                restarted = FakeDB(self.db.path)
                with patch.object(pg, 'connect', side_effect=restarted.connect):
                    saved = vr.read('fake', request_id=result['request_id'])[0]
                self.assertEqual(saved['payload'], before)
                self.assertEqual(saved['payload_digest'], wc.digest(before))
                self.assertTrue(all(set(('code','where','detail')) <= e.keys() for e in saved['errors']))
    def test_public_authority_fields_fail_closed(self):
        for key in ('actor', 'state', 'contract', 'receipt_ref', 'validation_receipt_ref', 'acceptance'):
            result = cli.record('fake', dict(host_id=HOST, partition_key='기록', facts=[fact()], **{key:'forged'}))
            self.assertEqual(result['errors'][0]['code'], 'E_AUTHORITY')
    def test_public_ids_and_json_trusted_refs_never_grant_authority(self):
        data = dict(host_id=HOST, partition_key='기록', trusted_identity_refs=[{'bad':1}], facts=[{**fact(), 'subject_id':SID, 'identity_ref':{'bad':1}, 'subject_provisional':{'status':'FINAL'}}])
        clean, errors = wc.public_input(data, HOST)
        self.assertFalse(errors)
        self.assertFalse(wc.FACT_AUTHORITY & clean['facts'][0].keys())
        self.assertIn('identity_ref', data['facts'][0])
    def test_malformed_context_is_preserved_without_ledger(self):
        data = dict(host_id=HOST, partition_key='기록', work_unit_id='../bad', facts=[fact()])
        out = cli.record('fake', data)
        self.assertEqual(out['errors'][0]['code'], 'E_CONTEXT')
        self.assertEqual(self.db.state()['receipts'][0]['work_unit_id'], '../bad')
        self.assertFalse(self.db.state()['entries'])
    def test_core_direct_bad_envelope_has_receipt(self):
        data = body(); data['version'] = True
        with self.assertRaises(wc.WriteContractError) as caught: pg.register('fake', data)
        saved = vr.read('fake', request_id=caught.exception.request_id)[0]
        self.assertIs(saved['payload']['version'], True)
        self.assertIsNone(saved['judgement_version'])
    def test_core_plain_dict_cannot_forge_identity(self):
        data = body([{**fact(), 'identity_ref':dict(host_id=HOST,domain='기록',subject_id=SID), 'subject_id':SID}])
        with patch.object(pg, '_register', side_effect=AssertionError('no insert')):
            with self.assertRaises(wc.WriteContractError): pg.register('fake', data)
        self.assertEqual(self.db.state()['receipts'][0]['errors'][0]['code'], 'E_AUTHORITY')
    def test_core_cross_host_context_rolls_back_then_saves_failure(self):
        self.db.seed(units={UNIT:dict(host_id='other-host', partition_key='기록')})
        with self.assertRaises(wc.WriteContractError): pg.register('fake', body())
        self.assertFalse(self.db.state()['entries'])
        self.assertEqual(self.db.state()['receipts'][0]['errors'][0]['code'], 'E_CONTEXT')
    def test_selected_ref_context_checked_at_low_level(self):
        data = body([{**fact(), 'identity_ref':dict(host_id='other',domain='기록',subject_id=SID)}])
        command = wc.RecordCommand(data, trusted_identity_refs=[data['facts'][0]['identity_ref']])
        with self.assertRaises(wc.WriteContractError): pg.register('fake', command)
        self.assertIn('E_IDENTITY', [e['code'] for e in self.db.state()['receipts'][0]['errors']])
    def test_direct_legacy_admission_defers_fact_lint(self):
        data = body([{**fact(), 'subject':''}]); before = copy.deepcopy(data)
        with patch.object(pg, '_register', return_value={'state':'proposed'}) as insert:
            self.assertEqual(pg.register('fake', data)['state'], 'proposed')
        insert.assert_called_once(); self.assertEqual(data, before)
        self.assertFalse(self.db.state()['receipts'])
    def test_batch_failure_reasons_and_event_survive_fake_restart(self):
        ent = entry(body([{**fact(), 'kind':'unknown'}])); original = copy.deepcopy(ent)
        result = self.batch(ent)[0]
        self.assertEqual(result['state'], 'rejected_input'); self.assertEqual(ent, original)
        saved = vr.read('fake', entry_id=ent['entry_id'], host=HOST)[0]
        self.assertEqual(saved['judgement_version'], 1); self.assertEqual(saved['entry_id'], ent['entry_id'])
        self.assertEqual(saved['errors'][0]['code'], 'E_KIND'); self.assertEqual(saved['errors'][0]['fact_index'], 0)
        self.assertEqual(saved['checked_digest'], wc.digest(saved['checked_payload']))
        self.assertEqual(self.db.state()['events'][0][-1], saved['receipt_id'])
        self.assertIsNone(self.db.state()['events'][0][-2])  # not a fake model receipt
    def test_batch_empty_and_malformed_legacy_bodies_have_terminal_reasons(self):
        for facts in ([], None, [None], 'not-an-array'):
            result = self.batch(entry(body(facts)))[0]
            self.assertEqual(result['state'], 'rejected_input')
            self.assertTrue(vr.read('fake', request_id=result['request_id'])[0]['errors'])
    def test_batch_malformed_fact_containers_do_not_crash(self):
        for changes in ({'keywords':None}, {'evidence_refs':None}, {'operation':[]}, {'domain':[]}, {'aliases':[{}]}):
            result = self.batch(entry(body([{**fact(), **changes}])))[0]
            self.assertEqual(result['state'], 'rejected_input')
    def test_packet_claim_drift_and_malformed_fixture_are_durable(self):
        for fx in (fixture(text='다른 문장'), {'packet':None,'answers':{}}, {'packet':{},'answers':{}}):
            ent = entry(); result = self.batch(ent, {ent['entry_id']:[fx]})[0]
            self.assertEqual(result['state'], 'rejected_input')
            self.assertTrue(vr.read('fake', request_id=result['request_id'])[0]['checked_payload'][0]['fixture'])
    def test_cross_host_target_lookup_is_closed(self):
        fid = str(uuid4())
        self.db.seed(fragments=[dict(id=fid,host_id='other',revision=1,text='다른 기록',active=True)])
        with pg.connect('fake') as conn, conn.cursor() as cur:
            self.assertIsNone(pg._target(cur, dict(target_ref=fid), HOST))
        self.assertIn('host_id=%s and active', self.db.calls[-1][0])
    def test_successful_batch_and_missing_fixture_keep_existing_states(self):
        ent = entry()
        self.assertEqual(self.batch(ent)[0]['state'], 'proposed')
        with patch.object(pg, '_receipt', return_value='model-receipt'):
            result = self.batch(ent, {ent['entry_id']:[fixture(text=ent['judgement_body']['facts'][0]['fact'])]})[0]
        self.assertEqual(result['state'], 'provisional')
        self.assertFalse(self.db.state()['receipts'])
    def test_old_schema_failure_requires_migration_and_rolls_back_terminal_state(self):
        self.db.seed(migrated=False)
        ent = entry(body([{**fact(), 'kind':'unknown'}]))
        with self.assertRaises(vr.ValidationReceiptMigrationRequired): self.batch(ent)
        self.assertEqual(self.db.state()['entries'][0]['state'], 'proposed')
        self.assertFalse(self.db.state()['events']); self.assertFalse(self.db.state()['receipts'])
    def test_persistence_error_not_swallowed(self):
        with patch.object(vr, 'save', side_effect=OSError('owned fake disk failure')):
            with self.assertRaises(OSError): cli.record('fake', {'facts':[]})
    def test_normal_record_is_readonly_and_input_not_mutated(self):
        ledger = []
        def resolve(name, sentence):
            resolve.provisional = dict(status='PROVISIONAL',as_written=name)
            return name, 'new_unchecked'
        data = dict(host_id=HOST,partition_key='기록',facts=[fact()]); before = copy.deepcopy(data)
        with patch.object(sd,'resolver',return_value=resolve), patch.object(pg,'register',side_effect=lambda d,b:ledger.append(b) or {'entry_id':'e'}), patch.object(cli,'snapshot',return_value={'baseline':{}}), patch.object(cli,'baseline_ref',return_value=None):
            out = cli.record('fake',data)
        self.assertEqual(out['state'],'proposed'); self.assertEqual(data,before)
        self.assertIsInstance(ledger[0],wc.RecordCommand)
        self.assertTrue(ledger[0]['facts'][0]['domain_is_hint'])
        self.assertNotIn('identity_ref',ledger[0]['facts'][0])
        self.assertFalse(self.db.calls)  # no dictionary or other SQL writes
    def test_normalized_reject_saves_checked_payload(self):
        def resolve(name, sentence):
            resolve.provisional = dict(status='PROVISIONAL'); return name,'new_unchecked'
        data = dict(host_id=HOST,partition_key='기록',facts=[{**fact(),'kind':'bad'}])
        with patch.object(sd,'resolver',return_value=resolve): out = cli.record('fake',data)
        saved = vr.read('fake',request_id=out['request_id'])[0]
        self.assertEqual(saved['checked_payload'][0]['fact']['kind'],'bad')
    def test_failed_judge_is_durable_and_remains_proposed(self):
        ent = entry(); self.db.seed(entries=[ent])
        with patch.object(wd,'_proposed',return_value=[ent]), patch('embedding_inputs.warm'), patch.object(wd,'existing_excerpt',return_value=''), patch.object(sd,'with_known_aliases',side_effect=lambda cur,host,f,domain:f):
            out = wd.run_worktime('fake',1,Mock(side_effect=RuntimeError('fake API secret not stored')))
        saved = vr.read('fake',request_id=out['failures'][0]['request_id'])[0]
        self.assertEqual(saved['errors'][0]['code'],'E_REVIEW_PREPARE')
        self.assertEqual(saved['errors'][0]['detail'],'RuntimeError')
        self.assertEqual(out['results'][0]['state'],'proposed')
        self.assertNotIn('no_record',json.dumps(saved))
    def test_worktime_lint_exact_reason_not_collapsed(self):
        ent = entry(body([{**fact(),'fact':'`UnquotedToken` 기록','subject':'기록'}])); self.db.seed(entries=[ent])
        with patch.object(wd,'_proposed',return_value=[ent]), patch('embedding_inputs.warm'), patch.object(wd,'existing_excerpt',return_value=''), patch.object(sd,'with_known_aliases',side_effect=lambda cur,host,f,domain:f):
            out = wd.run_worktime('fake',1,Mock(side_effect=AssertionError('must not judge')))
        saved = vr.read('fake',request_id=out['failures'][0]['request_id'])[0]
        self.assertEqual(saved['errors'][0]['code'],'E_CLAIM_QUOTE')
        self.assertIn('UnquotedToken',saved['errors'][0]['detail'])
    def test_file_backend_restart_reasons_and_legacy_reference_profile(self):
        value = body([{**fact(),'evidence_refs':['old fixture reference'],'kind':'bad'}])
        value['work_unit_id'] = 'legacy-unit'
        before = copy.deepcopy(value)
        ent = store.register(self.root/'files',value)
        self.assertEqual(ent['state'],'proposed'); self.assertEqual(value,before)
        out = store.batch(self.root/'files',1,{})[0]
        resumed = importlib.reload(store)
        saved = resumed.rows(self.root/'files','validation_receipt')[0]
        self.assertEqual(saved['receipt_id'],out['validation_receipt_id'])
        self.assertEqual(saved['errors'][0]['code'],'E_KIND')
        events = (self.root/'files/ledger_entry/events.jsonl').read_text().splitlines()
        self.assertEqual(json.loads(events[-1])['validation_receipt_ref'],saved['receipt_id'])
    def test_file_registration_empty_attempt_and_path_traversal_are_saved(self):
        for value in (body([]),{**body(),'work_unit_id':'../escape'}):
            with self.assertRaises(wc.WriteContractError): store.register(self.root/'files',value)
        self.assertEqual(len(store.rows(self.root/'files','validation_receipt')),2)
        self.assertFalse((self.root/'escape.json').exists())
    def test_file_receipt_write_failure_prevents_terminal_transition(self):
        ent = store.register(self.root/'files',body([{**fact(),'kind':'bad'}]))
        with patch.object(store,'save_validation_receipt',side_effect=OSError('fake')):
            with self.assertRaises(OSError): store.batch(self.root/'files',1,{})
        self.assertEqual(store.rows(self.root/'files','ledger_entry')[0]['state'],'proposed')
    def record_isolated(self, facts, *, envelope=None, **options):
        self.recorded_commands = []
        def resolve(name, sentence):
            resolve.provisional = dict(status='PROVISIONAL', as_written=name)
            return name, 'new_unchecked'
        def register(_dsn, value):
            self.recorded_commands.append(copy.deepcopy(value))
            return entry(value)
        data = dict(host_id=HOST, partition_key='기록', work_unit_id=UNIT, facts=facts)
        data.update(envelope or {})
        before = copy.deepcopy(data)
        with patch.object(sd, 'resolver', return_value=resolve), \
             patch.object(pg, 'register', side_effect=register), \
             patch.object(cli, 'snapshot', return_value={'baseline': {}}), \
             patch.object(cli, 'baseline_ref', return_value=None):
            out = cli.record('fake', data, isolate_invalid=True, **options)
        self.assertEqual(data, before)
        return out

    def test_parent_shape_reaches_durable_rejection_before_warmup(self):
        ent = entry(body([{**fact(), 'parent_subject': ['bad']}]))
        self.db.seed(entries=[ent])
        judge = Mock(side_effect=AssertionError('must not judge malformed parent'))
        with patch.object(wd, '_proposed', return_value=[ent]), \
             patch('embedding_inputs.warm') as warm, \
             patch.object(sd, 'with_known_aliases', side_effect=lambda cur,host,f,domain:f):
            out = wd.run_worktime('fake', 1, judge)
        warm.assert_not_called(); judge.assert_not_called()
        self.assertEqual(out['results'][0]['state'], 'rejected_input')
        resumed = FakeDB(self.db.path)
        with patch.object(pg, 'connect', side_effect=resumed.connect):
            saved = vr.read('fake', entry_id=ent['entry_id'])[0]
        self.assertTrue(any(e['code'] == 'E_SCHEMA' and e['where'] == 'parent_subject'
                            for e in saved['errors']))

    def test_parent_shape_checks_container_and_known_member_types(self):
        for parent in (['bad'], 'bad', 7, {'name': []}, {'description': 1}, {'subject_type': {}}):
            with self.subTest(parent=parent):
                self.assertTrue(wc.fact_shape({**fact(), 'parent_subject': parent}, wc.Contract.PG_LEDGER_V1))
        for parent in (None, {}, {'name': '부모', 'description': '설명', 'subject_type': '기능'}):
            with self.subTest(parent=parent):
                self.assertFalse(wc.fact_shape({**fact(), 'parent_subject': parent}, wc.Contract.PG_LEDGER_V1))

    def test_fact_shape_errors_isolate_before_warmup_and_normalization(self):
        values = [{**fact(), 'reason': 7}, fact(), None]
        with patch('embedding_inputs.warm') as warm, \
             patch.object(cli.runner, 'normalize_fact', wraps=cli.runner.normalize_fact) as normalize:
            out = self.record_isolated(values, same=Mock())
        self.assertEqual(out['recorded_indices'], [1])
        self.assertEqual([f['fact_index'] for f in out['held_facts']], [0, 2])
        self.assertEqual(len(self.recorded_commands), 1)
        self.assertEqual(len(self.recorded_commands[0]['facts']), 1)
        self.assertEqual(warm.call_args.args[0], [fact()])
        self.assertEqual(normalize.call_count, 1)
        saved = vr.read('fake', request_id=out['request_id'])[0]
        self.assertEqual({e['fact_index'] for e in saved['errors']}, {0, 2})

    def test_envelope_failure_is_not_downgraded_to_fact_isolation(self):
        out = self.record_isolated([fact(), {**fact(), 'reason': 7}], envelope={'state': 'absorbed'})
        self.assertFalse(out['ok'])
        self.assertFalse(self.recorded_commands)
        self.assertIn('E_AUTHORITY', [e['code'] for e in out['errors']])

    def test_all_shape_invalid_facts_remain_held_without_registration(self):
        out = self.record_isolated([{**fact(), 'reason': 7}, None])
        self.assertFalse(out['ok']); self.assertFalse(self.recorded_commands)
        self.assertEqual(out['recorded_indices'], [])
        self.assertEqual([f['fact_index'] for f in out['held_facts']], [0, 1])
        self.assertIsNone(vr.read('fake', request_id=out['request_id'])[0]['entry_id'])

    def test_postcommit_receipt_error_preserves_registered_entry_in_typed_response(self):
        with patch.object(vr, 'save', side_effect=OSError('private driver text must not leak')):
            with self.assertRaises(wc.WriteContractError) as caught:
                self.record_isolated([fact(), {**fact(), 'kind': 'bad'}])
        result = caught.exception.as_result()
        self.assertFalse(result['ok']); self.assertTrue(result['registration_committed'])
        self.assertFalse(result['resubmit_record'])
        self.assertTrue(result['entry_id']); self.assertEqual(result['work_unit_id'], UNIT)
        self.assertEqual(result['recorded_indices'], [0])
        self.assertEqual(result['held_facts'][0]['fact_index'], 1)
        self.assertEqual(len(self.recorded_commands), 1)
        self.assertEqual(result['errors'][0]['code'], 'E_RECEIPT_PERSISTENCE')
        self.assertIsNone(result['validation_receipt_id'])
        self.assertNotIn('private driver text', json.dumps(result))
        result['held_facts'].clear()
        self.assertTrue(caught.exception.registration['held_facts'])

    def test_postcommit_migration_error_preserves_registered_entry(self):
        self.db.seed(migrated=False)
        with self.assertRaises(wc.WriteContractError) as caught:
            self.record_isolated([fact(), {**fact(), 'reason': 7}])
        result = caught.exception.as_result()
        self.assertTrue(result['registration_committed'])
        self.assertEqual(result['errors'][0]['code'], 'E_MIGRATION_REQUIRED')
        self.assertEqual(result['recorded_indices'], [0])
        self.assertFalse(result['resubmit_record'])
        self.assertTrue(result['entry_id']); self.assertTrue(result['request_id'])
        self.assertIsNone(result['validation_receipt_id'])
        self.assertEqual(len(self.recorded_commands), 1)

    def test_precommit_typed_error_never_claims_registration(self):
        error = vr.ValidationReceiptMigrationRequired()
        result = error.as_result()
        self.assertNotIn('registration_committed', result)
        self.assertNotIn('entry_id', result)

    def test_profile_is_typed_and_not_a_caller_bypass_bool(self):
        with self.assertRaises(TypeError): wc.admission(body(),True)
        with self.assertRaises(TypeError): wc.validate_fact(fact(),'pg-ledger/v1')


if __name__ == '__main__':
    unittest.main()
