"""D-only static SOURCE evidence verification. NO execution permission or provider calls.

Historical envelope, MAC, timestamps, journal and raw response are never rewritten.
The private issuer and same-UID HOST are trusted, not a malware/security boundary.
"""
import copy
from contextlib import closing
from dataclasses import dataclass
import hashlib
import hmac
from pathlib import Path
import sqlite3
import time

import durable_role_review as durable
import source_role_contract as rc
import normal_source_review as normal
import domain_source_review as domain
from writer_worker import digest

CHILD = '2da9ae214b4d0dc4f6983fbf0438c36ca03bb7a93c387b8ce9e493f7c68776fb'
CANDIDATE = 'IF 자동완성 검색어가 변경된다 THEN 자동완성은 누적 항목을 초기화해야 한다.'
OPERATION = 'Task314:D:' + CHILD
ROLES = (normal.ROLE, domain.ROLE)
# This is a single explicitly approved STATIC-SOURCE question, not a generic TTL bypass.
EVIDENCE_MAX_AGE_SECONDS = 7 * 86400
OLD_PLACEMENT = """   if kind=='subject':
    trace=g.existing.resolve(actual,area,cat,p,k,document,legacy_place=BASE_PLACE)
    put('case-'+name+'-ordinary-existing-identity-DATA.json',trace);return trace
"""
NEW_PLACEMENT = """   if kind=='subject':
    # Task312's existing-only restriction belongs to production-bypass B, not D.
    if name=='B':
     trace=g.existing.resolve(actual,area,cat,p,k,document,legacy_place=BASE_PLACE)
     put('case-'+name+'-ordinary-existing-identity-DATA.json',trace);return trace
    return BASE_PLACE(kind,actual,area,cat,p,k,document=document)
"""
OLD_DISPATCH = '    from durable_role_review import DurableReceipt\n'
NEW_DISPATCH = ('    from task314_execution import ExecutionReceipt\n'
                '    if type(value) is ExecutionReceipt:return value.verified()\n' + OLD_DISPATCH)


def sha_bytes(value):
    return hashlib.sha256(value).hexdigest()


def file_sha(path):
    return sha_bytes(Path(path).read_bytes())


def data(request):
    return rc.strict_json(request['context']['messages'][0]['content'])['data']


def request_bytes(request):
    """Exact actual serialized user bytes AND system/envelope, not semantic similarity."""
    return durable.canonical(request).encode('utf-8')


def semantic(policy, request):
    d = data(request); unit = d['unit']
    if request['role'] == normal.ROLE:
        result = [policy.semantic_policy, rc.semantic_unit(unit), d['candidate'], d['kind'], d['source']]
        if 'selected_context_partition' in unit:
            from source_context_policy import partition_identity
            result.append(partition_identity(unit, d['source']))
    else:
        result = [policy.area_policy, rc.semantic_unit(unit), d['source'], domain.catalog_binding(d['catalog'])]
        if 'existing_identity_evidence' in d:result.append(d['existing_identity_evidence'])
    if 'atomic_hypothesis_projection' in unit:
        from atomic_hypothesis_projection import identity
        # Ordinary NORMAL appends atomic projection before selected partition.
        if request['role'] == normal.ROLE and 'selected_context_partition' in unit:
            result.insert(5, identity(unit, d['source']))
        else:result.append(identity(unit, d['source']))
    return result


def exact_code_compatibility(root, old_pins, controller):
    """Old pins are authenticated through the signed original state digest.

    Every changed old file needs an exact reverse patch whose FULL SHA matches.
    Role builders/semantic validators and all other dependencies must be byte-identical.
    New execution code requires separate Parent review of its current full pins.
    """
    patches = {controller: (OLD_PLACEMENT, NEW_PLACEMENT),
               'experiments/v2-knowledge-module-runner-01/source_role_contract.py': (OLD_DISPATCH, NEW_DISPATCH)}
    proofs = {}
    for path, old_sha in old_pins.items():
        p = Path(path) if Path(path).is_absolute() else Path(root) / path
        raw = p.read_bytes(); current = sha_bytes(raw)
        if current == old_sha:
            proofs[path] = {'old': old_sha, 'current': current, 'proof': 'byte-identical'}
            continue
        if path not in patches:raise ValueError('unaudited old dependency drift: ' + path)
        before, after = patches[path]
        text = raw.decode('utf-8')
        if text.count(after) != 1:raise ValueError('exact compatibility patch absent/ambiguous: ' + path)
        reconstructed = text.replace(after, before, 1).encode('utf-8')
        if sha_bytes(reconstructed) != old_sha:raise ValueError('full old SHA reverse-patch mismatch: ' + path)
        proofs[path] = {'old': old_sha, 'current': current, 'proof': 'exact-reverse-patch-full-SHA'}
    if controller not in proofs:raise ValueError('original controller pin missing')
    return proofs


@dataclass(frozen=True)
class DStaticPolicy:
    root: Path
    host: str
    issuer: str
    directory: Path
    controller: str
    source_path: str
    source_sha: str
    unit: dict
    old_pins: dict

    def check(self):
        durable.safe_path(self.root)
        if (self.issuer != 'sole-G16-Task313-HOST' or not self.host or
            self.unit.get('host_id') != self.host or self.unit.get('record_id') != 'S003' or
            self.unit.get('index') != 2 or self.unit.get('atomic_child', {}).get('child_id') != CHILD):
            raise ValueError('only frozen Task313 D static SOURCE evidence is eligible')
        source = (self.root / self.source_path).read_text()
        if file_sha(self.root / self.source_path) != self.source_sha:raise ValueError('current SOURCE drift')
        return source


@dataclass(frozen=True)
class StaticEvidence:
    role: str
    envelope: dict
    request: dict
    response: dict
    semantic: list

    @property
    def fingerprint(self):
        return digest([self.role, self.envelope, self.request, self.response, self.semantic])


class DStaticVerifier:
    """Independent of task313 controller; reads original journal via SQLite mode=ro."""
    def __init__(self, policy, state):
        if type(policy) is not DStaticPolicy or not callable(state):raise ValueError('typed D policy/current state required')
        self.policy, self.state = policy, state

    def old_state(self):
        state = copy.deepcopy(self.state())
        if set(state) != {'catalog','revisions','subjects','source','pins'}:raise ValueError('exact durable state schema required')
        state['pins'] = copy.deepcopy(self.policy.old_pins)
        return state

    def verify(self, evidence, role_policy, rebuilt_request):
        if type(evidence) is not StaticEvidence or evidence.role not in ROLES:raise ValueError('typed authenticated D evidence required, not raw JSON')
        p = self.policy; source = p.check(); role = evidence.role
        req = copy.deepcopy(rebuilt_request); d = data(req)
        if (req['role'] != role or d['unit'] != p.unit or d['source'] != source or
            role_policy.host_id != p.host or role_policy.provider != 'openai' or role_policy.model != 'gpt-6-luna'):
            raise ValueError('current SOURCE/unit/role/owner/model binding mismatch')
        if role == normal.ROLE:
            if (type(role_policy) is not normal.NormalAdmissionPolicy or role_policy.semantic_policy != normal.ATOMIC_CONTEXT_POLICY or
                d['candidate'] != CANDIDATE or d['kind'] != 'constraint'):
                raise ValueError('exact D NORMAL candidate/kind/policy required')
            rebuilt = normal.build_request(p.unit, CANDIDATE, 'constraint', source, role_policy)
        else:
            if type(role_policy) is not domain.DomainReviewPolicy or role_policy.area_policy != domain.TECHNICAL_POLICY:
                raise ValueError('exact D DOMAIN policy required')
            rebuilt = domain.build_request(p.unit, source, d['catalog'], d['legacy_ambiguous_hold'], role_policy)
            if domain.catalog_binding(d['catalog']) != self.state()['catalog']:raise ValueError('current catalog mismatch')
        if request_bytes(req) != request_bytes(rebuilt) or request_bytes(req) != request_bytes(evidence.request):
            raise ValueError('actual rebuilt model request bytes mismatch')
        if semantic(role_policy, req) != evidence.semantic:raise ValueError('semantic identity mismatch')
        env = evidence.envelope
        if not isinstance(env, dict) or set(env) != {'body','mac','payload'}:raise ValueError('strict original envelope required')
        body, payload = env['body'], env['payload']
        required = {'format','root','host','issuer','role','provider','model','request_digest','payload_digest','response_digest','semantic_digest','state','issued','expires','key'}
        if type(body) is not dict or set(body) != required:raise ValueError('strict original envelope schema')
        state = self.old_state()
        expected = {'format':durable.FORMAT,'root':str(p.root),'host':p.host,'issuer':p.issuer,'role':role,
                    'provider':role_policy.provider,'model':role_policy.model,'request_digest':digest(req),
                    'payload_digest':digest(payload),'response_digest':digest(evidence.response),
                    'semantic_digest':digest(evidence.semantic),'state':digest(state),
                    'key':digest([p.host,role_policy.provider,role_policy.model,role,evidence.semantic])}
        if any(body.get(k) != v for k,v in expected.items()):raise ValueError('original signed binding mismatch')
        now = int(time.time())
        if (type(body['issued']) is not int or type(body['expires']) is not int or
            not body['issued'] < body['expires'] <= body['issued'] + 3600 or body['issued'] > now or
            now - body['issued'] > EVIDENCE_MAX_AGE_SECONDS):raise ValueError('D static evidence age/future timestamp mismatch')
        # NO call to validate(ignore_expiry). Historical expiry remains visible and immutable.
        store = durable.DurableReviewStore(p.root,p.directory,p.host,p.issuer,lambda:state,'Task313:D')
        if not isinstance(env['mac'],str) or not hmac.compare_digest(store._mac(body), env['mac']):raise ValueError('original MAC invalid')
        path = durable.safe_path(p.directory / 'reviews.sqlite', True)
        with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as db:
            row = db.execute('select request,state,status,envelope,operation from reviews where key=?',(body['key'],)).fetchone()
        if row != (durable.canonical(req), digest(state), 'issued', durable.canonical(env), 'Task313:D'):
            raise ValueError('original issued journal/operation/provenance mismatch or conflict')
        if payload.get('type') != durable.ROLES[role] or payload.get('request') != req:raise ValueError('original payload schema/request mismatch')
        # Re-run UNCHANGED strict semantic validation as DATA ONLY. Discard its local seal.
        # Never record a new MODEL completion, journal entry or replacement review timestamp.
        from dataclasses import replace
        replay = replace(role_policy, complete=lambda actual: copy.deepcopy(evidence.response) if actual == req else None, review_store=None)
        checked = (normal._review(p.unit,CANDIDATE,'constraint',source,replay,req) if role == normal.ROLE else
                   domain._review(p.unit,source,d['catalog'],replay,req))
        checked = {k:v for k,v in checked.items() if k != '_seal'}
        if checked != payload:raise ValueError('strict semantic validation differs from original authenticated payload')
        if (role == normal.ROLE and payload.get('accepted') is not True or
            role == domain.ROLE and (payload['review'].get('choice') not in ('new','reuse-existing') or not payload['review'].get('valid_scope'))):
            raise ValueError('negative/unclear/invalid/conflicting evidence is ineligible')
        compatibility = exact_code_compatibility(p.root,p.old_pins,p.controller)
        return {'role':role,'evidence_hash':evidence.fingerprint,'original_issued':body['issued'],
                'original_expires':body['expires'],'old_execution_expired':body['expires'] <= now,
                'age_policy':'Task314-D-exact-static-SOURCE-only/7days','model_reviews_created':0,
                'request_bytes_equal':True,'state_hash':digest(self.state()),'compatibility':compatibility}
