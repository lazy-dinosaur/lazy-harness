"""Separate historical DATA capability. No financial, MODEL or READ authority API."""
from __future__ import annotations
from contextlib import contextmanager
import copy
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import socket
from unittest.mock import patch

PROFILE = 'HISTORICAL-DATA-RECONSTRUCTION / NOT-FRESH-MODEL / NO-NEW-PAID-READ'
MODEL = 'typesafe/jev-1.14'
ROLE = 'registered-search-native'
LEDGER_SHA = '36331d019a159c638762081049a74e25d42fc5c8be23e3ee2512acef6991add3'
PREFIX_SHA = '77f810e8be43290d2f38b870b4de5f595dd55930706b444f7cde6feb48a17439'
SNAPSHOT = 'bff9b835bf5fed4da169ea64ee35867793b3090ce5845d7dddf7013631bcfe85'
SOURCE = 'a40acc3a3ea5d744624941d9567561e5bf16cc8397173dcea4ebb07bd934ac24'


class Blocked(RuntimeError):
    """Safe terminal diagnostic, never permission for fallback or live retry."""
    def __init__(self, code, **details):
        self.code, self.details = code, details
        super().__init__(code + ': ' + json.dumps(details, sort_keys=True, ensure_ascii=False))


def require(ok, code, **details):
    if not ok:
        raise Blocked(code, **details)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def strict(path):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, 'duplicate-json-key', key=key)
            result[key] = value
        return result
    return json.loads(Path(path).read_text(), object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(Blocked('nonfinite-json')))


def body_sha(body):
    # EXACT original task314_pipeline.ObservationBank.jev / ingest.Broker.exchange
    # wire serialization: default separators AND insertion order, NOT canonical JSON.
    return hashlib.sha256(json.dumps(body, ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def contains(value, text):
    if type(value) is str:
        return value == text
    if type(value) is dict:
        return any(contains(v, text) for v in value.values())
    if type(value) is list:
        return any(contains(v, text) for v in value)
    return False


def verify_pins(root, pins):
    for name, expected in pins.items():
        path = (Path(root) / name).resolve()
        require(path.is_relative_to(Path(root).resolve()), 'foreign-pin', path=name)
        require(path.is_file() and sha(path) == expected, 'source-pin-drift', path=name)


class HistoricalDataBank:
    """Exact saved paid objects as DATA, single-use identities, no transport fallback.

    ledger_digest is the PINNED scale-04/safety.digest owner, not a file-byte hash
    and not durable_role_review canonicalization. Partitions belong to task302.
    """
    def __init__(self, original, prefix, query, ledger_digest, partitions, validate):
        self.original, self.query = Path(original), query
        self.digest, self.partitions, self.validate = ledger_digest, partitions, validate
        self.used, self.vectors, self.failure = [], [], None
        raw = (self.original / 'trial-paid.jsonl').read_bytes()
        old = (Path(prefix) / 'trial-paid.jsonl').read_bytes()
        require(hashlib.sha256(raw).hexdigest() == LEDGER_SHA, 'ledger-raw-sha')
        require(hashlib.sha256(old).hexdigest() == PREFIX_SHA and raw.startswith(old), 'ledger-prefix-sha')
        rows = [json.loads(line) for line in raw.splitlines()]
        require(len(rows) == 4673 and len(old.splitlines()) == 4447, 'ledger-frontier')
        suffix = rows[4447:]
        oldids = {row['id'] for row in rows[:4447]}
        groups = {}
        for number, row in enumerate(suffix, 4448):
            require(row['id'] not in oldids, 'reused-old-id')
            groups.setdefault(row['id'], []).append((number, row))
        require(len(groups) == 113, 'suffix-pair-count')
        requests = {}
        for path in sorted(self.original.glob('request-jev-*.json')):
            saved = strict(path)
            require(set(saved) == {'role', 'body'}, 'saved-request-shape', file=path.name)
            key = body_sha(saved['body'])
            require(key not in requests, 'ambiguous-saved-request', body_sha=key)
            requests[key] = (path, saved)
        self.entries = {}
        self.all_origins = []
        for ident, pair in groups.items():
            require(len(pair) == 2 and [r['state'] for _, r in pair] == ['reserved', 'done'], 'invalid-paid-pair', id=ident)
            (reserve_no, reserve), (done_no, done) = pair
            req = done['request']
            require(reserve['request'] == req and reserve['binding'] == done['binding'], 'pair-binding', id=ident)
            require(set(req) == {'kind','provider','model','role','body_sha','logical_questions','inputBinding','sourceBinding'}, 'identity-shape', id=ident)
            require(req['kind'] == 'jev' and req['provider'] == 'jev' and req['model'] == MODEL and req['role'] == ROLE
                    and req['sourceBinding'] == SOURCE and req['inputBinding'] == '', 'foreign-paid-identity', id=ident)
            require(done['model'] == MODEL and done['step'] == 'judging' and done['account'] == 'cash'
                    and done['cost_known'] is True and math.isfinite(done['charge']) and done['charge'] >= 0, 'paid-cost-origin', id=ident)
            require(req['body_sha'] in requests, 'missing-saved-request', id=ident)
            path, saved = requests.pop(req['body_sha'])
            body = saved['body']
            require(saved['role'] == ROLE and body['model'] == MODEL and 0 < len(body['questions']) <= 3
                    and len(body['questions']) == req['logical_questions'], 'request-role-model-shape', id=ident)
            require(done['result'] == 'responses/' + ident + '.json', 'foreign-response-path', id=ident)
            response_path = self.original / done['result']
            require(response_path.is_file() and not response_path.is_symlink(), 'missing-response', id=ident)
            response = strict(response_path)
            require(self.digest(response) == done['sha'], 'ledger-result-object-digest', id=ident)
            self.validate(response, body)
            origin = {'id':ident, 'reserved_row':reserve_no, 'done_row':done_no,
                      'reserved_row_sha256':hashlib.sha256(raw.splitlines()[reserve_no-1]).hexdigest(),
                      'done_row_sha256':hashlib.sha256(raw.splitlines()[done_no-1]).hexdigest(),
                      'request':req, 'request_file':path.name, 'request_file_sha256':sha(path),
                      'response_file':done['result'], 'response_file_sha256':sha(response_path),
                      'ledger_result_object_sha256':done['sha'], 'original_paid_charge':done['charge'],
                      'original_reserve':reserve['charge'], 'DATA_only':True}
            self.all_origins.append(origin)
            if contains(body['state'], query):
                require(req['body_sha'] not in self.entries, 'ambiguous-q10-identity')
                self.entries[req['body_sha']] = (copy.deepcopy(body), response, origin)
        require(not requests, 'unexpected-saved-requests', files=[p.name for p, _ in requests.values()])
        require(len(self.entries) == 9 and sum(len(e[0]['questions']) for e in self.entries.values()) == 23,
                'q10-observation-inventory', observations=len(self.entries))
        self.consumed = set()
        self.phase = 'verification'

    def block(self, code, **details):
        self.failure = self.failure or Blocked(code, **details)
        raise self.failure

    def exchange(self, kind, body, role):
        if self.failure:
            raise self.failure
        try:
            require(kind == 'jev' and role == ROLE and body.get('model') == MODEL, 'foreign-data-request')
            require(contains(body.get('state'), self.query), 'foreign-query')
            if len(body.get('questions', {})) > 3:
                # The ORIGINAL partition helper owns order/state/question projection.
                parts = self.partitions(body)
                keys = [body_sha(part) for part in parts]
                require(len(set(keys)) == len(keys), 'repeated-partition-identity')
                for key, part in zip(keys, parts):
                    require(key in self.entries, 'unmatched-historical-request', body_sha=key,
                            question_keys=list(part['questions']))
                    require(key not in self.consumed, 'duplicate-observation-consumption', id=self.entries[key][2]['id'])
                answers, cost, last = {}, Decimal(0), None
                for part in parts:
                    last = self.exchange(kind, part, role)['body']
                    require(not set(answers).intersection(last['answers']), 'repeated-answer-key')
                    answers.update(last['answers']); cost += Decimal(str(last['usage']['cost']))
                require(set(answers) == set(body['questions']), 'partition-question-loss')
                return {'body':{'answers':answers,'model':last['model'],'provider':last['provider'],'usage':{'cost':str(cost)}}}
            key = body_sha(body)
            require(key in self.entries, 'unmatched-historical-request', body_sha=key,
                    question_keys=list(body.get('questions', {})))
            expected, response, origin = self.entries[key]
            # Do not normalize questions, key order, corpus, whitespace or request shape.
            require(json.dumps(body, ensure_ascii=False, allow_nan=False) ==
                    json.dumps(expected, ensure_ascii=False, allow_nan=False), 'wire-body-drift', body_sha=key)
            require(key not in self.consumed, 'duplicate-observation-consumption', id=origin['id'])
            require(sha(self.original / origin['request_file']) == origin['request_file_sha256'] and
                    sha(self.original / origin['response_file']) == origin['response_file_sha256'], 'observation-drift', id=origin['id'])
            self.validate(response, body)
            self.consumed.add(key); self.used.append(copy.deepcopy(origin))
            return copy.deepcopy(response)
        except Exception as exc:
            self.failure = exc if isinstance(exc, Blocked) else Blocked('data-protocol-error', type=type(exc).__name__)
            raise self.failure

    def complete_review(self, _):
        self.block('general-sdk-forbidden')

    def encode(self, texts, role='query'):
        from embedding_cache import VectorCache, key
        if self.failure:
            raise self.failure
        try:
            require(role == 'query' and type(texts) is list and all(type(t) is str for t in texts), 'foreign-vector-role')
            result = []
            for text in texts:
                require(text in self.allowed_vectors, 'foreign-vector-query')
                ident = key(self.vector_model, role, text)
                path = self.original / 'cache' / (ident + '.json')
                require(path.is_file() and not path.is_symlink(), 'vector-cache-miss', key=ident)
                vector = VectorCache(self.original / 'cache').get(self.vector_model, role, text)
                require(vector is not None and len(vector) == 1024 and any(vector), 'vector-model-dimension', key=ident)
                self.vectors.append({'key':ident,'file_sha256':sha(path),'model':self.vector_model,'dimension':1024,'role':role,'text':text})
                result.append(vector)
            return result
        except Exception as exc:
            self.failure = exc if isinstance(exc, Blocked) else Blocked('vector-cache-integrity')
            raise self.failure

    def manifest(self):
        return {'profile':PROFILE,'used':self.used,
                'unused':[v[2] for k,v in self.entries.items() if k not in self.consumed],
                'query_vectors':[v for v in self.vectors if v['role']=='query'],
                'context_passage_vectors':[v for v in self.vectors if v['role']=='passage'],
                'verified_original_observations':len(self.all_origins),
                'external_calls':0,'new_paid_reads':0,'new_reserves':0,'new_receipts':0,
                'new_cost':'0','historical_MODEL_data_only':True}


@contextmanager
def local_sockets(allowed):
    """Exact owned endpoints only; no arbitrary loopback / Unix / DNS egress."""
    original = socket.socket.connect
    original_ex = socket.socket.connect_ex
    original_dns = socket.getaddrinfo
    def checked_dns(host, port, *args, **kwargs):
        require((host, port) in allowed(), 'external-dns-forbidden')
        return original_dns(host, port, *args, **kwargs)
    def checked(sock, address):
        require(isinstance(address, tuple) and (address[0], address[1]) in allowed(), 'external-effect-forbidden')
        return original(sock, address)
    def checked_ex(sock, address):
        require(isinstance(address, tuple) and (address[0], address[1]) in allowed(), 'external-effect-forbidden')
        return original_ex(sock, address)
    with patch.object(socket.socket, 'connect', checked), patch.object(socket.socket, 'connect_ex', checked_ex), patch.object(socket, 'getaddrinfo', checked_dns):
        yield


def install_child_guard():
    """Startup-only guard for original Python CLI children; never installed globally."""
    import os
    from urllib.parse import urlsplit
    relay = urlsplit(os.environ['TYPESAFE_BASE_URL'])
    require(relay.hostname == '127.0.0.1' and relay.scheme == 'http', 'child-relay-origin')
    allowed = {('127.0.0.1', relay.port), ('127.0.0.1', int(os.environ['LH_HISTORICAL_PG_PORT']))}
    original = socket.socket.connect
    original_ex = socket.socket.connect_ex
    original_dns = socket.getaddrinfo
    def deny(code, **details):
        with open(os.environ['LH_HISTORICAL_AUDIT'] + '.python-' + str(os.getpid()), 'a') as f:
            f.write(json.dumps({'code':code, **details}) + '\n')
        raise Blocked(code)
    def checked(sock, address):
        if not isinstance(address, tuple) or (address[0], address[1]) not in allowed:
            deny('child-external-effect-forbidden')
        return original(sock, address)
    def checked_ex(sock, address):
        if not isinstance(address, tuple) or (address[0], address[1]) not in allowed:
            deny('child-external-effect-forbidden')
        return original_ex(sock, address)
    socket.socket.connect, socket.socket.connect_ex = checked, checked_ex
    def checked_dns(host, port, *args, **kwargs):
        if (host, port) not in allowed:
            deny('child-external-dns-forbidden')
        return original_dns(host, port, *args, **kwargs)
    socket.getaddrinfo = checked_dns
    def no_datagram(*_, **__):
        deny('child-datagram-forbidden')
    socket.socket.sendto = no_datagram
    import embed
    def no_encoder(*_, **__):
        deny('child-vector-cache-miss-no-encoder')
    embed._encode = no_encoder
    embed.encode_model = no_encoder
    from embedding_cache import VectorCache, key
    original_get = VectorCache.get
    def cache_get(cache, model, role, text):
        ident = key(model, role, text)
        admitted = ((role == 'query' and text == os.environ['LH_HISTORICAL_QUERY']) or
                    (role == 'passage' and ident in json.loads(os.environ.get('LH_HISTORICAL_PASSAGE_KEYS','[]'))))
        if model != embed.MODEL_ID or not admitted:
            deny('child-vector-identity', model=model, role=role, key=ident,
                 text_sha256=hashlib.sha256(text.encode()).hexdigest())
        origin = Path(os.environ['LH_HISTORICAL_VECTOR_SOURCE']) / (ident + '.json')
        target = cache.directory / (ident + '.json') if cache.directory else None
        if not origin.is_file() or target is None or not target.is_file() or sha(origin) != sha(target):
            deny('child-vector-source-cache-miss')
        vector = original_get(cache, model, role, text)
        if vector is None or len(vector) != 1024 or not any(vector):
            deny('child-vector-model-dimension')
        with open(str(Path(os.environ['LH_HISTORICAL_AUDIT']).parent / ('historical-vector-used-' + str(os.getpid()) + '.jsonl')), 'a') as f:
            f.write(json.dumps({'key':ident,'model':model,'dimension':1024,'role':role,'text':text,
                                'original_file_sha256':sha(origin)}) + '\n')
        return vector
    VectorCache.get = cache_get


@contextmanager
def registered_data_port(owner, output, auth, pg_port, *, vector_source, passage_keys=(), timeout=120):
    """Scope ONLY registered's subprocess port; not production execute admission.

    No ReadOnlyApproval, signing, price refresh, financial reservation or fixture
    bypass. The original command, arguments, SDK and tool remain unchanged.
    """
    import os
    from task321_readonly_runtime import registered_probe_command
    original = owner.subprocess
    command = registered_probe_command(owner, output, auth)
    directory = Path(__file__).resolve().parent
    class Port:
        def __getattr__(self, name):
            return getattr(original, name)
        def run(self, *args, **kwargs):
            require(len(args) == 1 and args[0] == command, 'foreign-registered-command')
            env = dict(kwargs['env'])
            # Do not inherit a preload or executable auth/key command from outside.
            env.update(NODE_OPTIONS='--require=' + str(directory / 'task326_child_guard.cjs'),
                       PYTHONPATH=str(directory / 'task326-sandbox') + os.pathsep + str(directory),
                       LH_HISTORICAL_PG_PORT=str(pg_port),
                       LH_HISTORICAL_AUDIT=str(Path(output) / 'denied-egress'),
                       LH_HISTORICAL_QUERY=strict(Path(output) / 'probe-config.json')['queries'][0]['query'],
                       LH_HISTORICAL_VECTOR_SOURCE=str(Path(vector_source).resolve()),
                       LH_HISTORICAL_PASSAGE_KEYS=json.dumps(sorted(passage_keys)))
            for key in ('OPENAI_API_KEY','OPENROUTER_API_KEY','HTTP_PROXY','HTTPS_PROXY','ALL_PROXY',
                        'http_proxy','https_proxy','all_proxy','LH_EMBED_SERVER'):
                env.pop(key, None)
            env['NO_PROXY'] = '127.0.0.1'
            kwargs.update(env=env, timeout=timeout)
            return original.run(*args, **kwargs)
    owner.subprocess = Port()
    try:
        yield
    finally:
        owner.subprocess = original

