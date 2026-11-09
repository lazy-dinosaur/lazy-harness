"""Task370: read-only host code evidence for semantic migration HOLDs (BDD v2-automatic-source-reabsorption).

Only files that the v1 source record or its related v1 records name (backticked paths, typically the Implementation
map) are read, under an explicit host root, with commit + sha256 provenance. When the record names symbols for a file
(e.g. `getAccruedMonthsSinceBaseline(...)`), only windows around those definitions are excerpted, keeping real line
numbers; otherwise the file head. Total excerpt bytes are bounded. No repository search, no writes, no execution.
"""
import hashlib
import os
import re
from pathlib import Path

VERSION = 'host-code-evidence/2'
_PATH = re.compile(r'`((?:[A-Za-z0-9_.-]+/)+[A-Za-z0-9_.-]+\.(?:tsx|ts|jsx|js|mjs|cjs|py|sql|prisma|json|scss|css))(?![A-Za-z0-9])(?:#([A-Za-z_][A-Za-z0-9_]*))?[^`]*`')
_SYMBOL = re.compile(r'`([A-Za-z_][A-Za-z0-9_]*)(?:\(|`)')
_RECORD = re.compile(r'`\.lazy-harness/((?:domain|spec|behavior|tests|decisions|ssot)/[A-Za-z0-9_./-]+\.md)`')


def referenced_items(text):
    """[(path, [symbols])] in order; symbols come from the path's line (#anchor) and the following lines up to the next path."""
    items = []; current = None
    for line in (text or '').splitlines():
        hits = [m for m in _PATH.finditer(line)]
        if hits:
            for m in hits:
                p = m.group(1)
                if p.startswith(('.lazy-harness/', '/')) or '..' in p.split('/'):
                    continue
                entry = next((it for it in items if it[0] == p), None)
                if entry is None:
                    entry = (p, []); items.append(entry)
                if m.group(2) and m.group(2) not in entry[1]:
                    entry[1].append(m.group(2))
                current = entry
            continue
        if current is not None and line.startswith((' ', '\t')):
            for s in _SYMBOL.findall(line):
                if s not in current[1] and len(s) > 2:
                    current[1].append(s)
        elif current is not None and line.strip() and not line.startswith((' ', '\t')):
            current = None
    return items


def referenced_paths(text):
    return [p for p, _ in referenced_items(text)]


def related_records(text, v1_root):
    out = []
    for m in _RECORD.finditer(text or ''):
        q = Path(v1_root) / m.group(1)
        if q.is_file() and q not in out:
            out.append(q)
    return out


def _inside(root, path):
    root = os.path.realpath(root); real = os.path.realpath(path)
    return real == root or real.startswith(root + os.sep)


def _windows(lines, symbols, before=3, after=50, head=120):
    spans = []
    for s in symbols:
        pat = re.compile(r'\b' + re.escape(s) + r'\b')
        for i, line in enumerate(lines):
            if pat.search(line) and re.search(r'\b(function|const|let|var|class|def|async|export|interface|type)\b|' + re.escape(s) + r'\s*[:=(]', line):
                spans.append([max(1, i + 1 - before), min(len(lines), i + 1 + after)]); break
    if not spans:
        spans = [[1, min(len(lines), head)]]
    spans.sort(); merged = []
    for a, z in spans:
        if merged and a <= merged[-1][1] + 1:
            merged[-1][1] = max(merged[-1][1], z)
        else:
            merged.append([a, z])
    return merged


def collect(source, v1_root, host_root, *, commit_fn, max_files=6, max_total_bytes=50000):
    """Evidence dict; files are F1..Fn in reference order (source record first, then related v1 records)."""
    if not host_root or not Path(host_root).is_dir():
        raise ValueError('explicit host root required')
    records = related_records(source, v1_root)
    items = []
    for t in [source] + [q.read_text() for q in records]:
        for p, syms in referenced_items(t):
            entry = next((it for it in items if it[0] == p), None)
            if entry is None:
                items.append((p, list(syms)))
            else:
                entry[1].extend(s for s in syms if s not in entry[1])
    files = []; total = 0
    for p, syms in items:
        if len(files) >= max_files:
            break
        full = Path(host_root) / p
        if not full.is_file() or not _inside(host_root, full):
            continue
        raw = full.read_bytes(); lines = raw.decode('utf-8', errors='replace').splitlines()
        spans = _windows(lines, syms)
        excerpt = {n: lines[n - 1] for a, z in spans for n in range(a, z + 1)}
        size = sum(len(v.encode()) + 8 for v in excerpt.values())
        if total + size > max_total_bytes:
            continue
        total += size
        files.append({'id': 'F%d' % (len(files) + 1), 'path': p, 'sha256': hashlib.sha256(raw).hexdigest(),
                      'line_count': len(lines), 'symbols': syms, 'spans': spans, 'excerpt': excerpt})
    return {'version': VERSION, 'host_commit': commit_fn(host_root), 'referenced': [p for p, _ in items],
            'related_records': [str(q.relative_to(v1_root)) for q in records], 'files': files, 'excerpt_bytes': total}


def numbered(file):
    return ''.join('L%d %s\n' % (n, file['excerpt'][n]) for n in sorted(file['excerpt']))


_REF = re.compile(r'(F[1-9][0-9]*):L([1-9][0-9]*)(?:-L([1-9][0-9]*))?')


def resolve_code_refs(evidence, refs):
    """Canonical `F2:L10` / `F2:L10-L14` (a<b) within the supplied excerpt -> exact lines; anything else -> ValueError."""
    if not isinstance(refs, list) or not refs or len(refs) != len(set(refs)):
        raise ValueError('unknown or duplicate code ref')
    table = {f['id']: f for f in evidence['files']}
    out = []
    for ref in refs:
        m = _REF.fullmatch(ref) if isinstance(ref, str) else None
        if not m or m.group(1) not in table or (m.group(3) and int(m.group(3)) <= int(m.group(2))):
            raise ValueError('non-canonical or unknown code ref')
        f = table[m.group(1)]; a = int(m.group(2)); z = int(m.group(3) or a)
        if any(n not in f['excerpt'] for n in range(a, z + 1)):
            raise ValueError('code ref outside the supplied excerpt')
        out.append({'file': f['path'], 'sha256': f['sha256'], 'start': a, 'end': z,
                    'quote': '\n'.join(f['excerpt'][n] for n in range(a, z + 1))})
    return out


def related_scope(source, v1_root, *, max_records=8, max_chars=700):
    """Task372: [{path, title, scope}] for v1 records the source names; scope = Rule digest Scope/Aliases/Applies-when lines."""
    out = []
    for q in [q for q in related_records(source, v1_root) if q.read_text() != source][:max_records]:
        lines = q.read_text().splitlines()  # the source record itself is not a related record
        title = next((l.lstrip('# ').strip() for l in lines if l.startswith('#')), q.stem)
        keep = []; on = False
        for l in lines:
            if l.startswith('## Rule digest'):
                on = True; continue
            if on and l.startswith('## '):
                break
            if on and (l.startswith('- Scope') or l.startswith('- Aliases') or l.startswith('- Applies when') or (keep and l.startswith('  - ') and keep[-1].startswith(('- Aliases', '- Applies when', '  - ')))):
                keep.append(l.rstrip())
        out.append({'path': str(q.relative_to(v1_root)), 'title': title, 'scope': '\n'.join(keep)[:max_chars]})
    return out


def code_locations(source, v1_root, host_root, *, commit_fn, max_files=6, max_lines=8):
    """Task373: compact read-only code locations for placement (path + first referenced span head)."""
    ev = collect(source, v1_root, host_root, commit_fn=commit_fn, max_files=max_files)
    files = []
    for f in ev['files']:
        a, z = f['spans'][0] if f['spans'] else (1, 0)
        keep = [n for n in sorted(f['excerpt']) if a <= n <= z][:max_lines]
        files.append({'path': f['path'], 'lines': '%d-%d' % (keep[0], keep[-1]) if keep else '',
                      'excerpt': '\n'.join(f['excerpt'][n] for n in keep)})
    return {'host_commit': ev['host_commit'], 'files': files}
