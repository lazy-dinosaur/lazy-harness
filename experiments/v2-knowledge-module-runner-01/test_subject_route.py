"""G16 domain-first supersedes host-wide subject-first routing; Korean-view embeddings."""
import digest_driver
import domain_router as dr
import store_pg as pg
from test_store_pg import fixture, host, judgement  # noqa: F401 (fixtures)


def judge(packet):
    return {"answers": fixture(text=packet["state"]["candidate_fact"])["answers"]}


def absorb(dsn, host, text, subject, partition, choose, stored=None, same=None):
    body = judgement(host, text=text)
    body["partition_key"] = partition
    body["facts"][0].update(subject=subject, subject_type='기능', subject_description=subject+' 기능 계약')
    entry = pg.register(dsn, body)
    pg.batch(dsn, 1, {entry["entry_id"]: [fixture(text=text)]}, entry_ids=[entry["entry_id"]])
    pg.complete(dsn, body["work_unit_id"])
    out = digest_driver.run_digestion(dsn, body["work_unit_id"], judge, choose=choose, same=same)
    want = stored or text  # dictionary reuse preserves canonical wording; derived view shows current name
    return out, [r["domain"] for r in pg.rows(dsn, "fragment") if r["host_id"] == host and r["text"] == want][0]


def test_known_subject_cannot_override_domain_routing(dsn, host, monkeypatch):
    # Routing regression owns its candidate fixture; no metadata maintenance ran to seed domain vectors.
    monkeypatch.setattr(dr, 'nearest', lambda cur, host, vector: list(dr.load(cur,host))[:5])
    none = lambda text, options: {k: (1.0 if k=='none' else 0.0) for k in options}
    absorb(dsn, host, "첨부 파일은 30일 보관된다", "첨부 파일", "예약", none)
    absorb(dsn, host, "채팅방 이름은 부서명이다", "채팅방", "채팅", none)
    calls = []

    def to_chat(text, options):
        calls.append(text)
        return {k: (.9 if options[k].startswith("채팅") else .05) for k in options}
    # G16: route domain first; the same spelling in 예약 cannot steal a 채팅 subject.
    out, d = absorb(dsn, host, 'IF 보관 위치가 없다 THEN 첨부 파일 화면은 7일 보관된다',
                    '첨부 파일 화면', '체팅', to_chat)
    assert d == '채팅' and len(calls) == 1, (out, d, calls)
    # an unknown subject still goes to Jev
    out, d = absorb(dsn, host, "알림음은 끄지 않는다", "알림음", "체팅", to_chat)
    assert d == "채팅" and len(calls) == 1, (out, d, calls)  # persisted domain alias


def test_area_reroute_reuses_subjects_created_before_record(dsn, host, monkeypatch):
    import subject_dict as sd
    none=lambda text,options: {'none':1.0}
    absorb(dsn,host,'일정 편집은 날짜를 바꾼다','일정 편집','캘린더',none)
    with pg.connect(dsn) as conn,conn.cursor() as cur:
        existing=sd.lookup(cur,host,'일정 편집','캘린더')
    calls=[]
    def nearest(cur,host,vector,after=None,k=None,domain=None):
        calls.append((after,domain))
        return [{'subject_id':existing['subject_id'],'name':'일정 편집','domain':'캘린더','description':'일정 수정 기능','subject_type':'기능'}]
    monkeypatch.setattr(sd,'nearest',nearest)
    absorb(dsn,host,'일정 수정은 저장한다','일정 수정','캘린더',none,
           stored='일정 수정은 저장한다',same=lambda *args:[.99,.01])
    assert calls and all(after is None and domain=='캘린더' for after,domain in calls)
    rows=[r for r in pg.rows(dsn,'fragment') if r['host_id']==host]
    assert len({r['subject_id'] for r in rows})==1


def test_embedding_input_is_the_korean_view():
    assert pg._embedding_input("fact", "d", [], "IF A가 없다 THEN B는 닫힌다", "plain") == "A가 없으면 B는 닫힌다."
    assert pg._embedding_input("fact", "d", [], "화면은 목록을 보여 준다", "plain") == "화면은 목록을 보여 준다"
    assert pg._embedding_input("fact", "d", ["x"], "IF A가 없다 THEN B는 닫힌다", "ctx-v1").endswith("] A가 없으면 B는 닫힌다.")
