"""Real pre-0019 DB → split, immutable receipts, then legacy merge undo."""
import json
from uuid import uuid4
from urllib.parse import urlsplit, urlunsplit
import pytest
import store_pg as pg
import migrate_domain_subject as migration
import subject_merge
from test_store_pg import SQL, judgement


@pytest.fixture
def legacy_dsn(dsn):
    name = 'g16_seed_' + uuid4().hex
    admin = pg.driver.connect(dsn)
    admin.autocommit = True
    try:
        with admin.cursor() as cur:
            cur.execute('create database ' + name)
        parts = urlsplit(dsn)
        target = urlunsplit(parts._replace(path='/' + name))
        with pg.driver.connect(target) as conn:
            conn.autocommit = True
            with conn.cursor() as cur:
                cur.execute('create schema extensions; create extension vector with schema extensions; create extension pg_trgm with schema extensions')
                for sql in sorted(SQL.parent.glob('*.sql')):
                    if sql.name[:4].isdigit() and int(sql.name[:4]) < 19 and not sql.name.endswith('_apply_form.sql'):
                        cur.execute(sql.read_text())
        yield target
    finally:
        with admin.cursor() as cur:
            cur.execute('drop database if exists ' + name + ' with (force)')
        admin.close()


def seed(dsn):
    host = 'synthetic-' + uuid4().hex
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute('insert into knowledge.host(host_id,name,repo_locator) values(%s,%s,%s)', (host, host, 'local'))
        ids = {}
        for name in ('rep', 'leaf', 'old', 'orphan'):
            cur.execute('insert into knowledge.subject(host_id,name) values(%s,%s) returning subject_id::text', (host, name))
            ids[name] = cur.fetchone()[0]
            cur.execute('insert into knowledge.subject_alias(host_id,alias,subject_id) values(%s,%s,%s)', (host, name, ids[name]))
        fragments = []
        for domain in ('A', 'B'):
            cur.execute('insert into knowledge.domain_type(host_id,domain) values(%s,%s)', (host, domain))
            text = 'old는 leaf를 참조한다'
            source = {'evidence_refs': [{'type': 'observed_output', 'locator': 'test/seed', 'quote': text}]}
            cur.execute('''insert into knowledge.fragment(host_id,domain,alias,seq,text,kind,source,subject_id,form)
                values(%s,%s,%s,1,%s,'fact',%s,%s,%s) returning id::text''',
                (host, domain, domain + ':1', text, json.dumps(source), ids['old'],
                 json.dumps({'kind': 'plain', 'then': [text]})))
            fid = cur.fetchone()[0]
            fragments.append(fid)
            for ordinal, sid in enumerate((ids['old'], ids['leaf'])):
                cur.execute('''insert into knowledge.fragment_leaf(fragment_id,revision,ord,role,text,subject_id,polarity)
                    values(%s,1,%s,'then',%s,%s,'pos')''', (fid, ordinal, text, sid))
    entry = pg.register(dsn, judgement(host))
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute('''insert into knowledge.confirmation_queue(entry_id,fact_index,rule_id,reason)
            values(%s,0,'alias_conflict',%s) returning confirmation_id''',
            (entry['entry_id'], json.dumps({'subject_id': ids['old'], 'other_id': ids['rep']})))
        qid = cur.fetchone()[0]
        cur.execute('''insert into knowledge.subject_merge(host_id,from_subject,into_subject,confirmation_id,shown,approved_quote)
            values(%s,%s,%s,%s,'{}','seed approved') returning merge_id::text''', (host, ids['old'], ids['rep'], qid))
        mid = cur.fetchone()[0]
        items = [('subject_alias', {'alias': 'old', 'merged_by_before': None}, ids['old'],
                  {'kind': 'spelling', 'source_fragment_id': None, 'source_revision': None}),
                 ('subject', {'subject_id': ids['old']}, None, {})]
        for fid in fragments:
            items += [('fragment', {'id': fid}, ids['old'], {'revision': 1, 'structured': True}),
                      ('fragment_leaf', {'fragment_id': fid, 'revision': 1, 'ord': 0}, ids['old'], {})]
        for seq, (tbl, key, old, guard) in enumerate(items):
            cur.execute('insert into knowledge.subject_merge_item values(%s,%s,%s,%s,%s,%s,%s)',
                        (mid, seq, tbl, json.dumps(key), old, ids['rep'], json.dumps(guard)))
        cur.execute("select set_config('knowledge.merge_id',%s,true)", (mid,))
        cur.execute('update knowledge.subject_alias set subject_id=%s,merged_by=%s where subject_id=%s', (ids['rep'], mid, ids['old']))
        cur.execute('update knowledge.subject set merged_into=%s where subject_id=%s', (ids['rep'], ids['old']))
        cur.execute('update knowledge.fragment set subject_id=%s where subject_id=%s', (ids['rep'], ids['old']))
        cur.execute('update knowledge.fragment_leaf set subject_id=%s where subject_id=%s', (ids['rep'], ids['old']))
        cur.execute("update knowledge.subject_merge set state='done',generation_after=1 where merge_id=%s", (mid,))
        cur.execute('insert into knowledge.subject_generation values(%s,1)', (host,))
    return host, ids, fragments, mid


def test_split_undo_refuses_changed_revision_atomically(legacy_dsn):
    host, ids, fragments, mid = seed(legacy_dsn)
    migration.migrate(legacy_dsn, True)
    with pg.connect(legacy_dsn) as conn, conn.cursor() as cur:
        cur.execute((SQL.parent / '0020_partition_actor.sql').read_text())
    with pg.connect(legacy_dsn) as conn, conn.cursor() as cur:
        cur.execute('update knowledge.fragment set revision=revision+1 where id=%s', (fragments[1],))
    with pytest.raises(ValueError, match='changed since'):
        subject_merge.undo_merge(legacy_dsn, host, mid, 'must fail atomically')
    with pg.connect(legacy_dsn) as conn, conn.cursor() as cur:
        cur.execute('select state from knowledge.subject_merge where merge_id=%s', (mid,))
        assert cur.fetchone()[0] == 'done'
        cur.execute("select count(*) from knowledge.subject where name='old' and merged_into is not null")
        assert cur.fetchone()[0] == 2


def test_split_repoint_log_and_legacy_undo(legacy_dsn):
    dsn = legacy_dsn
    host, ids, fragments, mid = seed(dsn)
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        before = migration.hashes(cur)
        cur.execute('select to_jsonb(i) from knowledge.subject_merge_item i order by seq')
        receipts = cur.fetchall()
    dry = migration.migrate(dsn)
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("select to_regclass('knowledge.g16_subject_map')")
        assert cur.fetchone()[0] is None
        assert migration.hashes(cur) == before
    applied = migration.migrate(dsn, True)
    assert applied['report'] == dry['report']
    assert migration.migrate(dsn, True)['already_applied']
    splits = applied['report']['splits']
    for rule in 'abc':
        assert splits[rule] == {'assigned': 1, 'subjects': 1, 'extra_rows': 1}
    assert splits['d'] == {'assigned': 1, 'subjects': 0, 'extra_rows': 0}
    assert applied['report']['created_domains'] == [{'host_id': host, 'domain': 'subject:orphan', 'rule': 'd'}]
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute('''select f.domain,s.domain,l.ord,ls.domain from knowledge.fragment f
            join knowledge.subject s on s.subject_id=f.subject_id
            join knowledge.fragment_leaf l on l.fragment_id=f.id
            join knowledge.subject ls on ls.subject_id=l.subject_id order by f.domain,l.ord''')
        assert cur.fetchall() == [('A','A',0,'A'), ('A','A',1,'A'), ('B','B',0,'B'), ('B','B',1,'B')]
        cur.execute('select tbl,count(*) from knowledge.g16_move group by tbl order by tbl')
        assert cur.fetchall() == [('fragment', 1), ('fragment_leaf', 2)]
        assert migration.hashes(cur) == before
        cur.execute('select to_jsonb(i) from knowledge.subject_merge_item i order by seq')
        assert cur.fetchall() == receipts
    # No receipt can be rewritten, and merely naming a merge cannot authorize a move.
    with pytest.raises(pg.driver.Error):
        with pg.connect(dsn) as conn, conn.cursor() as cur:
            cur.execute("update knowledge.g16_merge_item set guard='{}' where merge_id=%s", (mid,))
    with pytest.raises(pg.driver.Error, match='revision must advance'):
        with pg.connect(dsn) as conn, conn.cursor() as cur:
            cur.execute("select set_config('knowledge.merge_id',%s,true)", (mid,))
            cur.execute('''update knowledge.fragment f set subject_id=s.subject_id
                from knowledge.subject s where f.id=%s and s.host_id=f.host_id
                and s.domain=f.domain and s.name='old' ''', (fragments[1],))
    # Current actor undo requires the complete current schema, after testing 0019 migration in isolation.
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute((SQL.parent / '0020_partition_actor.sql').read_text())
    result = subject_merge.undo_merge(dsn, host, mid, 'synthetic split undo')
    assert result['undone'] and result['fragments_back'] == 2
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute('''select f.domain,s.domain,s.name from knowledge.fragment f
            join knowledge.subject s on s.subject_id=f.subject_id order by f.domain''')
        assert cur.fetchall() == [('A','A','old'), ('B','B','old')]
        cur.execute("select domain,merged_into from knowledge.subject where name='old' order by domain")
        assert cur.fetchall() == [('A', None), ('B', None)]
        cur.execute("select a.domain,s.name from knowledge.subject_alias a join knowledge.subject s using(subject_id) where alias='old' order by a.domain")
        assert cur.fetchall() == [('A','old'), ('B','old')]
        assert migration.hashes(cur) == before
