"""Closed S003 page-reset selection; DATA/profile only, never an execution grant."""
import copy
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
from uuid import uuid5, NAMESPACE_URL

from source_case import SourceCase
from source_anchor_proof import RetainedChildPolicy, bind_retained_child
from writer_worker import digest

SOURCE = "experiments/v2-knowledge-module-runner-01/scale-04/v1/domain/autocomplete.md"
SOURCE_SHA = "29d0e6d13e89e6404890757503681b878f8204d0ee5b97e699febe1ae67a86d2"
DECOMPOSITION = ".local/g16-p6-minlive/unit1-local-operator-01/task306-actual-coverage-01/roles07/decomposition-S003-2.json"
DECOMPOSITION_SHA = "2335fb70fe00203a0f36944fedd473cde372f75d664ea2e65e6d32de61e4ee5c"
HOST = "medivance-g16-scale04-pilot-area-10-unit1-current"
DOMAIN = "검색초기화"
SUBJECT_ID = "1157543c-ba9c-51b9-a9c4-0b71f3f49473"
SUBJECT_NAME = "자동완성"
CLAIM = "If the search term changes, autocomplete must reset the page to 1."
# Current-run bounds, additional to an unchanged financial prefix. They are NOT
# a reset or permission to spend: the caller must check the cumulative ceilings.
LIMITS = {"sdk": 2, "jev_http": 48, "logical": 192,
          "embedding_post": 4, "embedding_inputs": 16, "seconds": 900}


@dataclass(frozen=True)
class PageSelection:
    case: SourceCase
    unit: dict
    decomposition_sha256: str
    unit_binding: str

    def check(self):
        source = self.case.source()
        if (digest(self.unit) != self.unit_binding or self.case.source_sha256 != SOURCE_SHA or
                self.decomposition_sha256 != DECOMPOSITION_SHA or
                self.case.source_ranges != tuple(tuple(v) for v in self.unit["source_ranges"])):
            raise ValueError("frozen S003 unit/profile changed")
        child = self.unit["atomic_child"]
        path = Path(self.case.source_path).resolve().parents[5] / DECOMPOSITION
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != DECOMPOSITION_SHA:
            raise ValueError("retained decomposition DATA changed")
        parent = json.loads(raw)["parent"]
        if (child["claim"] != CLAIM or self.unit["unit_id"] != self.case.unit_id or
                self.unit["host_id"] != HOST or self.case.identity() != {
                    "host_id": HOST, "domain": DOMAIN, "subject_id": SUBJECT_ID}):
            raise ValueError("closed S003 page selection changed")
        policy = RetainedChildPolicy(HOST, lambda: copy.deepcopy(parent), digest(parent), SOURCE_SHA)
        if bind_retained_child(self.unit, source, policy) != self.unit:
            raise ValueError("retained page hypothesis binding changed")
        return source

    def check_write(self, packet):
        source = self.check()
        if (packet.get("source") != source or packet.get("unit") != self.unit or
                packet.get("chosen_domain", {}).get("name") != DOMAIN or
                packet.get("chosen_subject", {}).get("name") != SUBJECT_NAME or
                packet.get("chosen_subject", {}).get("identity_ref") != self.case.identity()):
            raise ValueError("S003 writer source/selected identity drift")
        return True


def load_page_selection(root=None):
    root = Path(root or Path(__file__).resolve().parents[2]).resolve()
    path = root / DECOMPOSITION
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DECOMPOSITION_SHA:
        raise ValueError("retained decomposition DATA changed")
    document = json.loads(raw)
    candidates = [u for u in document["children"] if u.get("atomic_child", {}).get("claim") == CLAIM]
    if len(candidates) != 1 or document.get("type") != "source-linked-atomic-children/v2":
        raise ValueError("exact retained page child required")
    unit = copy.deepcopy(candidates[0])
    # Code allocates a current UUID; the untouched child_id/parent/anchors remain
    # genuine historical hypothesis DATA, not current model/effect authority.
    unit["unit_id"] = str(uuid5(NAMESPACE_URL, "Task330:S003-page-reset:" + unit["atomic_child"]["child_id"]))
    parent = copy.deepcopy(document["parent"])
    policy = RetainedChildPolicy(HOST, lambda: copy.deepcopy(parent), digest(parent), SOURCE_SHA)
    source = (root / SOURCE).read_text(encoding="utf-8")
    unit = bind_retained_child(unit, source, policy)
    case = SourceCase(str(root / SOURCE), SOURCE_SHA, tuple(tuple(v) for v in unit["source_ranges"]),
                      HOST, DOMAIN, SUBJECT_ID, unit["unit_id"])
    selected = PageSelection(case, unit, DECOMPOSITION_SHA, digest(unit))
    selected.check()
    return selected


def subscription_lease(rows, inherited):
    """Compile the NEW case's 2-call ceiling over immutable prior usage DATA.

    NOT authority: only an approved host caller may install this lease. Never
    extend/reopen the old constructor's purpose-specific 42-call grant. Cash,
    per-call seconds, total seconds, old rows and outstanding holds stay intact.
    """
    latest = {row['id']: row for row in rows}
    used = [row for row in latest.values() if row.get('account') == 'subscription' and row.get('model') == 'Luna']
    if any(row['state'] != 'done' for row in used):
        raise ValueError('unresolved SDK usage cannot get a new case lease')
    seconds = sum(row.get('seconds', inherited['per_call_seconds']) for row in used)
    if seconds + LIMITS['sdk'] * inherited['per_call_seconds'] > inherited['seconds']:
        raise ValueError('unchanged cumulative subscription seconds exhausted')
    bound = {**inherited, 'calls': len(used) + LIMITS['sdk']}
    return bound, {'purpose':'Task330-only-source-page', 'prior_calls':len(used),
        'prior_seconds':seconds, 'new_calls_upper':LIMITS['sdk'], 'aggregate_limits':bound,
        'legacy_constructor_calls_not_reopened':inherited['calls'], 'DATA_not_execution_authority':True}
