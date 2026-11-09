"""PG write-set planning tests over the actual read-only restored schema snapshot.
These alter JSON copies ONLY: no PG write, new authority, model/HTTP or embedding.
"""
import copy
import json
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[2]
E=ROOT/'.local/g16-p6-minlive/unit1-local-operator-01/task306-actual-coverage-01'
sys.path.insert(0,str(E))
import task314_host as h


class PGPlan(unittest.TestCase):
    def setUp(self):
        self.initial=h.load(E/'task314/bound02/pg-before.json')
        self.unit=h.previous.retained_context()[0]['unit']
        packet=h.load(next((E/'task314/bound02/units'/self.unit['unit_id']).glob('subject-*.json')))
        self.namespace={k:{f:v for f,v in packet[k]['chosen'].items() if f!='vector'} for k in ('domain','subject')}
        self.validate=h.delta_validator(self.initial,self.unit,self.namespace)
    def test_planned_own_catalog_addition_not_initial_fidelity_drift(self):
        after=copy.deepcopy(self.initial)
        row=copy.deepcopy(after['knowledge.domain_type'][0]);row['host_id']=self.unit['host_id'];row['domain']='검색초기화'
        row['description']=self.namespace['domain']['description'];row['description_evidence']=[{'type':'source-organizing-area/v1',**self.namespace['domain']['area_evidence']}]
        after['knowledge.domain_type'].append(row)
        self.validate('namespace',self.initial,after)
    def test_initial_all21_history_cannot_change_even_in_own_phase(self):
        after=copy.deepcopy(self.initial);after['knowledge.fragment'][0]['text']='changed hospital rev2'
        with self.assertRaises(ValueError):self.validate('actor',self.initial,after)
    def test_other_domain_insert_rejected(self):
        after=copy.deepcopy(self.initial);row=copy.deepcopy(after['knowledge.domain_type'][0]);row['domain']='unapproved';after['knowledge.domain_type'].append(row)
        with self.assertRaises(ValueError):self.validate('namespace',self.initial,after)
    def test_unrelated_work_unit_cannot_be_recorded(self):
        after=copy.deepcopy(self.initial);row=copy.deepcopy(after['knowledge.work_unit'][0]);row['work_unit_id']='other-unit';after['knowledge.work_unit'].append(row)
        with self.assertRaises(ValueError):self.validate('record',self.initial,after)
    def test_own_real_work_unit_and_event_linkage(self):
        after=copy.deepcopy(self.initial);row=copy.deepcopy(after['knowledge.work_unit'][0]);row['work_unit_id']=self.unit['unit_id'];after['knowledge.work_unit'].append(row)
        event=copy.deepcopy(after['knowledge.work_unit_event'][0]);event['work_unit_id']=self.unit['unit_id'];after['knowledge.work_unit_event'].append(event)
        self.validate('record',self.initial,after)
    def test_schema_change_never_wildcard(self):
        after=copy.deepcopy(self.initial);after['knowledge.toy_store']=[]
        with self.assertRaises(ValueError):self.validate('namespace',self.initial,after)
    def completion_fixture(self):
        before=copy.deepcopy(self.initial)
        unit=copy.deepcopy(before['knowledge.work_unit'][0]);unit.update(work_unit_id=self.unit['unit_id'],status='active')
        entry=copy.deepcopy(before['knowledge.ledger_entry'][0]);entry.update(entry_id='fixture-own-complete',work_unit_id=self.unit['unit_id'],state='provisional')
        before['knowledge.work_unit'].append(unit);before['knowledge.ledger_entry'].append(entry)
        after=copy.deepcopy(before);after['knowledge.work_unit'][-1]['status']='completed';after['knowledge.ledger_entry'][-1]['state']='eligible'
        for table,link,value in (('work_unit_event','work_unit_id',self.unit['unit_id']),('ledger_entry_event','entry_id','fixture-own-complete')):
            event=copy.deepcopy(after['knowledge.'+table][0]);event[link]=value
            after['knowledge.'+table].append(event)
        return before,after
    def test_complete_promotes_only_own_provisional_entry_and_both_events(self):
        before,after=self.completion_fixture()
        self.validate('complete',before,after)
    def test_complete_cannot_admit_foreign_entry_event(self):
        before,after=self.completion_fixture();after['knowledge.ledger_entry_event'][-1]['entry_id']='foreign-fixture-entry'
        with self.assertRaises(ValueError):self.validate('complete',before,after)
    def test_complete_cannot_edit_any_preexisting_protected_entry(self):
        before,after=self.completion_fixture();after['knowledge.ledger_entry'][0]['state']='changed-protected'
        with self.assertRaises(ValueError):self.validate('complete',before,after)
    def test_partial_current_write_set_rejected_before_reconciliation(self):
        after=copy.deepcopy(self.initial);after['knowledge.subject'][0]['description']='partial unrelated write'
        with self.assertRaises(ValueError):self.validate('namespace',self.initial,after)
    def test_fresh_source_negative_unclear_never_overridden_by_old_DATA(self):
        from task314_pipeline import fresh_source_choice
        for result in ({'supported':0.1,'mismatch':0.8,'uncertain':0.1},{'supported':0.1,'mismatch':0.1,'uncertain':0.8}):
            calls=[]
            def choose(*args):calls.append(args);return result
            with self.assertRaises(ValueError):fresh_source_choice(choose,lambda message,trace:ValueError(message))('fidelity',{},dict.fromkeys(result,''))
            self.assertEqual(len(calls),1)
    def test_positive_source_and_other_ordinary_choices_unchanged(self):
        from task314_pipeline import fresh_source_choice
        result={'supported':0.8,'mismatch':0.1,'uncertain':0.1}
        self.assertEqual(fresh_source_choice(lambda *a:result,ValueError)('fidelity',{},{}),result)
        self.assertEqual(fresh_source_choice(lambda *a:{'constraint':1},ValueError)('kind',{},{}),{'constraint':1})
    def test_actual_protocol_failure_cannot_trigger_legacy_question_retry(self):
        from task314_pipeline import native_once
        class Hold(BaseException):pass
        calls=[]
        def send():calls.append(1);raise ValueError('provider protocol failed')
        with self.assertRaises(Hold):native_once(send,Hold)
        self.assertEqual(calls,[1])

    def test_no_business_effect_before_permission_actual_hook(self):
        source=(ROOT/'experiments/v2-knowledge-module-runner-01/task314_pipeline.py').read_text()
        self.assertIn("if probe:raise Boundary('first-business-effect'",source)
        self.assertIn('return authority.effect(phase,effect,lambda r:x.artifact_value(r))',source)


class CommitGuard(unittest.TestCase):
    def fixture(self):
        from contextlib import contextmanager
        from types import SimpleNamespace
        import time
        self.events=[]
        class Cursor:
            def __enter__(self):return self
            def __exit__(self,*_):pass
            def execute(cur,sql):self.events.append(sql)
        class Conn:
            def cursor(conn):return Cursor()
            def commit(conn):self.events.append('commit')
        @contextmanager
        def raw(dsn):
            try:yield Conn()
            except BaseException:self.events.append('rollback');raise
            else:self.events.append('real-context-commit')
        authority=SimpleNamespace(active='namespace',before={'actual':0},write_end=time.time()+900,
                    check=lambda:True,_dependencies=lambda:None,
                    validate_delta=lambda phase,before,after:self.events.append(('write-set',after)))
        return raw,authority
    def test_precommit_uses_actual_connection_write_set(self):
        from task314_pg_guard import guarded_connect
        raw,a=self.fixture()
        with guarded_connect(raw,'fixture',a,lambda conn:{'actual':1},owned_dsn='fixture'):pass
        self.assertEqual(self.events,[('write-set',{'actual':1}),'real-context-commit'])
    def test_expired_write_rolls_back_before_actual_commit(self):
        from task314_pg_guard import guarded_connect
        raw,a=self.fixture();a.write_end=0
        with self.assertRaises(ValueError):
            with guarded_connect(raw,'fixture',a,lambda conn:{},owned_dsn='fixture'):pass
        self.assertEqual(self.events,['rollback'])
    def test_before_effect_connection_is_RO_and_explicit_commit_guarded(self):
        from task314_pg_guard import guarded_connect
        raw,a=self.fixture();a.active=None
        with guarded_connect(raw,'fixture',a,lambda conn:{'actual':0},owned_dsn='fixture') as conn:conn.commit()
        self.assertEqual(self.events,['set transaction read only','commit','real-context-commit'])


if __name__=='__main__':unittest.main()
