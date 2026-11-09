"""Bounded Q10 historical DATA experiment CLI. Not Task321 execute or a new grant."""
from __future__ import annotations
import argparse
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import urlsplit

from task326_historical_data import (Blocked, HistoricalDataBank, PROFILE, SNAPSHOT,
    SOURCE, body_sha, local_sockets, registered_data_port, require, sha, strict, verify_pins)

ROOT = Path(__file__).resolve().parents[2]
P = Path(__file__).resolve().parent
E = ROOT / '.local/g16-p6-minlive/unit1-local-operator-01/task306-actual-coverage-01'
ACTUAL = E / 'task321-16'
RUN = ACTUAL / 'execute-once'
LATEST = E / 'task322-reserved-cleanup-01/synthetic-preflight'
CHANGED_CONTROL = {str(E.relative_to(ROOT) / n) for n in ('task321_control.py','task321_execute_preflight.py')}
CHANGED_CONTROL.update(str(P.relative_to(ROOT) / n) for n in ('task321_readonly_runtime.py','task321_readonly_closeout.py',
    'test_task321_readonly_runtime_offline.py','test_task321_readonly_closeout_offline.py'))
PACKET = 'af8bf3135485cb277e23d879126301349860d21179be83be84293ff34bfa8a18'
RECEIPTS = 'e6881b3d89cbb9e9d507348dcca4de6fc1a7bdf7c54ae99ecf849e9d4fdf70e0'


def put(out, name, value):
    with (Path(out) / name).open('x') as f:
        json.dump(value, f, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
        f.write('\n')


def fingerprints(directory):
    return {str(p.relative_to(directory)):sha(p) for p in sorted(Path(directory).rglob('*')) if p.is_file()}


def compatible_sources():
    require(sha(ACTUAL/'packet.json') == PACKET, 'original-packet-sha')
    packet = strict(ACTUAL/'packet.json')
    for name, expected in packet['manifests'].items():
        require(sha(ACTUAL/name) == expected, 'original-manifest-sha', file=name)
    old = strict(ACTUAL/'source-manifest.json')['code_pins']
    current = strict(LATEST/'source-manifest.json')['code_pins']
    require(len(old) == len(current) == 888 and set(old) == set(current), 'source-set-drift')
    changed = {p for p in old if old[p] != current[p]}
    require(changed == CHANGED_CONTROL, 'query-core-compatibility', changed=sorted(changed))
    verify_pins(ROOT, current)
    data = strict(ACTUAL/'data-manifest.json')['data_pins']
    verify_pins(ROOT, data)
    return {'original_packet_sha256':PACKET,'original_source_manifest_sha256':sha(ACTUAL/'source-manifest.json'),
            'current_source_manifest_sha256':sha(LATEST/'source-manifest.json'),
            'current_code_pin_count':len(current),'original_data_pin_count':len(data),
            'control_only_differences':sorted(changed),'query_core_unchanged':True,
            'runtime_and_dataset_origins_verified':True}


def receipt_hashes():
    values = {f'Q{i}-{kind}.json':sha(RUN/f'Q{i}-{kind}.json') for i in range(1,10) for kind in ('public','registered')}
    digest = hashlib.sha256(json.dumps(values, sort_keys=True, separators=(',',':')).encode()).hexdigest()
    require(digest == RECEIPTS, 'original-eighteen-receipts')
    require(not (RUN/'Q10-public.json').exists() and not (RUN/'Q10-registered.json').exists(), 'original-q10-files-present')
    return values


def verify_corpus(rows, digest):
    value = digest(rows)
    require(len(rows) == 44 and value == SNAPSHOT, 'corpus-snapshot-drift')
    return value


def experiment_pins():
    return {str(p.relative_to(ROOT)):sha(p) for p in (
        P/'task326_historical_data.py',P/'task326_reconstruct.py',P/'task326_child_guard.cjs',
        P/'task326-sandbox/sitecustomize.py',P/'test_task326_historical_data_offline.py',P/'task326_validation.py')}


def context_cache_origins(dsn, g):
    """Exact current22 ctx-v2 cache dependencies of the UNCHANGED backfill owner.

    No ranking/search or text normalization here: existing identities and
    _embedding_input construct precisely the inputs store_pg.backfill_embeddings
    will require. This is local saved passage DATA, never encoder permission.
    Only opaque cache keys, not canonical UUIDs or gold, enter the child guard.
    """
    from derived_view import identities
    from embedding_cache import VectorCache, key
    rows = [f for f in g.x.pg.rows(dsn,'fragment') if f['active'] and f['host_id']==g.b.HOST]
    require(len(rows)==22,'current-context-pool')
    with g.x.pg.connect(dsn) as conn,conn.cursor() as cur:
        identity = identities(cur,[str(f['id']) for f in rows])
    cache=VectorCache(RUN/'cache');origins=[]
    for f in rows:
        area,subject,parent=identity.get(str(f['id']),(f['domain'],None,None))
        text=g.x.pg._embedding_input(f['kind'],area,[],f['text'],'ctx-v2',subject,parent)
        ident=key(g.x.embed.MODEL_ID,'passage',text)
        vector=cache.get(g.x.embed.MODEL_ID,'passage',text)
        require(vector is not None and len(vector)==1024 and any(vector),'context-vector-cache-miss',key=ident)
        origins.append({'key':ident,'role':'passage','model':g.x.embed.MODEL_ID,'dimension':1024,
                        'original_file_sha256':sha(RUN/'cache'/(ident+'.json'))})
    return {v['key'] for v in origins}, origins


def run(out):
    out = Path(out).resolve()
    require(out.parent == E and out.name.startswith('task326-historical-q10-'), 'exclusive-experiment-output')
    out.mkdir(mode=0o700, exist_ok=False)
    start = time.monotonic()
    before = fingerprints(ACTUAL)
    put(out,'actual16-before.json',before)
    sys.path.insert(0,str(E))
    import task321_control as c
    import subject_contract
    import runner
    from writer_worker import digest
    from jev_protocol import validate
    host, g = c.host, c.host.g
    originals = {m:getattr(m,'OUT') for m in (g.x,g.b,g.c,g.t,g.c.dev,g.c.sdk,g.c.t) if hasattr(m,'OUT')}
    ports = (g.x.embed.BROKER,g.x.embed.BROKER_MODEL,g.x.embed.BROKER_DIMENSION,g.c.t.subprocess)
    manifests = {m:json.dumps(getattr(m,'M',None),sort_keys=True,default=str) for m in (g.x,g.b)}
    private_before = c.private_fingerprint()
    ledger_before = sha(RUN/'trial-paid.jsonl')
    accounting_before = strict(RUN/'accounting.json')
    row = strict(c.LIVE/'terminal.json')
    lint_before = runner.lint_fact(row['fact'])
    handlers = {s:signal.getsignal(s) for s in (signal.SIGALRM,signal.SIGTERM)}
    bank = None; error = None; result = None; tables_before = tables_after = None; old = None
    experimental_before = experiment_pins()
    active = None
    previous_timer = signal.getitimer(signal.ITIMER_REAL)
    def expire(*_):
        raise Blocked('local-runtime-deadline')
    signal.signal(signal.SIGALRM,expire);signal.setitimer(signal.ITIMER_REAL,240)
    try:
        sources = compatible_sources(); put(out,'source-compatibility.json',sources)
        receipt_hashes()
        require(accounting_before['frontier'] == 4673 and accounting_before['cumulative'] ==
                {'sdk':0,'jev_http':231,'logical':505,'embedding_post':2,'embedding_inputs':7}
                and accounting_before['liability_including_uncertainty'] == '0.226389448'
                and accounting_before['scope_terminal_HOLD'] is True and not accounting_before['new_UNKNOWN'], 'financial-frontier-drift')
        # Production consumed gate is exercised as-is, NEVER replaced or bypassed.
        try:
            c.deny_consumed_read()
        except ValueError as exc:
            require('LIVE-NOT-READY' in str(exc), 'wrong-consumed-denial')
        else:
            raise Blocked('production-consumed-gate-accepted')
        old = c.authenticate_old()  # one genuine, fresh authenticated 10297 traversal
        put(out,'old-pin-proof.json',{'authenticated_pin_count':10297,'production_consumed_gate':'DENIED',
                                    'journal_authenticated':True,'new_authority':False})
        # Only question/id go to DATA broker and original tool; grade is read AFTER result.
        query = next(q for q in strict(E/'preregister.json')['queries'] if q['id'] == 'Q10')
        selected = {'id':query['id'],'query':query['query']}
        limits = {k:v for k,v in c.readonly.READ_CAPS.items() if k != 'total_usd'}
        require(g.x.c.digest({**strict(E/'preregister.json'),'new_caps':limits}) == SOURCE, 'source-binding-origin')
        require(Path(g.b.ledger_digest.__code__.co_filename).resolve() == P/'scale-04/safety.py', 'ledger-digest-owner')
        bank = HistoricalDataBank(RUN,c.LIVE,selected['query'],g.b.ledger_digest,g.c.t.partitions,
                                  lambda value,body:validate(value,body,g.op.JEV_RESPONSE_OBSERVATION))
        bank.vector_model = g.x.embed.MODEL_ID
        bank.allowed_vectors = {selected['query'],row['unit']['content']}
        put(out,'historical-inventory.json',bank.manifest())
        shutil.copytree(RUN/'cache',out/'cache')
        with ExitStack() as stack:
            # Existing owned image, --pull=never; no home/settings/mounts or new data.
            dsn,cid = stack.enter_context(host.owned_pg(out,dump=RUN/'committed-final.dump',readonly=False,role='recheck'))
            try:
                tables_before = verify_corpus(host.snapshot(dsn), digest)
                with g.x.pg.connect(dsn) as conn,conn.cursor() as cur:
                    cur.execute('select count(*) from knowledge.fragment where active');active = cur.fetchone()[0]
                require(active == 22,'active-corpus-drift')
                context_keys, context_origins = context_cache_origins(dsn,g)
                put(out,'context-cache-origins.json',context_origins)
                for mod in originals:
                    stack.enter_context(patch.object(mod,'OUT',out))
                for attr in ('BROKER','BROKER_MODEL','BROKER_DIMENSION'):
                    stack.enter_context(patch.object(g.x.embed,attr,getattr(g.x.embed,attr)))
                g.x.embed.configure_broker(bank.encode,model_id=g.x.embed.MODEL_ID,dimension=1024)
                with subject_contract.unit_first_metadata():
                    # Existing independent full SOURCE/sourcekind/model1024/sameID owner.
                    # This SimpleNamespace is local lifecycle checking, NOT ReadOnlyApproval.
                    data_check = lambda: require(not bank.failure,'terminal-data-HOLD')
                    scope = SimpleNamespace(final_read_check=data_check,physical_end=time.time()+180)
                    host.independent_restore(out,dsn,cid,row,scope,bank,reuse_query_cache=True)
                    auth = strict(E/'task313/control.json')['auth']
                    pg_port = urlsplit(dsn).port
                    with local_sockets(lambda:{('127.0.0.1',pg_port)}), registered_data_port(g.c.t,out,auth,pg_port,vector_source=RUN/'cache',passage_keys=context_keys):
                        g.c.t.registered(dsn,bank,auth,[selected])
                    require(not bank.failure,'terminal-data-HOLD')
                require(not list(out.glob('denied-egress.*')), 'child-egress-or-encoder-denied')
                registered = strict(out/'Q10-registered.json'); public = strict(out/'Q10-public.json')
                expected_args = {'question':selected['query'],'queries':[selected['query']],'answer_evidence':True}
                require(registered['args'] == expected_args and registered['result'].get('isError') is not True, 'registered-result-contract')
                embedded = json.loads(next(v['text'] for v in registered['result']['content'] if v['type'] == 'text'))
                require(embedded == public and public['answer_evidence']['answer_text_generated'] is False,'public-embedded-equality')
                result = {'status':public['answer_evidence']['status'],'actual_args':registered['args'],
                          'public_sha256':sha(out/'Q10-public.json'),'registered_sha256':sha(out/'Q10-registered.json')}
            finally:
                tables_after = digest(host.snapshot(dsn))
                put(out,'row-equality.json',{'before':tables_before,'after':tables_after,'all44_equal':tables_before == tables_after,
                                           'active':active if tables_before else None,'uuid_filter':False})
                require(tables_after == tables_before,'reconstruction-mutated-corpus')
        require(len(bank.used) > 0,'no-historical-observations-used')
    except BaseException as exc:
        error = {'type':type(exc).__name__,'message':str(exc)[:2000]}
        if isinstance(exc,Blocked):error.update(code=exc.code,details=exc.details)
    finally:
        signal.setitimer(signal.ITIMER_REAL,*previous_timer)
        for sig,handler in handlers.items():signal.signal(sig,handler)
        after = fingerprints(ACTUAL); put(out,'actual16-after.json',after)
        cleanup = [strict(p) for p in sorted(out.glob('*-cleanup.json'))]
        resets = {'actual16_all_files_equal':before == after,'private_journal_keys_edges_equal':private_before == c.private_fingerprint(),
                  'ledger_raw_equal':ledger_before == sha(RUN/'trial-paid.jsonl'),
                  'accounting_equal':accounting_before == strict(RUN/'accounting.json'),
                  'ports_reset':ports == (g.x.embed.BROKER,g.x.embed.BROKER_MODEL,g.x.embed.BROKER_DIMENSION,g.c.t.subprocess),
                  'OUT_reset':all(getattr(m,'OUT') == v for m,v in originals.items()),
                  'M_reset':all(json.dumps(getattr(m,'M',None),sort_keys=True,default=str) == v for m,v in manifests.items()),
                  'strict_default_reset':runner.lint_fact(row['fact']) == lint_before,
                  'signals_reset':all(signal.getsignal(s) == v for s,v in handlers.items())}
        if not all(resets.values()):error = {'type':'InvariantFailure','message':json.dumps(resets)}
        if (out/'relay.json').exists():
            relay = strict(out/'relay.json')
            if not relay['server_closed']:error = {'type':'CleanupFailure','message':'relay not closed'}
            # Original relay writes recorded_response_reuse=0 as a live-run default.
            # It is NOT reconstruction provenance; this separate manifest is authoritative.
        for path in sorted(out.glob('historical-vector-used-*.jsonl')):
            if bank:
                bank.vectors.extend(json.loads(line) for line in path.read_text().splitlines())
        if bank and bank.failure:
            failure=bank.failure
            error={'type':type(failure).__name__,'message':str(failure)}
            if isinstance(failure,Blocked):error.update(code=failure.code,details=failure.details)
        denied=[]
        for path in sorted(out.glob('denied-egress.*')):
            denied.extend(json.loads(line) for line in path.read_text().splitlines())
        if denied:error={'type':'Blocked','code':'child-data-or-egress-denial','details':denied}
        if experimental_before != experiment_pins():error = {'type':'SourceDrift','message':'experimental code changed during run'}
        if result is not None:
            expected = next(q['expected'] for q in strict(E/'preregister.json')['queries'] if q['id'] == 'Q10')
            result['post_result_grade_only'] = {'expected':expected,'matches':result['status'] == expected}
        if error and 'code' not in error:
            error['code']='registered-owner-error'
            if (out/'registered.stderr').exists():error['registered_stderr_sha256']=sha(out/'registered.stderr')
        manifest = bank.manifest() if bank else {'profile':PROFILE,'used':[],'unused':[],'external_calls':0,'new_cost':'0'}
        manifest.update(status='BLOCKED' if error else 'RECONSTRUCTED',error=error,result=result,
            original10_complete=False,original_consumed_run_success=False,real_authority_issued=False,
            acceptance=False,financial_frontier_unchanged=accounting_before,immutable_checks=resets,
            experimental_code_pins=experimental_before,
            context_cache_origin_sha256=sha(out/'context-cache-origins.json') if (out/'context-cache-origins.json').exists() else None,
            actual16_file_count=len(before),actual16_before_sha256=sha(out/'actual16-before.json'),
            actual16_after_sha256=sha(out/'actual16-after.json'),old10297_authenticated=old is not None,
            corpus_before=tables_before,corpus_after=tables_after,cleanup=cleanup,
            elapsed_seconds=round(time.monotonic()-start,6),
            aggregate='9 historical original outputs + separate reconstruction; Q1/Q3 remain UNMET',
            relay_provenance_caveat='Unchanged task302 relay recorded_response_reuse=0 is not applicable to DATA reconstruction; exact used origins are in this manifest.')
        put(out,'reconstruction-manifest.json',manifest)
    print(json.dumps({'status':manifest['status'],'profile':PROFILE,'manifest':str(out/'reconstruction-manifest.json'),
                      'sha256':sha(out/'reconstruction-manifest.json'),'used':len(manifest['used']),'error':error,
                      'result':result},ensure_ascii=False))
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=E/'task326-historical-q10-01')
    args = parser.parse_args()
    return 0 if run(args.output)['status'] == 'RECONSTRUCTED' else 2


if __name__ == '__main__':
    sys.exit(main())
