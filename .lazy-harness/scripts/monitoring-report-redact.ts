import { lstatSync, realpathSync } from 'node:fs'
import { dirname, isAbsolute, relative, resolve, sep } from 'node:path'

// File metadata only: never load catalog bodies merely to report their byte sizes.
function documentBytes(root: string, path: string): number | null {
  try {
    const base = realpathSync(root), target = resolve(base, path), rel = relative(base, target)
    if (!rel || isAbsolute(rel) || rel === '..' || rel.startsWith('..' + sep)) return null
    for (let p = target; p !== base; p = dirname(p)) if (lstatSync(p).isSymbolicLink()) return null
    const st = lstatSync(target)
    return st.isFile() && st.size <= 8192 ? st.size : null
  } catch { return null }
}

/** Metadata-only labels shared by config, status and observe rows; never serialize catalog paths. */
export function reportRedactor(root: string, catalog: unknown, host = '') {
  const docs = new Map<string, { id: string; bytes: number | null; layer: string }>()
  for (const d of Array.isArray(catalog) ? catalog.slice(0, 16) : []) {
    if (typeof d?.id !== 'string') continue
    const path = typeof d.path === 'string' ? d.path : ''
    const bytes = documentBytes(root, path)
    docs.set(d.id, { id: `doc-${docs.size + 1}`, bytes, layer: path.startsWith('.lazy-harness/ssot/') ? 'ssot' : path.startsWith('.lazy-harness/decisions/') ? 'decisions' : 'unknown' })
  }
  const document = (d: any) => {
    if (!docs.has(d?.id)) docs.set(d?.id, { id: `doc-${docs.size + 1}`, bytes: typeof d?.bytes === 'number' && d.bytes >= 0 ? d.bytes : null, layer: ['ssot', 'decisions'].includes(d?.layer) ? d.layer : 'unknown' })
    return docs.get(d?.id)!
  }
  const walk = (value: any, key = ''): any => {
    if (['documents', 'selectedDocuments', 'catalog'].includes(key) && Array.isArray(value)) return value.map(document)
    if (key === 'sessionIdHash') return typeof value === 'string' && /^[a-f0-9]{8,}$/.test(value) ? value.slice(0, 8) : '<session>'
    if (key === 'packageRoot') return '<package-root>'
    if (key === 'path') return '<observe-log>'
    if (['frameId', 'eventId'].includes(key)) return typeof value === 'string' ? 'frame-' + value.split(':').at(-1)?.replace(/[^0-9]/g, '').slice(-8) : null
    if (Array.isArray(value)) return value.map(v => walk(v))
    if (value && typeof value === 'object') return Object.fromEntries(Object.entries(value).map(([k, v]) => [k, walk(v, k)]))
    if (typeof value === 'string') {
      if (host) value = value.split(host).join('<host>')
      for (const [id, label] of docs) if (typeof id === 'string' && id) value = value.split(id).join(label.id)
    }
    // Free-form failure messages/install hints can contain local paths, names or ids.
    if (typeof value === 'string' && !/^[a-zA-Z0-9_.:-]+$/.test(value)) return '<metadata>'
    if (key === 'installHint') return '<install-hint>'
    return value
  }
  return (value: unknown) => {
    const scan = (v: any, key = '') => {
      if (Array.isArray(v) && ['documents', 'selectedDocuments', 'catalog'].includes(key)) v.forEach(document)
      else if (v && typeof v === 'object') for (const [k, child] of Object.entries(v)) scan(child, k)
    }
    scan(value)
    return walk(value)
  }
}
