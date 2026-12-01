import { link, lstat, readdir, rename, unlink } from 'node:fs/promises'
import { randomBytes } from 'node:crypto'
import { join } from 'node:path'
import { assertOutsideGit, readMetadata, writePrivate } from './monitoring-private-state.ts'
import { projectStatus } from './monitoring-report-data.ts'

const sessionFile = /^status-([a-f0-9]{16})\.json$/
export const STATUS_RETENTION_MS = 14 * 86400000
export type SessionSnapshot = { savedAt: string; sessionIdHash: string; packageHead?: string; packageVersion?: string; monitoringManifestVersion?: string; status: ReturnType<typeof projectStatus> }
export type SavedSnapshot = { snapshot: SessionSnapshot; mtimeMs: number; legacy?: boolean }
// In-process saves serialize publication and retention; separate processes publish distinct atomic files.
let pending = Promise.resolve()
export function saveSessionSnapshot(directory: string, snapshot: SessionSnapshot, now = Date.now()) {
  const work = pending.then(async () => {
    if (!/^[a-f0-9]{64}$/.test(snapshot.sessionIdHash)) throw Error('session hash unavailable')
    const path = join(directory, `status-${snapshot.sessionIdHash.slice(0, 16)}.json`)
    const { savedAt, sessionIdHash, packageHead, packageVersion, monitoringManifestVersion } = snapshot
    await writePrivate(path, JSON.stringify({ savedAt, sessionIdHash, packageHead, packageVersion, monitoringManifestVersion, status: projectStatus(snapshot.status) }, null, 2) + '\n', true)
    const entries = await sessionEntries(directory)
    const victims = entries.filter((entry, index) => now - entry.mtimeMs > STATUS_RETENTION_MS || index >= 16)
    for (const entry of victims) await retireSessionSnapshot(directory, entry)
    return path
  })
  pending = work.then(() => {}, () => {})
  return work
}
/** Atomic retention claim; exposed for the deterministic stale-scan regression. */
export async function retireSessionSnapshot(directory: string, entry: { name: string; ino: number; mtimeMs: number }) {
  if (!sessionFile.test(entry.name)) throw Error('invalid session file')
  await assertOutsideGit(join(directory, entry.name))
  // Atomically claim the name before checking identity: check-then-unlink could erase
  // another process's freshly renamed replacement. Never unlink the live session path.
  const file = join(directory, entry.name), retired = join(directory, '.monitoring-retired-' + randomBytes(12).toString('hex'))
  const claimed = await rename(file, retired).then(() => true, (e: NodeJS.ErrnoException) => { if (e.code !== 'ENOENT') throw e; return false })
  if (!claimed) return
  let disposable = false
  try {
    const current = await lstat(retired)
    if (!current.isFile() || current.ino !== entry.ino || current.mtimeMs !== entry.mtimeMs) {
      // An updated file was claimed. Restore without overwriting any even newer save.
      await link(retired, file).catch((e: NodeJS.ErrnoException) => { if (e.code !== 'EEXIST') throw e })
    }
    disposable = true
  } finally {
    if (disposable) await unlink(retired).catch((e: NodeJS.ErrnoException) => { if (e.code !== 'ENOENT') throw e })
  }
}
async function sessionEntries(directory: string) {
  await assertOutsideGit(join(directory, 'status-check.json'))
  const names = await readdir(directory).catch((e: NodeJS.ErrnoException) => { if (e.code !== 'ENOENT') throw e; return [] as string[] })
  const entries = await Promise.all(names.filter(name => sessionFile.test(name)).map(async name => {
    const st = await lstat(join(directory, name)).catch((e: NodeJS.ErrnoException) => { if (e.code !== 'ENOENT') throw e; return undefined })
    return st?.isFile() && st.nlink === 1 ? { name, mtimeMs: st.mtimeMs, ino: st.ino } : undefined
  }))
  return entries.filter((e): e is NonNullable<typeof e> => !!e).sort((a, b) => b.mtimeMs - a.mtimeMs || a.name.localeCompare(b.name))
}
export async function readSessionSnapshots(directory: string, now = Date.now()): Promise<SavedSnapshot[]> {
  const snapshots: SavedSnapshot[] = []
  for (const entry of (await sessionEntries(directory)).filter(e => now - e.mtimeMs <= STATUS_RETENTION_MS).slice(0, 16)) {
    try {
      const file = await readMetadata(join(directory, entry.name), 65536)
      if (!file) continue
      const raw = JSON.parse(file.text)
      if (!/^[a-f0-9]{64}$/.test(raw.sessionIdHash) || entry.name !== `status-${raw.sessionIdHash.slice(0, 16)}.json` || typeof raw.savedAt !== 'string' || !Number.isFinite(Date.parse(raw.savedAt))) continue
      const snapshot: SessionSnapshot = { savedAt: new Date(Date.parse(raw.savedAt)).toISOString(), sessionIdHash: raw.sessionIdHash, status: projectStatus(raw.status) }
      if (/^[a-f0-9]{12}$/.test(raw.packageHead)) snapshot.packageHead = raw.packageHead
      for (const key of ['packageVersion', 'monitoringManifestVersion'] as const) if (typeof raw[key] === 'string' && /^[a-zA-Z0-9.+_-]{1,64}$/.test(raw[key])) snapshot[key] = raw[key]
      snapshots.push({ snapshot, mtimeMs: file.mtimeMs })
    } catch { /* malformed/raced/unsafe individual snapshot is omitted */ }
  }
  const legacy = await readMetadata(join(directory, 'status-latest.json'), 65536)
  if (legacy) {
    try { snapshots.push({ legacy: true, mtimeMs: legacy.mtimeMs, snapshot: { savedAt: new Date(legacy.mtimeMs).toISOString(), sessionIdHash: 'session-unknown', status: projectStatus(JSON.parse(legacy.text)) } }) } catch { /* malformed legacy snapshot */ }
  }
  return snapshots.sort((a, b) => Date.parse(b.snapshot.savedAt) - Date.parse(a.snapshot.savedAt))
}
