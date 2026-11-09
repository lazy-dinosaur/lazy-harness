"""One explicitly selected SOURCE/identity binding for document manual controls.

This is caller-owned data validation and composition, not an execution grant,
model verdict, provider transport, raw state setter or autonomous pipeline.
"""
import copy
from dataclasses import dataclass
import hashlib
from pathlib import Path
from uuid import UUID

from writer_worker import digest


@dataclass(frozen=True)
class SourceCase:
    source_path: str
    source_sha256: str
    source_ranges: tuple
    host_id: str
    domain: str
    subject_id: str
    unit_id: str

    def source(self):
        raw = Path(self.source_path).read_bytes()
        if hashlib.sha256(raw).hexdigest() != self.source_sha256:
            raise ValueError("source case bytes changed")
        text = raw.decode("utf-8")
        lines = text.splitlines()
        if (not self.host_id or not self.domain or not self.source_ranges or
                str(UUID(self.subject_id)) != self.subject_id or str(UUID(self.unit_id)) != self.unit_id):
            raise ValueError("explicit source case identity required")
        for bounds in self.source_ranges:
            if (not isinstance(bounds, tuple) or len(bounds) != 2 or
                    any(type(v) is not int for v in bounds) or not 1 <= bounds[0] <= bounds[1] <= len(lines)):
                raise ValueError("source case range changed")
        return text

    def identity(self):
        return {"host_id": self.host_id, "domain": self.domain, "subject_id": self.subject_id}

    def payload(self, fact):
        self.source()
        if (not isinstance(fact, dict) or fact.get("domain") != self.domain or
                fact.get("subject_id") != self.subject_id or fact.get("identity_ref") != self.identity() or
                fact.get("source_ranges") != [list(row) for row in self.source_ranges]):
            raise ValueError("document fact changed source/identity selection")
        return {"host_id": self.host_id, "work_unit_id": self.unit_id,
                "partition_key": self.domain, "facts": [copy.deepcopy(fact)]}


def document_producer(case, fact, *, record_unit, record, check, verify):
    """Compose existing trusted record_unit, never admit caller/model authority JSON.

    verify(dsn, case, fact) is a host-owned callback that MUST recheck the actual
    DB identity and current normal document-review evidence before any record.
    The existing producer and public record validators still run unchanged.
    """
    if type(case) is not SourceCase or not all(callable(v) for v in (record_unit, record, check, verify)):
        raise ValueError("trusted source case and producer callbacks required")
    frozen = copy.deepcopy(fact)
    expected = case.payload(frozen)
    binding = digest(expected)

    def admit(dsn, data):
        case.source()
        if digest(data) != binding:
            raise ValueError("one-case document payload drift")
        # Never interpret model/caller fields as verification or authority.
        if verify(dsn, case, copy.deepcopy(frozen)) is not True:
            raise ValueError("normal document evidence/DB identity not verified")
        case.source()  # recheck after verification and before any admission effect
        return record_unit(case.unit_id, copy.deepcopy(frozen),
                           lambda payload, **options: record(dsn, payload, **options),
                           case.host_id, check)

    return admit
