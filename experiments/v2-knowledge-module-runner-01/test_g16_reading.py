"""G16 IV guarded local DB, fake query vectors and fake relevance/writer only."""
import test_session_guard
import json
from pathlib import Path
import pytest
import brief
import collect
import domain_router as dr
import store_pg as pg
import subject_dict as sd
import worker_tools as wt
from test_store_pg import host
from test_g16_actors import stage


@pytest.fixture(autouse=True)
def reading_flags(monkeypatch, tmp_path):
    for key in ('LH_READ_PLAN', 'LH_READ_STATS', 'LH_EXPAND', 'LH_SUBJECT_EXPAND_CAP', 'LH_BRIEF_MAPREDUCE'):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv('LH_KNOWLEDGE_SEARCH_DIR', str(tmp_path))
    monkeypatch.setattr(pg.embed, 'encode_query', lambda _: [1., 0., 0.])


def subject(cur, host, domain, name):
    dr.ensure(cur, host, domain, '영역 설명')
    sid = sd.register(cur, host, name, [1., 0., 0.], domain=domain)
    cur.execute('update knowledge.subject set description=%s where subject_id=%s', ('주어 설명' * 60, sid))
    cur.execute('''insert into knowledge.domain_embedding(host_id,domain,model_id,embedding) values(%s,%s,%s,'[1,0,0]')
        on conflict do nothing''', (host, domain, pg.embed.MODEL_ID))
    return sid


def fragment(cur, host, domain, seq, sid=None, group=None, active=True):
    cur.execute('''insert into knowledge.fragment(host_id,alias,domain,seq,text,kind,subject_id,group_id,source,active)
        values(%s,%s,%s,%s,%s,'fact',%s,%s,'{"record_id":"g16","origin":"test","evidence_refs":[]}',%s)
        returning id::text as id,host_id,alias,domain,seq,text,kind::text as kind,group_id,revision''',
        (host, f'{domain}-{seq}', domain, seq, f'항목 {domain}-{seq}는 유지한다', sid, group, active))
    return pg._row(cur)


def fake_search(monkeypatch, rows_by_query):
    def search(dsn, host, query, limit, **kwargs):
        return [r.copy() for r in rows_by_query.get(query, []) if r['id'] not in kwargs.get('exclude_ids', ())][:limit]
    monkeypatch.setattr(pg, 'search', search)


def ask(state, texts, question):
    return [1.] * len(texts)


def test_plan_vectors_content_bounds_and_read_only(dsn, host, monkeypatch):
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        ids = [subject(cur, host, f'D{i % 4}', f'주어{i}') for i in range(12)]
        for i, sid in enumerate(ids):
            for j in range(5):
                sd.add_alias(cur, host, f'별칭{i}-{j}', sid)
        cur.execute('select count(*) from knowledge.subject where host_id=%s', (host,))
        before = cur.fetchone()
    plan = wt.read_plan(dsn, host, '질문', ['질의'] * 8)
    assert 1 <= len(plan['domains']) <= 5 and len(plan['subjects']) == 8
    assert all(s['subject_id'] in ids and len(s['description']) == 180 and len(s['aliases']) <= 3 for s in plan['subjects'])
    assert all(d['description'] == '영역 설명' for d in plan['domains'])
    text = wt._plan_text(plan)
    assert '객체 [' in text and '별칭:' in text and '주어 설명' in text
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute('select count(*) from knowledge.subject where host_id=%s', (host,))
        assert cur.fetchone() == before
    # No subjects/domains from another host; absence is a valid compact map.
    assert wt.read_plan(dsn, 'not-this-host', '질문', []) == {'domains': [], 'subjects': []}


def test_subject_expansion_cross_domain_merge_chain_current_leaf_cap(dsn, host, monkeypatch):
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        root = subject(cur, host, 'A', '예약')
        old = subject(cur, host, 'A', '옛예약')
        older = subject(cur, host, 'A', '더옛예약')
        other = subject(cur, host, 'B', '대시보드')
        cur.execute('update knowledge.subject set merged_into=%s where subject_id=%s', (root, old))
        cur.execute('update knowledge.subject set merged_into=%s where subject_id=%s', (old, older))
        a = fragment(cur, host, 'A', 1, root)
        b = fragment(cur, host, 'A', 2, old)
        c = fragment(cur, host, 'B', 1, other)
        unrelated = fragment(cur, host, 'B', 2, other)
        fragment(cur, host, 'A', 3, root, active=False)
        cur.execute('''insert into knowledge.fragment_leaf(fragment_id,revision,ord,role,text,subject_id,polarity)
            values(%s,1,0,'then','예약 상태',%s,'pos')''', (c['id'], older))
        cur.execute('''insert into knowledge.fragment_leaf(fragment_id,revision,ord,role,text,subject_id,polarity)
            values(%s,2,0,'then','과거가 아닌 다른 revision',%s,'pos')''', (unrelated['id'], root))
    expanded = wt._expand_subjects(dsn, host, [a], [a])
    assert {r['id'] for r in expanded} == {a['id'], b['id'], c['id']}
    # Selecting an old ID also follows the chain; no fragment/domain/subject writes.
    plan = {'subjects': [{'subject_id': older}]}
    assert {r['id'] for r in wt._expand_subjects(dsn, host, [], [], plan)} == {a['id'], b['id'], c['id']}
    monkeypatch.setenv('LH_SUBJECT_EXPAND_CAP', '1')
    assert len(wt._expand_subjects(dsn, host, [a], [a])) == 2
    monkeypatch.setenv('LH_SUBJECT_EXPAND_CAP', '0')
    with pytest.raises(ValueError):
        wt._expand_subjects(dsn, host, [], [], plan)


def test_query_augmentation_and_public_brief_stats(dsn, host, monkeypatch):
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        sid = subject(cur, host, 'A', '예약')
        sd.add_alias(cur, host, '예약 별칭', sid)
        a = fragment(cur, host, 'A', 1, sid)
    monkeypatch.setenv('LH_READ_PLAN', '1')
    fake_search(monkeypatch, {'예약': [a]})
    plan, extra, stats = wt._read_setup(dsn, host, 'q', ['q', '예약 별칭'], augment=True)
    assert '예약' in extra and '예약 별칭' not in extra and len(extra) <= 4
    output = brief.brief(dsn, host, 'q', ['q'], ask, runner=lambda *_: ('요약', .01))
    assert output['brief'] == '요약' and output['writer_cost_usd'] == .01
    assert output['read_plan']['subjects'][0]['subject_id'] == sid
    assert '예약' in output['plan_document']
    assert output['collection_stats']['added'][a['id']]['stage'] == 'plan-query'
    search = wt.search(dsn, host, 'q', ['q'], ask)
    assert search['returned'] == 0  # search exposes vocabulary; only brief auto-augments
    assert '객체 [' in search['document'] and search['read_plan'] == output['read_plan']
    saved = json.loads((wt.search_dir() / (search['search_id'] + '.json')).read_text())
    assert saved['collection_stats'] == search['collection_stats']


def test_first_add_stages_group_domain_subject_and_flags_off(dsn, host, monkeypatch):
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        sid = subject(cur, host, 'A', '예약')
        a = fragment(cur, host, 'A', 1, sid, 'pair')
        b = fragment(cur, host, 'A', 2, sid, 'pair')
        c = fragment(cur, host, 'A', 3, sid)
        d = fragment(cur, host, 'A', 4, sid)
        e = fragment(cur, host, 'A', 5, sid)
    fake_search(monkeypatch, {'q': [a, c, d]})
    old_doc, old_stats = wt.collect_wide(dsn, host, 'q', ['q'], ask)
    assert set(old_stats) == {'relevant', 'collected', 'conflicts'}
    assert old_stats['collected'] == 5
    monkeypatch.setenv('LH_READ_STATS', '1')
    doc, stats = wt.collect_wide(dsn, host, 'q', ['q'], ask)
    assert doc == old_doc
    added = stats['collection_stats']['added']
    assert added[a['id']]['stage'] == 'page/judge'
    assert added[b['id']]['stage'] == 'group'
    assert added[e['id']]['stage'] == 'domain-expansion'
    monkeypatch.setenv('LH_EXPAND', 'subject')
    result = wt.search(dsn, host, 'q', ['q'], ask)
    assert result['returned'] == 5
    assert result['collection_stats']['added'][e['id']]['stage'] == 'subject-expansion'
    monkeypatch.delenv('LH_READ_STATS')
    monkeypatch.delenv('LH_EXPAND')
    monkeypatch.setattr(wt, 'read_plan', lambda *_: pytest.fail('flag-off planning call'))
    monkeypatch.setenv('LH_SUBJECT_EXPAND_CAP', 'invalid but off')
    assert wt.collect_wide(dsn, host, 'q', ['q'], ask) == (old_doc, old_stats)


def test_plan_augmentation_hard_bound_and_dedup(monkeypatch):
    plan = {'domains': [], 'subjects': [
        {'name': f'이름{i}', 'aliases': ['중복', '중복', f'별칭{i}']} for i in range(12)]}
    monkeypatch.setenv('LH_READ_PLAN', '1')
    monkeypatch.setattr(wt, 'read_plan', lambda *_: plan)
    _, extra, _ = wt._read_setup('unused', 'h', 'q', ['q', '중복'], augment=True)
    assert extra == ['이름0', '별칭0', '이름1', '별칭1']


def test_subject_default_cap_and_plan_without_seed_fragments(dsn, host):
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        sid = subject(cur, host, 'A', '예약')
        for n in range(155):
            fragment(cur, host, 'A', n + 1, sid)
    rows = wt._expand_subjects(dsn, host, [], [], {'subjects': [{'subject_id': sid}]})
    assert len(rows) == 150 and len({r['id'] for r in rows}) == 150
    assert rows[0]['seq'] == 1 and rows[-1]['seq'] == 150


def test_rejected_pages_are_diagnosable_without_changing_output(dsn, host, monkeypatch):
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        a = fragment(cur, host, 'A', 1)
    fake_search(monkeypatch, {'q': [a]})
    diagnostics = {}
    out = collect.collect_topic(dsn, host, ['q'], judge=lambda *_: [{'relevant': False, 'novel': False}], diagnostics=diagnostics)
    assert out['note'] == [] and diagnostics['added'] == {}
    assert diagnostics['seen'][a['id']]['judgement'] == {'relevant': False, 'novel': False}
    assert diagnostics['trace'][0]['stop'] == 'no_new_content'


def test_pending_render_search_more_and_mapreduce(dsn, host, monkeypatch):
    body, entry = stage(dsn, host, 'A', text='예약은 반영을 기다린다')
    pg.complete(dsn, body['work_unit_id'])
    dr.route_pending(dsn, body['work_unit_id'])
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        a = fragment(cur, host, 'A', 1)
    fake_search(monkeypatch, {'q': [a]})
    out = wt.search(dsn, host, 'q', ['q'], ask)
    assert out['returned'] == 1 and '반영 대기' in out['document']
    assert entry['entry_id'] in out['document']
    more = wt.more(dsn, out['search_id'], domain='A')
    assert more['count'] == 0 and '반영 대기' in more['document']
    doc, _ = wt.collect_wide(dsn, host, 'q', ['q'], ask)
    parts = brief.split_by_area(doc, len(doc) - 1)
    assert '반영 대기' in ''.join(parts) and '예약은 반영을 기다린다' in ''.join(parts)
