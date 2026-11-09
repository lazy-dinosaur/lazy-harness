"""Owned real-PostgreSQL checks; no production DSN, model server or real embeddings.
Synthetic vectors deliberately use the explicit1024 test transport dimension;
this proves SQL/pgvector structure, never the pinned local model's semantic space.
"""
import test_session_guard
import copy
import hashlib
import json
import math
import os
import sys
from pathlib import Path
from urllib.parse import urlparse
from uuid import uuid4

import pytest
import conftest as owned
import embed
import store_pg as pg
import subject_dict as sd
import subject_contract as sc
import domain_router as dr
import digest_driver as dd
import worktime_driver as wd
import knowledge_cli as cli
from test_store_pg import host

ROOT = Path(__file__).parent
sys.path.insert(0,str(ROOT/'scale-04'))
import place_write_absorb as absorb
import pipeline
from safety import save

_artifact_root = os.environ.get('LH_STAGED_SQL_ARTIFACTS')
if not _artifact_root:
    pytest.skip('owned SQL integration requires explicit staged runner/artifact root',allow_module_level=True)
ART = Path(_artifact_root)
DIM = 1024


def fixed_vectors(texts, role):
    result=[]
    for text in texts:
        raw=hashlib.sha256((role+'\0'+text).encode()).digest()
        vector=[(raw[i%len(raw)]+1)/256. for i in range(DIM)]
        norm=math.sqrt(sum(x*x for x in vector))
        result.append([x/norm for x in vector])
    return result


@pytest.fixture(scope='session',autouse=True)
def embed_service():
    # Override ONLY the test's model-server fixture, not its loopback network guard.
    test_session_guard.assert_local_provider()
    embed.configure_broker(fixed_vectors,model_id=embed.MODEL_ID,dimension=DIM)
    try:
        yield 'explicit-synthetic-vector-port-no-server'
    finally:
        embed.configure_broker()


@pytest.fixture(scope='session')
def dsn():
    previous=owned.NAME
    name='lh-staged-sql-265-'+uuid4().hex[:12]
    owned.NAME=name
    generator=owned.dsn.__wrapped__()
    receipt={'name':name,'image':owned.IMAGE,'owned_fresh':True,'cleanup_verified':False}
    try:
        target=next(generator)
        parsed=urlparse(target)
        assert parsed.hostname=='127.0.0.1' and parsed.username=='postgres' and parsed.path=='/postgres'
        receipt.update(host=parsed.hostname,port=parsed.port)
        ART.mkdir(parents=True,exist_ok=True)
        (ART/'owner-01.json').write_text(json.dumps(receipt))
        yield target
    finally:
        try:
            generator.close()  # existing fixture removes ONLY its own exact name
            receipt['cleanup_verified']=True
            ART.mkdir(parents=True,exist_ok=True)
            (ART/'owner-01.json').write_text(json.dumps(receipt))
        finally:
            owned.NAME=previous


@pytest.fixture(scope='session',autouse=True)
def current_owned_schema(dsn):
    # Only the freshly created fixture target: diagnostics migration + same two
    # unit-first DDL operations as scale-04/local_db.apply_unit_first_schema.
    assert urlparse(dsn).hostname=='127.0.0.1'
    with pg.connect(dsn) as conn,conn.cursor() as cur:
        cur.execute("select to_regclass('knowledge.validation_receipt')")
        if cur.fetchone()[0] is None:  # conftest now applies 0023 for the whole session
            cur.execute((ROOT/'migrations/0023_validation_receipt.sql').read_text())
    with pg.connect(dsn) as conn,conn.cursor() as cur:
        cur.execute('alter table knowledge.subject alter column subject_type drop not null')
        cur.execute('alter table knowledge.subject drop constraint if exists subject_type_fixed')
    yield


def reply(packet):
    selected={'is_supported':'supported','durability':'durable_fact','impact':'changes_decisions',
              'correction_evidence':'refutes','scope':'preserved',
              'invalidation_evidence':'invalidates','replacement_exists':'no_replacement_needed'}
    answers={}
    for key,q in packet['questions'].items():
        if q['type']=='noul':
            answers[key]={'type':'noul','noul':.96}
        else:
            value=selected[key]
            assert value in q['criteria']
            probabilities={k:0. for k in q['criteria']}
            probabilities[value]=.96
            probabilities['none_or_uncertain']=.04
            answers[key]={'type':'choice','choice':value,'probabilities':probabilities}
    return {'answers':answers,'jev_model_requested':'synthetic-fixed','jev_model_actual':'synthetic-fixed',
            'input_tokens':0,'output_tokens':0,'cost_usd':0.,'usage_source':'synthetic'}


def seed(dsn,host):
    domain='예약'
    sid=str(uuid4())
    with sc.unit_first_metadata(),pg.connect(dsn) as conn,conn.cursor() as cur:
        dr.ensure(cur,host,domain,'예약 업무')
        actual=sd.register(cur,host,'예약 시트',embed.encode_query('예약 시트'),domain=domain,
                           description='예약 시간을 표시하는 대상',subject_id=sid,allow_embed=False)
    assert actual==sid
    return {'subject':'예약 시트','subject_description':'예약 시간을 표시하는 대상','domain':domain,
            'fact':'예약 시트는 예약 시간을 표시한다.','kind':'fact','operation':'add','reason':'원문 동작 보존',
            'evidence_source':'official_doc','evidence_refs':[{'type':'official_doc','locator':'control.md#L1',
             'quote':'예약 시트는 예약 시간을 표시한다.'}],'keywords':['예약','시간'],'aliases':[],
            'identity_ref':{'host_id':host,'domain':domain,'subject_id':sid},'subject_id':sid}


def register(dsn,host,fact):
    unit=str(uuid4())
    identity={k:copy.deepcopy(fact.get(k)) for k in ('fact','subject','domain','aliases','evidence_refs','identity_ref','subject_id','source_unit')}
    def check(index,candidate):
        return [] if index==0 and all(candidate.get(k)==v for k,v in identity.items()) else [{'code':'E_GROUNDING_DRIFT','where':'fact','detail':'control binding drift'}]
    return absorb.record_unit(unit,fact,lambda data,**kw:cli.record(dsn,data,same=None,embed_fn=embed.encode_queries,**kw),host,check)


def finish(dsn,result,fact,judge=reply):
    with sc.unit_first_metadata():
        reviewed=wd.run_worktime(dsn,1,reply,entry_ids=[result['entry_id']],semantic_grounding=True)
        assert reviewed['results'][0]['state']=='provisional'
        pg.complete(dsn,result['work_unit_id'])
        assert dr.route_pending(dsn,result['work_unit_id'])==[(fact['identity_ref']['host_id'],fact['domain'])]
        return dd.run_digestion(dsn,result['work_unit_id'],judge,domain=fact['domain'],workers=1,embed_fn=embed.encode_queries)


def test_01_real_sql_register_actor_and_persistent_canonical(dsn,host):
    fact=seed(dsn,host)
    registered=register(dsn,host,fact)
    assert registered.get('entry_id'),registered
    result=finish(dsn,registered,fact)
    assert result['status']=='absorbed',result
    with pg.connect(dsn) as conn,conn.cursor() as cur:
        cur.execute('select text,subject_id::text,revision,form from knowledge.fragment where host_id=%s',(host,))
        rows=cur.fetchall()
        assert len(rows)==1 and rows[0][0]==fact['fact'] and rows[0][1]==fact['subject_id'] and rows[0][2]==1 and rows[0][3]
        cur.execute('select count(*) from knowledge.absorption where work_unit_id=%s',(registered['work_unit_id'],))
        assert cur.fetchone()[0]==1


def test_02_missing_worktime_answers_are_durable_rejection(dsn,host):
    fact=seed(dsn,host)
    registered=register(dsn,host,fact)
    with sc.unit_first_metadata():
        result=wd.run_worktime(dsn,1,lambda packet:{'answers':{}},entry_ids=[registered['entry_id']],semantic_grounding=True)
    assert result['results'][0]['state']=='rejected_input'
    with pg.connect(dsn) as conn,conn.cursor() as cur:
        cur.execute('select errors from knowledge.validation_receipt where entry_id=%s',(registered['entry_id'],))
        assert any('E_ANSWER' in str(row[0]) for row in cur.fetchall())
        cur.execute('select count(*) from knowledge.fragment where host_id=%s',(host,))
        assert cur.fetchone()[0]==0


def test_03_missing_actor_answers_never_commit_canonical(dsn,host):
    fact=seed(dsn,host)
    registered=register(dsn,host,fact)
    result=finish(dsn,registered,fact,judge=lambda packet:{'answers':{}})
    assert result['status']=='needs_recheck',result
    with pg.connect(dsn) as conn,conn.cursor() as cur:
        cur.execute('select count(*) from knowledge.fragment where host_id=%s',(host,))
        assert cur.fetchone()[0]==0


def test_04_actual_update_cas_retains_selected_uuid(dsn,host):
    fact=seed(dsn,host)
    first=register(dsn,host,fact)
    assert finish(dsn,first,fact)['status']=='absorbed'
    with pg.connect(dsn) as conn,conn.cursor() as cur:
        cur.execute('select id::text from knowledge.fragment where host_id=%s',(host,))
        fid=cur.fetchone()[0]
    changed=copy.deepcopy(fact)
    changed.update(operation='update',target_ref=fid,expected_revision=1,fact='예약 시트는 변경된 예약 시간을 표시한다.')
    changed['evidence_refs'][0]['quote']=changed['fact']
    updated=register(dsn,host,changed)
    assert updated.get('entry_id'),updated
    result=finish(dsn,updated,changed)
    assert result['status']=='absorbed',result
    with pg.connect(dsn) as conn,conn.cursor() as cur:
        cur.execute('select revision,text,subject_id::text from knowledge.fragment where id=%s',(fid,))
        assert cur.fetchone()==(2,changed['fact'],fact['subject_id'])


def test_05_actual_readback_uses_persistent_rows(dsn,host,tmp_path,monkeypatch):
    fact=seed(dsn,host)
    registered=register(dsn,host,fact)
    assert finish(dsn,registered,fact)['status']=='absorbed'
    record={'record_id':'SQL-CONTROL','path':'control.md','sha256':hashlib.sha256(fact['fact'].encode()).hexdigest()}
    plan={'host':host,'records':[record],'write_path':2,'search_embedding_variant':'plain'}
    save(tmp_path/'state/generated/SQL-CONTROL.json',{'write_path':2,'write_unit_ids':[registered['work_unit_id']],
         'facts':[fact],'judged_count':1,'held_units':[]})
    monkeypatch.setattr(pipeline,'HERE',tmp_path)
    monkeypatch.setattr(pipeline,'HOST',host)
    result=pipeline.readback(plan,dsn)
    assert result['complete'],result
    assert result['records'][0]['facts'][0]['text']==fact['fact']


def test_06_actual_commit_failure_rolls_back_fragment_receipt_and_event(dsn,host,monkeypatch):
    fact=seed(dsn,host)
    registered=register(dsn,host,fact)
    original=pg._transition
    def late_failure(cur,entry,state,actor,*args,**kwargs):
        result=original(cur,entry,state,actor,*args,**kwargs)
        if actor=='acceptance':
            raise RuntimeError('synthetic post-event commit failure')
        return result
    monkeypatch.setattr(pg,'_transition',late_failure)
    with pytest.raises(RuntimeError,match='post-event commit failure'):
        finish(dsn,registered,fact)
    with pg.connect(dsn) as conn,conn.cursor() as cur:
        cur.execute('select count(*) from knowledge.fragment where host_id=%s',(host,))
        assert cur.fetchone()[0]==0
        cur.execute('select count(*) from knowledge.absorption where work_unit_id=%s',(registered['work_unit_id'],))
        assert cur.fetchone()[0]==0
        cur.execute("select count(*) from knowledge.check_receipt where entry_id=%s and stage='digestion'",(registered['entry_id'],))
        assert cur.fetchone()[0]==0
        cur.execute('select state::text from knowledge.ledger_entry where entry_id=%s',(registered['entry_id'],))
        assert cur.fetchone()[0]=='eligible'
        cur.execute("select count(*) from knowledge.ledger_entry_event where entry_id=%s and actor='acceptance'",(registered['entry_id'],))
        assert cur.fetchone()[0]==0


def test_07_actual_target_change_during_judgement_requires_recheck(dsn,host):
    import subject_merge
    fact=seed(dsn,host)
    first=register(dsn,host,fact)
    assert finish(dsn,first,fact)['status']=='absorbed'
    with pg.connect(dsn) as conn,conn.cursor() as cur:
        cur.execute('select id::text from knowledge.fragment where host_id=%s',(host,))
        fid=cur.fetchone()[0]
    pending=copy.deepcopy(fact)
    pending.update(operation='update',target_ref=fid,expected_revision=1,fact='예약 시트는 첫 번째 변경 시간을 표시한다.')
    pending['evidence_refs'][0]['quote']=pending['fact']
    outer=register(dsn,host,pending)
    competing_text='예약 시트는 다른 변경 시간을 표시한다.'
    def competing_commit(packet):
        other=copy.deepcopy(fact)
        other.update(operation='update',target_ref=fid,expected_revision=1,fact=competing_text)
        other['evidence_refs'][0]['quote']=competing_text
        registered=register(dsn,host,other)
        with sc.unit_first_metadata():
            reviewed=wd.run_worktime(dsn,1,reply,entry_ids=[registered['entry_id']],semantic_grounding=True)
            assert reviewed['results'][0]['state']=='provisional'
            pg.complete(dsn,registered['work_unit_id'])
            dr.route_pending(dsn,registered['work_unit_id'])
            with pg.connect(dsn) as conn,conn.cursor() as cur:
                cur.execute("select receipt_id::text,packet from knowledge.check_receipt where entry_id=%s and stage='worktime'",(registered['entry_id'],))
                rid,checked_packet=cur.fetchone()
                seen=pg._history_max(cur,host,fact['domain'])
                generation=subject_merge.generation(cur,host,domain=fact['domain'])
            fixture={'packet':checked_packet,'answers':reply(checked_packet)['answers'],
                     'target_revision_seen':1,'baseline_history_seen':seen,'subject_generation_seen':generation}
            committed=pg.digest(dsn,registered['work_unit_id'],True,{rid:fixture},domain=fact['domain'])
            assert committed['status']=='absorbed',committed
        return reply(packet)
    result=finish(dsn,outer,pending,judge=competing_commit)
    assert result['status']=='needs_recheck',result
    with pg.connect(dsn) as conn,conn.cursor() as cur:
        cur.execute('select revision,text from knowledge.fragment where id=%s',(fid,))
        assert cur.fetchone()==(2,competing_text)
        cur.execute('select count(*) from knowledge.absorption where work_unit_id=%s',(outer['work_unit_id'],))
        assert cur.fetchone()[0]==0


def test_08_owned_postgres_restart_retains_committed_rows(dsn,host):
    import time
    fact=seed(dsn,host)
    registered=register(dsn,host,fact)
    assert finish(dsn,registered,fact)['status']=='absorbed'
    with pg.connect(dsn) as conn,conn.cursor() as cur:
        cur.execute('select pg_postmaster_start_time()')
        started_before=cur.fetchone()[0]
        cur.execute('select id::text,text,revision,subject_id::text from knowledge.fragment where host_id=%s',(host,))
        expected=cur.fetchone()
    assert owned.NAME.startswith('lh-staged-sql-265-')
    restarted=owned.docker('restart',owned.NAME)
    assert restarted.returncode==0,restarted.stderr
    # Docker's automatic host-port publication can change across restart. Bind
    # explicitly to the same owned container's newly reported loopback endpoint.
    published=owned.docker('port',owned.NAME,'5432/tcp')
    assert published.returncode==0,published.stderr
    address,new_port=published.stdout.strip().rsplit(':',1)
    assert address=='127.0.0.1' and 1<=int(new_port)<=65535
    parsed=urlparse(dsn)
    restarted_dsn=parsed._replace(netloc=f'{parsed.username}:{parsed.password}@127.0.0.1:{int(new_port)}').geturl()
    after=None
    for _ in range(120):
        try:
            with pg.connect(restarted_dsn) as conn,conn.cursor() as cur:
                cur.execute('select pg_postmaster_start_time()')
                after=cur.fetchone()[0]
            break
        except pg.driver.Error:
            time.sleep(.1)
    assert after is not None and after!=started_before
    with pg.connect(restarted_dsn) as conn,conn.cursor() as cur:
        cur.execute('select id::text,text,revision,subject_id::text from knowledge.fragment where host_id=%s',(host,))
        assert cur.fetchone()==expected
        cur.execute('select count(*) from knowledge.absorption where work_unit_id=%s',(registered['work_unit_id'],))
        assert cur.fetchone()[0]==1
    (ART/'restart-target-05.json').write_text(json.dumps({'name':owned.NAME,'port_before':parsed.port,'port_after':int(new_port),'postmaster_changed':after!=started_before,'canonical_rows_retained':True}))


def test_09_actual_maintenance_handlers_publish_descriptions_and_vectors(dsn,host):
    fact=seed(dsn,host)
    registered=register(dsn,host,fact)
    assert finish(dsn,registered,fact)['status']=='absorbed'
    descriptions=[]
    def describe(state):
        descriptions.append(copy.deepcopy(state))
        return '예약 시간 표시를 소유하는 예약 업무 대상'
    def no_pair_model(*args,**kwargs):
        raise AssertionError('one-object/one-domain control must not ask a pair merge model')
    with sc.unit_first_metadata(),pg.connect(dsn) as conn,conn.cursor() as cur:
        result=sd.maintain(cur,host,fact['domain'],describe=describe,embed_fn=embed.encode_queries,merge_luna=no_pair_model,merge_same=no_pair_model)
    assert result==[]
    assert len(descriptions)==2
    domains=dr.maintain_domains(dsn,host,embed.encode_queries,no_pair_model,no_pair_model)
    assert domains==[]
    with pg.connect(dsn) as conn,conn.cursor() as cur:
        cur.execute('select description,description_evidence from knowledge.subject where subject_id=%s',(fact['subject_id'],))
        text,evidence=cur.fetchone()
        assert text=='예약 시간 표시를 소유하는 예약 업무 대상' and evidence
        cur.execute('select description,description_evidence,maintenance_pending from knowledge.domain_type where host_id=%s and domain=%s',(host,fact['domain']))
        text,evidence,pending=cur.fetchone()
        assert text=='예약 시간 표시를 소유하는 예약 업무 대상' and evidence and pending is False
        cur.execute('select extensions.vector_dims(embedding) from knowledge.subject_embedding where subject_id=%s and model_id=%s',(fact['subject_id'],embed.MODEL_ID))
        assert cur.fetchone()[0]==DIM
        cur.execute('select extensions.vector_dims(embedding) from knowledge.domain_embedding where host_id=%s and domain=%s and model_id=%s',(host,fact['domain'],embed.MODEL_ID))
        assert cur.fetchone()[0]==DIM
        cur.execute('select text,subject_id::text from knowledge.fragment where host_id=%s',(host,))
        assert cur.fetchone()==(fact['fact'],fact['subject_id'])
