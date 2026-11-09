"""G16 structural probes; no model calls."""
import json
from uuid import uuid4

import pytest
import domain_router
import migrate_domain_subject as migration
import store_pg as pg
import subject_dict
from test_store_pg import host  # noqa: F401


def test_assignment_rules_a_b_c_d():
    subjects = [dict(subject_id=x, name=x, merged_into=t) for x, t in
                [('rep', None), ('leaf', None), ('old', 'rep'), ('older', 'old'), ('orphan', None)]]
    fragments = [dict(subject_id='rep', domain=d) for d in ('B', 'A')]
    leaves = [dict(subject_id='leaf', domain=d) for d in ('A', 'B')]
    p = migration.plan(subjects, fragments, leaves)
    assert p == {'rep': (['A', 'B'], 'a'), 'leaf': (['A', 'B'], 'b'),
                 'old': (['A', 'B'], 'c'), 'older': (['A', 'B'], 'c'),
                 'orphan': (['subject:orphan'], 'd')}
    assert migration.plan(list(reversed(subjects)), fragments, leaves) == p


def test_remote_dsn_is_rejected_before_connect():
    with pytest.raises(ValueError, match='loopback'):
        migration.migrate('postgresql://example.com/forbidden', True)


def test_same_name_different_domain_and_fallback_creation(dsn, host):
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        a = subject_dict.register(cur, host, '예약', allow_embed=False, domain='A')
        b = subject_dict.register(cur, host, '예약', allow_embed=False, domain='B')
        assert a != b
        assert subject_dict.lookup(cur, host, '예약') is None
        assert subject_dict.lookup(cur, host, '예약', 'A')['subject_id'] == a
        assert subject_dict.lookup(cur, host, '예약', 'B')['subject_id'] == b
        orphan = subject_dict.register(cur, host, '새객체', allow_embed=False)
        cur.execute('''select s.domain,d.description,d.maintenance_pending from knowledge.subject s
            join knowledge.domain_type d using(host_id,domain) where s.subject_id=%s''', (orphan,))
        assert cur.fetchone() == ('subject:새객체', '', True)


def test_domain_merge_receipt_and_undo(dsn, host):
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        for d in ('A', 'B'):
            domain_router.ensure(cur, host, d, '')
        mid = domain_router.merge(cur, host, 'A', 'B', actor='luna-auto',
                                  reason={'same': True}, evidence=[{'record': 'test'}])
        assert domain_router.load(cur, host)['A']['merged_into'] == 'B'
        domain_router.undo_merge(cur, host, mid, 'different domains')
        assert domain_router.load(cur, host)['A']['merged_into'] is None


def test_cross_domain_leaf_allowed_cross_host_rejected(dsn, host):
    from test_subject_dict import absorb, body_of
    absorb(dsn, body_of(host, '예약은 가능하다', '예약'))
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute('select id::text,revision from knowledge.fragment where host_id=%s limit 1', (host,))
        fid, revision = cur.fetchone()
        other = subject_dict.register(cur, host, '예약', allow_embed=False, domain='other-domain')
        cur.execute('''insert into knowledge.fragment_leaf(fragment_id,revision,ord,role,text,subject_id,polarity)
            values(%s,%s,999,'then','참조',%s,'pos')''', (fid, revision, other))
        h2 = str(uuid4())
        cur.execute('insert into knowledge.host(host_id,name,repo_locator) values(%s,%s,%s)', (h2, h2, 'local'))
        foreign = subject_dict.register(cur, h2, '예약', allow_embed=False, domain='other-domain')
    with pytest.raises(pg.driver.Error, match='host'):
        with pg.connect(dsn) as conn, conn.cursor() as cur:
            cur.execute('''insert into knowledge.fragment_leaf(fragment_id,revision,ord,role,text,subject_id,polarity)
                values(%s,%s,1000,'then','금지',%s,'pos')''', (fid, revision, foreign))


def test_domain_merge_receipt_immutable_and_stale_undo_rejected(dsn, host):
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        for domain in ('A', 'B'):
            domain_router.ensure(cur, host, domain, '')
        mid = domain_router.merge(cur, host, 'A', 'B')
    with pytest.raises(pg.driver.Error, match='immutable'):
        with pg.connect(dsn) as conn, conn.cursor() as cur:
            cur.execute("update knowledge.domain_merge set reason='{}' where merge_id=%s", (mid,))
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("update knowledge.domain_type set description='changed' where host_id=%s and domain='A'", (host,))
    with pytest.raises(pg.driver.Error, match='changed after merge'):
        with pg.connect(dsn) as conn, conn.cursor() as cur:
            domain_router.undo_merge(cur, host, mid, 'stale snapshot')


def test_backfill_writer_uses_parent_domain_and_resolver_does_not_guess(dsn, host):
    import backfill_structure
    text = '예약은 가능하다 AND 결제는 필요하다'
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        domain_router.ensure(cur, host, 'A', '')
        cur.execute('''insert into knowledge.fragment(host_id,domain,alias,seq,text,kind,source)
            values(%s,'A','A:1',1,%s,'fact',%s)''',
            (host, text, json.dumps({'evidence_refs': [{'type': 'observed_output', 'locator': 'test/backfill', 'quote': text}]})))
        assert backfill_structure.apply(cur, host, backfill_structure.plan(cur, host)) == 1
        cur.execute('''select distinct s.domain from knowledge.fragment f
            join knowledge.subject s on s.subject_id=f.subject_id where f.host_id=%s''', (host,))
        assert cur.fetchall() == [('A',)]
        cur.execute('''select s.domain,s.name from knowledge.fragment_leaf l
            join knowledge.fragment f on f.id=l.fragment_id join knowledge.subject s on s.subject_id=l.subject_id
            where f.host_id=%s order by l.ord''', (host,))
        assert cur.fetchall() == [('A', '예약'), ('A', '결제')]
        assert backfill_structure.apply(cur, host, backfill_structure.plan(cur, host)) == 0
        subject_dict.register(cur, host, '예약', domain='B', allow_embed=False)
    resolve = subject_dict.resolver(pg.connect, dsn, host)
    assert resolve('예약') == ('예약', 'new_unchecked')


def test_automatic_subject_receipt_requires_evidence(dsn, host):
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        a = subject_dict.register(cur, host, 'A', allow_embed=False, domain='D')
        b = subject_dict.register(cur, host, 'B', allow_embed=False, domain='D')
        cur.execute('''insert into knowledge.subject_merge(host_id,from_subject,into_subject,shown,approved_quote,
            actor,reason,evidence) values(%s,%s,%s,'{}','automatic','luna-auto',%s,%s) returning merge_id''',
            (host, a, b, json.dumps({'same': True}), json.dumps([{'record': 'test'}])))
        assert cur.fetchone()
    with pytest.raises(pg.driver.Error, match='evidence'):
        with pg.connect(dsn) as conn, conn.cursor() as cur:
            cur.execute('''insert into knowledge.subject_merge(host_id,from_subject,into_subject,shown,approved_quote,
                actor,reason) values(%s,%s,%s,'{}','automatic','luna-auto','{"same":true}')''', (host, a, b))
