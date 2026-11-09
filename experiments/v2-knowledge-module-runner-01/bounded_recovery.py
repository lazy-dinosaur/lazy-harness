"""Explicit HOST startup recovery permissions; never model/source/JSON authority.

Only Task313's three exceptions. Ordinary role/canonical WRITE validation is untouched.
Reservations are durable BEFORE native dispatch, including UNKNOWN; no refund API.
"""
import copy
from dataclasses import dataclass
import json
import os
import sqlite3
import time
from contextlib import closing
from durable_role_review import safe_path

_ROLES = {'A': 'write', 'C': 'source-owner-hypothesis-review',
          'D': 'normal-source-fidelity-review'}
_TOKEN = object()

@dataclass(frozen=True)
class RecoverySpec:
    case: str
    host: str
    parent: str
    source_sha: str
    input_sha: str
    role: str
    used: int
    reason: str
    evidence_sha: str

    def check(self):
        if (self.case not in _ROLES or self.role != _ROLES[self.case]
                or not all(isinstance(v, str) and v for v in
                           (self.host, self.parent, self.source_sha, self.input_sha,
                            self.reason, self.evidence_sha))
                or type(self.used) is not int or self.used < 0
                or (self.case == 'A' and self.used != 2)):
            raise ValueError('case/role/frozen recovery specification invalid')

class HostRecoveryAuthority:
    """Live caller capability, provisioned only by explicit trusted HOST startup."""
    def __init__(self, specs, eligibility):
        if not callable(eligibility):raise ValueError('HOST eligibility verifier required')
        self.specs = tuple(specs)
        for spec in self.specs:
            if type(spec) is not RecoverySpec:raise ValueError('untrusted recovery flags')
            spec.check()
        if len({s.case for s in self.specs}) != len(self.specs):raise ValueError('duplicate grant')
        self.eligibility = eligibility
        self._token = _TOKEN

class RecoveryJournal:
    def __init__(self, directory):
        self.directory = safe_path(directory, True)
        self.path = self.directory / 'recovery.sqlite'
        safe_path(self.path, True)

    @classmethod
    def provision(cls, directory, authority, deadline):
        if type(authority) is not HostRecoveryAuthority or authority._token is not _TOKEN:
            raise ValueError('explicit live HOST recovery capability required')
        if not time.time() < deadline <= time.time() + 3600:
            raise ValueError('finite single recovery window required')
        directory = safe_path(directory, True)
        path = directory / 'recovery.sqlite'
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        os.close(fd)
        with closing(sqlite3.connect(path)) as db, db:
            db.execute('pragma synchronous=FULL')
            db.execute('create table grants (case_id text primary key, spec text not null, expires real not null)')
            db.execute('create table attempts (case_id text primary key, spec text not null, state text not null, detail text not null, at real not null)')
            for spec in authority.specs:
                # Eligibility cannot come from serialized SDK/source success flags.
                if authority.eligibility(spec) is not True:
                    raise ValueError('current HOST evidence eligibility failed')
                db.execute('insert into grants values(?,?,?)',
                           (spec.case, cls._json(vars(spec)), deadline))
        return cls(directory)

    @staticmethod
    def _json(value):return json.dumps(value, ensure_ascii=False, sort_keys=True)

    def reserve(self, authority, spec, *, case, host, parent, source_sha, input_sha, role, used):
        if (type(authority) is not HostRecoveryAuthority or authority._token is not _TOKEN
                or type(spec) is not RecoverySpec or spec not in authority.specs):
            raise ValueError('untrusted grant/flags forbidden')
        spec.check()
        actual = (case, host, parent, source_sha, input_sha, role, used)
        expected = (spec.case, spec.host, spec.parent, spec.source_sha, spec.input_sha, spec.role, spec.used)
        if actual != expected or authority.eligibility(spec) is not True:
            raise ValueError('wrong case/role/source/parent/input/count or conflicting old negative')
        with closing(sqlite3.connect(safe_path(self.path, True))) as db, db:
            db.execute('pragma synchronous=FULL')
            db.execute('begin immediate')
            row = db.execute('select spec,expires from grants where case_id=?', (case,)).fetchone()
            if not row or row[0] != self._json(vars(spec)) or row[1] <= time.time():
                raise ValueError('missing/expired/mismatched grant')
            if db.execute('select 1 from attempts where case_id=?', (case,)).fetchone():
                raise ValueError('one-use recovery already consumed; UNKNOWN never refunded')
            detail = {'explicit_exception': True, 'old_used': used, 'attempt': used + 1,
                      'reason': spec.reason, 'evidence_sha': spec.evidence_sha,
                      'no_semantic_nonce': True, 'not_role_or_WRITE_authority': True}
            db.execute('insert into attempts values(?,?,?,?,?)',
                       (case, self._json(vars(spec)), 'RESERVED', self._json(detail), time.time()))
        return copy.deepcopy(detail)

    def finish(self, case, outcome):
        if outcome not in ('DONE', 'HOLD', 'UNKNOWN'):raise ValueError('terminal outcome required')
        with closing(sqlite3.connect(safe_path(self.path, True))) as db, db:
            if db.execute("update attempts set state=? where case_id=? and state='RESERVED'", (outcome, case)).rowcount != 1:
                raise ValueError('reservation absent/terminal; no replay')

    def snapshot(self):
        with closing(sqlite3.connect(safe_path(self.path, True))) as db, db:
            return [{'case': row[0], 'spec': json.loads(row[1]), 'state': row[2],
                     'detail': json.loads(row[3]), 'reserved_at': row[4]}
                    for row in db.execute('select * from attempts order by case_id')]
