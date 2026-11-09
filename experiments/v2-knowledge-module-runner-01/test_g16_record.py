"""G16 III: provisional receipts are read-only; only actors finalize objects."""
import test_session_guard
import json
import knowledge_cli as cli
import subject_dict as sd
import store_pg as pg
import digest_driver as dd
import domain_router as dr
from test_store_pg import host, fixture
from test_subject_dict import body_of, stored, fake_embed, same, judge_record


def seed(dsn, host, domain, name, vector=None):
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        dr.ensure(cur, host, domain, '')
        return sd.register(cur, host, name, vector, allow_embed=False, domain=domain)


def record(dsn, host, text, subject, domain='D', **kw):
    fact = body_of(host, text, subject)['facts'][0]
    return cli.record(dsn, {'host_id': host, 'partition_key': domain, 'facts': [fact]},
                      same=kw.get('same', same), embed_fn=fake_embed)


def finish(dsn, result, **kw):
    f = stored(dsn, result['entry_id'])
    pg.batch(dsn, 1, {result['entry_id']: [fixture(text=f['fact'])]}, entry_ids=[result['entry_id']])
    pg.complete(dsn, result['work_unit_id'])
    return dd.run_digestion(dsn, result['work_unit_id'], judge_record, same=kw.get('same', same), embed_fn=fake_embed)


def dictionary(dsn, host):
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        result = []
        for table in ('subject', 'subject_alias', 'subject_embedding', 'domain_type'):
            cur.execute(f'select row_to_json(t)::text from knowledge.{table} t order by 1')
            result.append(cur.fetchall())
        return result


def test_read_only_rename_and_new_candidate(dsn, host):
    sid = seed(dsn, host, '예약영역', '예약관리', fake_embed(['예약관리'])[0])
    before = dictionary(dsn, host)
    out = record(dsn, host, '예약 관리 기능은 예약을 받는다', '예약 관리 기능', '제안영역')
    assert out['domain_proposal'] == '제안영역'
    hint = out['provisional_subjects'][0]
    assert hint['status'] == 'PROVISIONAL' and hint['subject_id'] == sid
    assert hint['domain'] == '예약영역' and hint['to'] == '예약관리'
    assert out['subjects'][0]['from'] == '예약 관리 기능'
    assert stored(dsn, out['entry_id'])['fact'] == '예약관리는 예약을 받는다'
    new = record(dsn, host, '채팅은 종료된다', '채팅')
    assert new['provisional_subjects'][0]['candidate'] == 'new subject candidate'
    assert dictionary(dsn, host) == before


def test_cross_domain_leaf_hint_finalized_only_by_actor(dsn, host):
    sid = seed(dsn, host, '예약영역', '예약관리')
    before = dictionary(dsn, host)
    out = record(dsn, host, 'IF 예약관리는 활성 상태다 THEN 대시보드는 표시된다', '대시보드', '대시보드영역')
    assert out['provisional_leaf_links'][0]['subject_id'] == sid
    assert dictionary(dsn, host) == before
    assert finish(dsn, out)['status'] == 'absorbed'
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute('select l.subject_id::text,f.domain from knowledge.fragment_leaf l join knowledge.fragment f on f.id=l.fragment_id where f.host_id=%s and l.ord=0', (host,))
        assert cur.fetchone() == (sid, '대시보드영역')
        assert sd.lookup(cur, host, '예약관리', '대시보드영역') is None


def test_recheck_only_post_record_candidates(dsn, host, monkeypatch):
    seed(dsn, host, 'D', '이전객체', fake_embed(['예약관리'])[0])
    out = record(dsn, host, '예약 관리 기능은 예약을 받는다', '예약 관리 기능', same=lambda s,t,q: [0.0]*len(t))
    sid = seed(dsn, host, 'D', '예약관리', fake_embed(['예약관리'])[0])
    seen = []
    original = sd.nearest
    def nearest(cur, host, vector, after=None, k=sd.TOP, domain=None):
        assert after is not None and domain == 'D'
        rows = original(cur, host, vector, after=after, k=k, domain=domain)
        seen.extend(c['name'] for c in rows)
        return rows
    monkeypatch.setattr(sd, 'nearest', nearest)
    assert finish(dsn, out)['status'] == 'absorbed'
    assert seen == ['예약관리']
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute('select subject_id::text from knowledge.fragment where host_id=%s', (host,))
        assert cur.fetchone()[0] == sid


def test_domain_created_only_at_digestion_and_same_names_stay_separate(dsn, host):
    foreign = seed(dsn, host, 'A', '예약관리')
    out = record(dsn, host, '예약관리는 예약을 받는다', '예약관리', 'B')
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute('select 1 from knowledge.domain_type where host_id=%s and domain=%s', (host, 'B'))
        assert cur.fetchone() is None
    assert finish(dsn, out)['status'] == 'absorbed'
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        assert sd.lookup(cur, host, '예약관리', 'B')['subject_id'] != foreign


def test_judge_receives_object_domain_description(dsn, host):
    seed(dsn, host, '예약영역', '예약관리', fake_embed(['예약관리'])[0])
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("update knowledge.subject set description='예약을 접수하는 객체' where host_id=%s", (host,))
    calls = []
    def judge(state, texts, question):
        calls.extend(json.loads(t) for t in texts)
        return [0.99]*len(texts)
    out = record(dsn, host, '예약 관리 기능은 예약을 받는다', '예약 관리 기능', same=judge)
    assert calls[0]['domain'] == '예약영역' and calls[0]['description'] == '예약을 접수하는 객체'
    assert out['provisional_subjects'][0]['candidate'] == 'matched existing object'


def test_new_leaf_rechecks_after_record(dsn, host):
    out = record(dsn, host, 'IF 예약 관리 기능은 활성 상태다 THEN 대시보드는 표시된다', '대시보드')
    assert out['provisional_leaf_links'][0]['candidate'] == 'new subject candidate'
    sid = seed(dsn, host, 'D', '예약관리', fake_embed(['예약관리'])[0])
    assert finish(dsn, out)['status'] == 'absorbed'
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute('select l.subject_id::text from knowledge.fragment_leaf l join knowledge.fragment f on f.id=l.fragment_id where f.host_id=%s and l.ord=0', (host,))
        assert cur.fetchone()[0] == sid
        assert sd.lookup(cur, host, '예약 관리 기능', 'D') is None  # leaf is a link, not alias promotion


def test_homonym_not_selected_without_judge_and_status_retains_proposal(dsn, host):
    seed(dsn, host, 'A', '예약관리')
    seed(dsn, host, 'B', '예약관리')
    out = record(dsn, host, '예약관리는 예약을 받는다', '예약관리', '제안', same=None)
    assert out['provisional_subjects'][0]['candidate'] == 'new subject candidate'
    state = cli.snapshot(dsn, out['work_unit_id'])
    assert state['record_proposals'][0]['domain_proposal'] == '제안'
    assert state['record_proposals'][0]['subjects'][0]['status'] == 'PROVISIONAL'

