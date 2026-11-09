"""One explicit HOST recovery of the same D operation, only READY/zero-send/zero-effect.
Old permits are historical evidence, not revived authority. Same-UID HOST is trusted.
This module never invokes models, callbacks, transport, PG writes, or grant signing.
"""
import copy
from contextlib import nullcontext
from decimal import Decimal
import hmac
import source_role_contract as rc
import math
from pathlib import Path

import durable_role_review as durable
from task314_evidence import OPERATION, file_sha
from task314_execution import EXECUTION_DIRECTORY
from writer_worker import digest

E = Path('.local/g16-p6-minlive/unit1-local-operator-01/task306-actual-coverage-01')
ZERO = {'sdk': 0, 'jev_http': 0, 'logical': 0, 'embedding_post': 0, 'embedding_inputs': 0}


def require(value, why):
    if not value:
        raise ValueError('NOT_SENT ready recovery: ' + why)


def read(path):
    return rc.strict_json(Path(path).read_text())


def inspect_ready(store, root, prestate, *, db=None):
    """Authenticate one existing unspent phase-0 journal and immutable no-send DATA.

    Caller independently restores the old dump and compares current PG to prestate.
    No recovery is inferred from an error message or accounting counter alone.
    """
    root = Path(root).resolve()
    live = root / E / 'task314/live01'
    prior = root / E / 'task313'
    packet = root / E / 'task314/bound09/packet.json'
    directory = root / EXECUTION_DIRECTORY
    require(directory.is_dir(), 'original fixed journal missing')
    files = {name: live / name for name in (
        'accounting.json', 'trial-paid.jsonl', 'native-terminal-count.json',
        'lh-g16-task314-bound-cleanup.json', 'committed-final.dump')}
    require(all(p.is_file() and not p.is_symlink() for p in files.values()), 'original evidence missing/symlink')
    accounting = read(files['accounting.json'])
    counters = accounting.get('new_attempts_SDK_HTTP_logical_embedding')
    require(counters == ZERO and all(type(v) is int for v in counters.values()), 'any dispatched attempt/unknown counter')
    require(accounting.get('actual_frontier') == accounting.get('old_frontier') == 4207, 'financial frontier changed')
    require(accounting.get('new_frontier_rows') == 0 and accounting.get('new_UNKNOWN') == 0 and accounting.get('old_UNKNOWN') == 1, 'reservation/UNKNOWN changed')
    require(Decimal(accounting['new_cash_observed_known']) == 0, 'new observed cash')
    require(accounting.get('canonical_total_rows') == accounting.get('canonical_active_rows') == 21 and accounting.get('new_canonical_ids') == [], 'business effect observed')
    require(files['trial-paid.jsonl'].read_bytes() == (prior / 'trial-paid.jsonl').read_bytes(), 'ledger bytes changed')
    terminal = read(files['native-terminal-count.json'])
    require(terminal.get('count') == 0 and terminal.get('all_cleanup_confirmed_no_live_proc') is True, 'native child not terminal')
    cleanup = read(files['lh-g16-task314-bound-cleanup.json'])
    require(cleanup.get('container_absent') is True and cleanup.get('all_owned_tasks_closed') is True, 'owned PG/task cleanup absent')
    require(not list(directory.glob('*-edge.json')), 'effect edge exists')
    with (store.connect() if db is None else nullcontext(db)) as conn:
        require(conn.execute("select name from sqlite_master where type='table' and name='pipeline'").fetchone() is not None, 'bound journal absent')
        old = conn.execute('select spec,mac,status,phase,state,receipt from pipeline where operation=?', (OPERATION,)).fetchone()
        generic = conn.execute('select spec,mac,stage,status,state,receipt from execution where operation=?', (OPERATION,)).fetchone()
        require(old is not None and generic is not None, 'original operation missing')
        spec = rc.strict_json(old[0])
        require(hmac.compare_digest(old[1], store._mac(spec)), 'old pipeline MAC invalid')
        require(generic[0] == old[0] and hmac.compare_digest(generic[1], old[1]), 'shared operation binding drift')
        require(old[2:] == ('ready', 0, prestate, None), 'not untouched ready phase0')
        require(generic[2:] == (0, 'bound-pipeline', prestate, None), 'generic stage consumed or drifted')
        require(spec.get('operation') == OPERATION and spec.get('prestate') == prestate, 'operation/PG prestate changed')
        require(spec.get('packet') == file_sha(packet), 'old packet differs')
        times = [spec.get(k) for k in ('started', 'write_end', 'physical_end')]
        require(all(type(v) in (int, float) and math.isfinite(v) for v in times), 'invalid original lease')
        require(times[0] < times[1] <= times[0] + 900 and times[1] <= times[2] <= times[0] + 3600, 'original lease bounds invalid')
        exists = conn.execute("select name from sqlite_master where type='table' and name='pipeline_recovery'").fetchone()
        require(not exists or conn.execute('select 1 from pipeline_recovery where operation=?', (OPERATION,)).fetchone() is None, 'one recovery already used')
    return {
        'schema': 'Task314-ready-NOT_SENT-recovery/1', 'operation': OPERATION,
        'prestate': prestate, 'old_packet_sha': spec['packet'], 'old_spec_sha': digest(spec),
        'old_lease': {k: spec[k] for k in ('started', 'write_end', 'physical_end')},
        'files': {str(p.relative_to(root)): file_sha(p) for p in files.values()},
        'baseline_ledger_sha': file_sha(prior / 'trial-paid.jsonl'),
        'attempts': copy.deepcopy(ZERO), 'effect_phase': 0, 'max_recoveries': 1,
    }


def rebind_ready(store, root, prestate, expected, new_spec, db):
    """Append immutable old signed rows, then CAS-rebind the SAME primary key once.

    Only called after the actual PipelineAuthority has verified a fresh external HOST
    signature/current packet, current SOURCE evidence and exact current PG prestate.
    Both row updates and the one-recovery tombstone commit in the caller transaction.
    """
    require(db.in_transaction, 'atomic caller transaction required')
    actual = inspect_ready(store, root, prestate, db=db)
    require(actual == expected, 'independently frozen recovery proof differs')
    require(new_spec.get('operation') == OPERATION and new_spec.get('prestate') == prestate, 'new operation/prestate differs')
    old = db.execute('select * from pipeline where operation=?', (OPERATION,)).fetchone()
    generic = db.execute('select * from execution where operation=?', (OPERATION,)).fetchone()
    archive = {'operation': OPERATION, 'old_pipeline': list(old), 'old_execution': list(generic),
               'proof': actual, 'new_spec': copy.deepcopy(new_spec)}
    db.execute('create table if not exists pipeline_recovery (operation text primary key, archive text not null, mac text not null)')
    db.execute('insert into pipeline_recovery values(?,?,?)', (OPERATION, durable.canonical(archive), store._mac(archive)))
    text = durable.canonical(new_spec)
    mac = store._mac(new_spec)
    a = db.execute("update execution set spec=?,mac=? where operation=? and stage=0 and status='bound-pipeline' and state=? and receipt is null", (text, mac, OPERATION, prestate))
    b = db.execute("update pipeline set spec=?,mac=? where operation=? and status='ready' and phase=0 and state=? and receipt is null", (text, mac, OPERATION, prestate))
    require(a.rowcount == b.rowcount == 1, 'same-operation CAS lost')
