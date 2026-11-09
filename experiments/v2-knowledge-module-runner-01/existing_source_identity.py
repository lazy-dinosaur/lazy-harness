"""Existing SOURCE-owner lookup restriction, not forced placement or alias authority."""
import copy
from typing import Protocol


class LegacyPlacement(Protocol):
    def __call__(self, kind: str, unit: dict, domain: dict, catalog: list[dict],
                 ports: object, k: int, document: str | None = None) -> dict: ...


def resolve(unit, domain, catalog, ports, k, source, *, legacy_place: LegacyPlacement):
    import place_write as p
    # The caller captures this original BEFORE installing any placement wrapper.
    # Never re-read p.place_identity here: it may be the wrapper calling us.
    trace = legacy_place('subject', unit, domain, catalog, ports, k, document=source)
    chosen = trace['chosen']
    current = [row for row in catalog if row.get('subject_id') == chosen.get('subject_id')
               and row.get('name') == chosen.get('name')]
    if trace['new'] or len(current) != 1 or not chosen.get('subject_id'):
        raise p.PlacementHeld('ordinary same-identity lookup unproven; HOLD', trace)
    original = current[0]
    if (original.get('domain', original.get('area')) != domain['name'] or
            chosen.get('domain', chosen.get('area')) != domain['name']):
        raise p.PlacementHeld('cross-domain identity transfer forbidden; HOLD', trace)
    ref = original.get('identity_ref')
    if (chosen.get('identity_ref') != ref or
            (ref is not None and (ref.get('host_id') != unit.get('host_id') or
             ref.get('domain') != domain['name'] or ref.get('subject_id') != original['subject_id'])) or
            any(row.get('host_id', unit.get('host_id')) != unit.get('host_id') for row in (original, chosen))):
        raise p.PlacementHeld('existing identity host/ref drift; HOLD', trace)
    # Catalog identity/owner/form are immutable. Existing normal safe_aliases may
    # retain DATA aliases but cannot create a verified SOURCE alias by placement.
    if any(chosen.get(key) != original.get(key) for key in ('knowledge_form',)):
        raise p.PlacementHeld('existing identity form drift; HOLD', trace)
    trace['existing_source_identity'] = {'ordinary_lookup': True,
        'catalog_subject_id': original['subject_id'], 'catalog_name': original['name'],
        'preservation_is_not_prohibition_coverage': True, 'not_admission': True}
    return copy.deepcopy(trace)
