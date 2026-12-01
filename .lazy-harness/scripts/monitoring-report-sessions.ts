import { summarize } from './monitoring-report-data.ts'
import type { SavedSnapshot } from './monitoring-session-state.ts'

type Row = Record<string, any>
const unknown = 'session-unknown'
const identity = (hash: unknown) => typeof hash === 'string' && /^[a-f0-9]{64}$/.test(hash) ? hash : unknown
const time = (value: unknown) => typeof value === 'string' && Number.isFinite(Date.parse(value)) ? Date.parse(value) : 0
const displayTime = (value: unknown) => time(value) ? new Date(time(value)).toISOString() : 'unknown'
const cell = (value: unknown) => String(value ?? 'unknown').replace(/\|/g, '\\|').replace(/[\r\n]/g, ' ')
const age = (savedAt: string, now: number) => `${Math.max(0, Math.floor((now - time(savedAt)) / 1000))}s`

/** Group before redaction, then substitute non-reversible sample-local labels everywhere. */
export function sessionReport(rows: Row[], snapshots: SavedSnapshot[], now: number, redact: (value: any) => any, showIdentifiers = false, installedHead?: string) {
  const ids = new Map<string, string>()
  const label = (hash: unknown) => {
    const id = identity(hash)
    if (id === unknown) return unknown
    if (!ids.has(id)) ids.set(id, `s-${ids.size + 1}`)
    return ids.get(id)!
  }
  for (const row of rows) label(row.sessionIdHash)
  for (const saved of snapshots) if (!saved.legacy) label(saved.snapshot.sessionIdHash)
  // Never let a hash through in a nested scope, even with --show-identifiers.
  const project = (value: any, owner?: string): any => {
    if (Array.isArray(value)) return value.map(v => project(v, owner))
    if (!value || typeof value !== 'object') return value
    const result: Row = {}
    for (const [key, v] of Object.entries(value)) {
      if (key === 'sessionIdHash') {
        result.session = owner ?? label(v)
        if (showIdentifiers && !owner && identity(v) !== unknown) result.sessionHash = String(v).slice(0, 8)
      } else result[key] = project(v, owner)
    }
    return result
  }
  const publicRows = rows.map(row => redact(project({ ...row, packageHead: row.packageHead ?? 'unknown' })))
  const newestHead = [
    ...rows.filter(r => r.packageHead).map(r => ({ head: r.packageHead, at: time(r.time) })),
    ...snapshots.filter(s => s.snapshot.packageHead).map(s => ({ head: s.snapshot.packageHead, at: time(s.snapshot.savedAt) })),
  ].sort((a, b) => b.at - a.at)[0]?.head
  const reference = /^[a-f0-9]{12}$/.test(installedHead ?? '') ? installedHead : newestHead
  const members = [...ids.keys(), ...(rows.some(r => identity(r.sessionIdHash) === unknown) || snapshots.some(s => s.legacy) ? [unknown] : [])]
  const table = [
    '| Session | Package head | First row | Last row | Rows | Judged run/skip/defer | Skipped | Failed | Source-gap rows | Model calls | Reported USD | Snapshot age | Attached/ready/rebuilding | Reason | Frames seen | Window / lastReason | Source gaps/recoveries | Budget used / remaining |',
    '| --- | --- | --- | --- | ---: | --- | ---: | ---: | ---: | ---: | --- | --- | --- | --- | ---: | --- | --- | --- |',
  ]
  for (const id of members) {
    const sample = rows.filter(r => identity(r.sessionIdHash) === id)
    const saved = snapshots.find(s => (s.legacy ? unknown : s.snapshot.sessionIdHash) === id)
    const status = saved ? redact(project(saved.snapshot.status, label(id))) : undefined
    const s = summarize(sample)
    const provenance = [...sample.filter(r => r.packageHead).map(r => ({ head: r.packageHead, at: time(r.time) })), ...(saved?.snapshot.packageHead ? [{ head: saved.snapshot.packageHead, at: time(saved.snapshot.savedAt) }] : [])].sort((a, b) => b.at - a.at)[0]?.head
    const times = sample.map(r => r.time).filter(t => time(t)).sort((a, b) => time(a) - time(b))
    const count = (outcome: string) => sample.filter(r => r.outcome === outcome).length
    const modes = ['run', 'skip', 'defer'].map(mode => sample.filter(r => r.outcome === 'judged' && r.decisionMode === mode).length).join('/')
    const budget = status ? JSON.stringify({ used: status.budget.used, remaining: status.budget.remaining }) : 'no snapshot'
    table.push('| ' + [
      label(id) + (showIdentifiers && id !== unknown ? ` (${id.slice(0, 8)})` : ''),
      (provenance ?? 'unknown') + (provenance && reference && provenance !== reference ? ' stale' : ''),
      displayTime(times[0]), displayTime(times.at(-1)), sample.length, modes, count('skipped'), count('failed'), sample.filter(r => r.errorClass?.startsWith('source_gap:')).length, s.calls,
      s.usd === null ? 'unknown' : `${s.usd} (${s.usdMissing} unknown)`,
      saved ? age(saved.snapshot.savedAt, now) : 'no snapshot', status ? [status.attached, status.ready, status.rebuilding].map(v => v ?? 'unknown').join('/') : 'unknown', status?.reason, status?.counters.framesSeen,
      status ? `${status.window.state ?? 'unknown'} / ${status.window.lastReason ?? 'unknown'}` : 'unknown', status ? `${status.counters.sourceGaps ?? 'unknown'}/${status.counters.sourceGapRecoveries ?? 'unknown'}` : 'unknown', budget,
    ].map(cell).join(' | ') + ' |')
  }
  const shown = [...snapshots.filter(s => !s.legacy).slice(0, 8), ...snapshots.filter(s => s.legacy)]
  const snapshotText = shown.length ? shown.map(saved => {
    const session = saved.legacy ? unknown : label(saved.snapshot.sessionIdHash)
    const metadata = redact(project(saved.snapshot, session))
    return `### ${session}${saved.legacy ? ' (legacy)' : ''}\n\nSnapshot age: ${age(saved.snapshot.savedAt, now)} (saved snapshot; not live status).\n\n` + '```json\n' + JSON.stringify(metadata, null, 2) + '\n```'
  }).join('\n\n') + `\n\n${snapshots.filter(s => !s.legacy).length} session snapshots available; at most 8 shown, most recent first (plus legacy).` : 'No saved snapshot. Run /monitoring status --save in Pi, or wait for an input boundary.'
  return { rows: publicRows, table: table.join('\n'), snapshotText }
}
