"""G16 II guarded local DB probes. Every semantic judge/writer is fake."""
import test_session_guard  # guard before application imports
import copy
import json
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
import digest_driver as dd
import domain_router as dr
import store_pg as pg
import subject_dict as sd
import subject_merge as sm
from test_store_pg import host, judgement, fixture
from test_subject_dict import judge_record


def stage(dsn, host, domain='A', unit=None, text='예약은 가능하다', subject='예약'):
    body = judgement(host, text=text)
    body['partition_key'] = domain
    body['facts'][0]['subject'] = subject
    if unit:
        body['work_unit_id'] = unit
    e = pg.register(dsn, body)
    pg.batch(dsn, 1, {e['entry_id']: [fixture(text=text)]}, entry_ids=[e['entry_id']])
    return body, e


def accept(snapshot):
    return {'relation': 'same', 'description_comparison': '두 설명과 인용이 동일 객체를 가리킨다',
            'evidence': [{'locator': 'test/fragment', 'quote': '동일 기능'}]}


def test_partitions_judge_concurrently_and_single_writer(dsn, host):
    a, _ = stage(dsn, host, 'A')
    b, _ = stage(dsn, host, 'B', text='결제는 필요하다', subject='결제')
    for body in (a,b):
        pg.complete(dsn, body['work_unit_id'])
        dr.route_pending(dsn, body['work_unit_id'])
    barrier = threading.Barrier(2)
    def judge(packet):
        barrier.wait(timeout=10)
        return judge_record(packet)
    with ThreadPoolExecutor(2) as pool:
        fs = [pool.submit(dd.run_digestion, dsn, x['work_unit_id'], judge, domain=d)
              for x,d in ((a,'A'),(b,'B'))]
        assert [f.result()['status'] for f in fs] == ['absorbed','absorbed']
    c, _ = stage(dsn, host, 'A', text='예약 취소는 가능하다', subject='예약 취소')
    pg.complete(dsn, c['work_unit_id'])
    calls = []
    def once(packet):
        calls.append(1)
        return judge_record(packet)
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: dd.run_digestion(dsn,c['work_unit_id'],once), range(2)))
    assert sorted(r['status'] for r in results) == ['absorbed','noop']
    assert len(calls) == 1


def test_cross_domain_wait_does_not_hold_sibling(dsn, host):
    seed, _ = stage(dsn, host, 'A')
    pg.complete(dsn, seed['work_unit_id'])
    dd.run_digestion(dsn, seed['work_unit_id'], judge_record)
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute('select id::text from knowledge.fragment where host_id=%s', (host,))
        target = cur.fetchone()[0]
    update = judgement(host, operation='update', target=target, text='예약은 금지한다')
    update['partition_key'] = 'A'
    e = pg.register(dsn, update)
    pg.batch(dsn, 1, {e['entry_id']: [fixture('update',text='예약은 금지한다',excerpt='예약은 가능하다',revision=1)]}, entry_ids=[e['entry_id']])
    sibling, _ = stage(dsn,host,'B',unit=update['work_unit_id'],text='결제는 필요하다',subject='결제')
    local, _ = stage(dsn,host,'A',unit=update['work_unit_id'],text='알림은 필요하다',subject='알림')
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("insert into knowledge.confirmation_queue(entry_id,fact_index,rule_id,reason) values(%s,0,%s,'human answer needed')",
                    (e['entry_id'],pg.DIGEST_RULE))
    pg.complete(dsn, update['work_unit_id'])
    result = dd.run_digestion(dsn, update['work_unit_id'], judge_record)
    assert result['partitions']['A']['status'] == 'waiting'
    assert result['partitions']['B']['status'] == 'absorbed'
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        rows = dr.fragments(cur,host,'A')
        pending = [r for r in rows if r.get('status') == '반영 대기']
        assert {r['text'] for r in pending} == {'예약은 금지한다','알림은 필요하다'}
        cur.execute("select text from knowledge.fragment where host_id=%s and domain='B'", (host,))
        assert cur.fetchall() == [('결제는 필요하다',)]


def test_router_creates_and_variant_alias_stays_in_partition(dsn, host):
    b, _ = stage(dsn,host,'A',text='예약관라는 30분 단위다',subject='예약관라')
    # G16 III: digestion compares only objects created after this raw record.
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        existing = sd.register(cur,host,'예약관리',vector=[1.,0.,0.],domain='A', subject_type='기능', description='합성 테스트 주어다.')
        sd.register(cur,host,'예약관라',vector=[1.,0.,0.],domain='B', subject_type='기능', description='합성 테스트 주어다.')
    pg.complete(dsn,b['work_unit_id'])
    assert dd.run_digestion(dsn,b['work_unit_id'],judge_record,same=lambda *_:[.99],embed_fn=lambda xs:[[1.,0.,0.] for _ in xs])['status']=='absorbed'
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        assert sd.lookup(cur,host,'예약관라','A')['subject_id'] == existing
    c,_=stage(dsn,host,'C',text='배송은 익일이다',subject='배송')
    pg.complete(dsn,c['work_unit_id'])
    assert dr.route_pending(dsn,c['work_unit_id'],choose=lambda *_:{'none':.99}) == [(host,'C')]


@pytest.mark.parametrize('relation,score,evidence,comparison',[
    ('different',.99,True,True),('part-of',.99,True,True),('unknown',.99,True,True),
    ('same',.79,True,True),('same',.99,False,True),('same',.99,True,False)])
def test_ambiguity_requires_all_evidence(relation,score,evidence,comparison):
    v=accept({});v['relation']=relation
    if not evidence:v['evidence']=[]
    if not comparison:v['description_comparison']=''
    assert not sm.ambiguity(v,score)


def test_three_distinct_holds_and_subject_auto_undo(dsn,host):
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        a=sd.register(cur,host,'예약',allow_embed=False,domain='A', subject_type='기능', description='합성 테스트 주어다.')
        b=sd.register(cur,host,'예약처리',allow_embed=False,domain='A', subject_type='기능', description='합성 테스트 주어다.')
        for n in range(3):
            cur.execute('''insert into knowledge.fragment(host_id,domain,alias,seq,text,kind,source,subject_id)
                values(%s,'A',%s,%s,%s,'fact','{"evidence_refs":[]}',%s)''',(host,'A:'+str(n+1),n+1,'새 근거 '+str(n),a))
            out=sm.automatic_merge(cur,host,a,b,lambda _: {'relation':'unknown'},lambda _:.99)
            assert out['holds']==n+1
        assert out['review_list'] is True
        assert len(sm.merge_review_list(cur,host))==1
        assert sm.automatic_merge(cur,host,a,b,accept,lambda _:.99)['cached'] is True
        cur.execute('''insert into knowledge.fragment(host_id,domain,alias,seq,text,kind,source,subject_id)
            values(%s,'A','A:4',4,'동일 기능을 증명하는 새 조각','fact','{"evidence_refs":[]}',%s)''',(host,a))
        out=sm.automatic_merge(cur,host,a,b,accept,lambda _:.8)
        assert out['status']=='merged'
        assert sm.merge_review_list(cur,host)==[]
        assert sd.follow(cur,host,a)['subject_id']==b
    sm.undo_merge(dsn,host,out['merge_id'],'wrong merge')
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        assert sd.follow(cur,host,a)['subject_id']==a


def test_domain_real_move_same_name_subject_merge_and_undo(dsn,host):
    bodies=[]
    for d in ('A','B'):
        b,_=stage(dsn,host,d,text=f'예약은 {d}에서 가능하다')
        pg.complete(dsn,b['work_unit_id']);dd.run_digestion(dsn,b['work_unit_id'],judge_record)
        bodies.append(b)
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute('select id::text,domain,text,form,subject_id::text from knowledge.fragment where host_id=%s order by id',(host,))
        before=cur.fetchall()
        out=dr.automatic_merge(cur,host,'A','B',accept,lambda _:.99)
        assert out['status']=='merged'
        cur.execute('select distinct domain,subject_id::text from knowledge.fragment where host_id=%s',(host,))
        assert len(cur.fetchall())==1
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        dr.undo_merge(cur,host,out['merge_id'],'wrong area')
        cur.execute('select id::text,domain,text,form,subject_id::text from knowledge.fragment where host_id=%s order by id',(host,))
        assert cur.fetchall()==before


def test_cross_domain_leaf_follows_merge_without_writing_target(dsn,host):
    b,_=stage(dsn,host,'A');pg.complete(dsn,b['work_unit_id']);dd.run_digestion(dsn,b['work_unit_id'],judge_record)
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        a=sd.register(cur,host,'결제',allow_embed=False,domain='B', subject_type='기능', description='합성 테스트 주어다.')
        z=sd.register(cur,host,'지불',allow_embed=False,domain='B', subject_type='기능', description='합성 테스트 주어다.')
        sm.automatic_merge(cur,host,a,z,accept,lambda _:.99)
        cur.execute('select id::text,subject_id::text from knowledge.fragment where host_id=%s',(host,))
        fid,own=cur.fetchone()
        pg._write_form(cur,host,fid,2,{'fact':'결제는 필요하다','subject':'예약','leaf_links':[{'ord':0,'subject_id':a}]},own)
        cur.execute('select subject_id::text from knowledge.fragment_leaf where fragment_id=%s and revision=2',(fid,))
        assert cur.fetchone()[0]==z
        assert sd.follow(cur,host,a)['domain']=='B'
    pg.embed_unit(dsn,b['work_unit_id'],domain='A')
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute('select count(*) from knowledge.subject_embedding where subject_id=any(%s::uuid[])',([a,z],))
        assert cur.fetchone()[0]==0  # a leaf reference cannot make A write B's vectors


def test_partition_transaction_locks_are_independent(dsn,host):
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        dr.lock_partition(cur,host,'A')
        sd._lock_name(cur,host,'same alias','A')
        with pg.connect(dsn) as other, other.cursor() as second:
            second.execute("set local statement_timeout='300ms'")
            dr.lock_partition(second,host,'B')
            sd._lock_name(second,host,'same alias','B')
        with pytest.raises(pg.driver.Error,match='statement timeout'):
            with pg.connect(dsn) as other, other.cursor() as second:
                second.execute("set local statement_timeout='100ms'")
                dr.lock_partition(second,host,'A')


def test_entries_of_one_unit_route_separately_without_losing_sibling_facts(dsn,host):
    # User decision 2026-09-27: one routing decision per ledger entry (its facts together), not per whole unit.
    first=judgement(host,text='예약은 가능하다');first['partition_key']='A'
    first['facts'][0]['domain']='A'
    second=judgement(host,text='결제는 필요하다');second['partition_key']='B'
    second['facts'][0]['domain']='B';second['work_unit_id']=first['work_unit_id']
    for body in (first,second):
        e=pg.register(dsn,body)
        pg.batch(dsn,1,{e['entry_id']:[fixture(text=f['fact']) for f in body['facts']]},entry_ids=[e['entry_id']])
    pg.complete(dsn,first['work_unit_id'])
    result=dd.run_digestion(dsn,first['work_unit_id'],judge_record)
    assert result['count']==2
    assert dd.run_digestion(dsn,first['work_unit_id'],judge_record)=={'status':'noop'}
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute('select domain,count(*) from knowledge.fragment where host_id=%s group by domain order by domain',(host,))
        assert cur.fetchall()==[('A',1),('B',1)]


def test_facts_of_one_entry_share_one_routing_decision(dsn,host):
    body=judgement(host,text='예약은 가능하다');body['partition_key']='A'
    body['facts'][0]['domain']='A'
    second=judgement(host,text='결제는 필요하다')['facts'][0];second['domain']='B'
    body['facts'].append(second)
    e=pg.register(dsn,body)
    pg.batch(dsn,1,{e['entry_id']:[fixture(text=f['fact']) for f in body['facts']]},entry_ids=[e['entry_id']])
    pg.complete(dsn,body['work_unit_id'])
    result=dd.run_digestion(dsn,body['work_unit_id'],judge_record)
    assert result['count']==2  # no sibling fact is lost
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute('select domain,count(*) from knowledge.fragment where host_id=%s group by domain order by domain',(host,))
        assert cur.fetchall()==[('A',2)]


def test_domain_vector_confirmation_and_alias(dsn,host):
    import embed
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        dr.ensure(cur,host,'예약관리','예약 생성과 취소')
        cur.execute('insert into knowledge.domain_embedding(host_id,domain,model_id,embedding) values(%s,%s,%s,%s::extensions.vector)',
                    (host,'예약관리',embed.MODEL_ID,'[1,0,0]'))
    b,_=stage(dsn,host,'예약관라');pg.complete(dsn,b['work_unit_id'])
    parts=dr.route_pending(dsn,b['work_unit_id'],confirm=lambda *_:[.99],embed_fn=lambda xs:[[1.,0.,0.] for _ in xs])
    assert parts==[(host,'예약관리')]
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute('select domain from knowledge.domain_alias where host_id=%s and alias=%s',(host,'예약관라'))
        assert cur.fetchone()[0]=='예약관리'
        assert sm.generation(cur,host,domain='예약관리')==0
        dr.ensure(cur,host,'B','다른 도메인')
        sm._bump(cur,host,'B')
        assert sm.generation(cur,host,domain='예약관리')==0


def test_tick_routes_before_parallel_partition_actors(dsn,host,monkeypatch,tmp_path):
    import poller
    a,_=stage(dsn,host,'A');b,_=stage(dsn,host,'B',text='결제는 필요하다',subject='결제')
    for body in (a,b):pg.complete(dsn,body['work_unit_id'])
    monkeypatch.setattr(poller,'_candidates',lambda *_:([
        {'work_unit_id':x['work_unit_id'],'entries':1} for x in (a,b)],[]))
    barrier=threading.Barrier(2)
    def judge(packet):
        barrier.wait(timeout=10)
        return judge_record(packet)
    result=poller.tick(dsn,judge,workers=2,state=tmp_path/'state.json',maintenance={
        'describe':lambda _: '예약과 결제 업무 설명', 'embed_fn':lambda xs:[[1.,0.,0.] for _ in xs],
        'merge_luna':accept,'merge_same':lambda _:.99})
    assert result['domain_maintenance'][0]['status']=='merged'
    assert result['skipped']['failed']==0
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute('select count(*) from knowledge.fragment where host_id=%s',(host,))
        assert cur.fetchone()[0]==2


def test_maintenance_factory_only_calls_injected_adapters():
    calls=[]
    def generator(snapshot,task):
        calls.append((snapshot,task))
        return {'description':'근거 포함 설명'} if 'Return JSON {"description"' in task else accept(snapshot)
    adapters=dd.make_maintenance({},generator=generator,same=lambda _:.99,embed_fn=lambda xs:[[1.,0.,0.] for _ in xs])
    assert calls==[]
    assert adapters['describe']({'name':'예약'})=='근거 포함 설명'
    assert sm.ambiguity(adapters['merge_luna']({}),adapters['merge_same']({}))
    assert len(calls)==2


def test_description_writer_vectors_and_evidence(dsn,host):
    b,_=stage(dsn,host,'A');pg.complete(dsn,b['work_unit_id'])
    result=dd.run_digestion(dsn,b['work_unit_id'],judge_record,
        maintenance={'describe':lambda snapshot:'예약 기능과 코드 근거 설명',
                     'embed_fn':lambda xs:[[1.,0.,0.] for _ in xs]})
    assert result['status']=='absorbed'
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute('select description,description_evidence from knowledge.subject where host_id=%s',(host,))
        description,evidence=cur.fetchone();assert description and evidence
        cur.execute('select count(*) from knowledge.domain_embedding where host_id=%s',(host,))
        assert cur.fetchone()[0]==1
