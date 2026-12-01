import { sessionReport } from './monitoring-report-sessions.ts'
import { readSessionSnapshots } from './monitoring-session-state.ts'
import { reportRedactor } from './monitoring-report-redact.ts'
import { reportHostLabel } from './monitoring-private-state.ts'
import { spawnSync } from 'node:child_process'
import { resolveReportPackage } from './monitoring-report-package.ts'
import { hostname, homedir, platform, arch } from 'node:os'
import { join, resolve } from 'node:path'
import { projectConfig, projectObserve, privacy, summarize } from './monitoring-report-data.ts'
import { observeDirectory, assertOutsideGit, readMetadata, writePrivate } from './monitoring-private-state.ts'

export type Runner = (command: string, args: string[], cwd: string) => { ok: boolean; stdout: string }
const run: Runner = (command, args, cwd) => {
  const r = spawnSync(command, args, { cwd, encoding: 'utf8', timeout: 15000, maxBuffer: 1024 * 1024, stdio: ['ignore', 'pipe', 'pipe'] })
  return { ok: !r.error && r.status === 0, stdout: r.stdout || '' }
}
export type Options = { lines: number; out?: string; issue: boolean; repo: string; dryRun: boolean; showIdentifiers?: boolean; iUnderstandPublic?: boolean }
export function parseArgs(args: string[]): Options {
  if (args.shift() !== 'report') throw Error('Usage: lazy monitoring report [--lines N] [--out FILE] [--issue] [--repo OWNER/NAME] [--dry-run] [--show-identifiers] [--i-understand-public]')
  const o: Options = { lines: 20, issue: false, repo: 'lazy-dinosaur/lazy-harness', dryRun: false }
  while (args.length) {
    const key = args.shift()!
    if (key === '--issue') o.issue = true
    else if (key === '--dry-run') o.dryRun = true
    else if (key === '--show-identifiers') o.showIdentifiers = true
    else if (key === '--i-understand-public') o.iUnderstandPublic = true
    else if (['--lines', '--out', '--repo'].includes(key)) {
      const value = args.shift()
      if (!value || value.startsWith('--')) throw Error('missing option value')
      if (key === '--lines') { if (!/^\d+$/.test(value) || +value < 1 || +value > 1000) throw Error('lines must be 1..1000'); o.lines = +value }
      if (key === '--out') o.out = value
      if (key === '--repo') o.repo = value
    } else throw Error('unknown report option')
  }
  if (!/^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(o.repo)) throw Error('repo must be OWNER/NAME')
  if (o.issue && o.showIdentifiers && !o.iUnderstandPublic) throw Error('--show-identifiers with --issue requires --i-understand-public')
  return o
}
const json = (v: unknown) => '```json\n' + JSON.stringify(v, null, 2) + '\n```'
export async function collectReport(root: string, lines = 20, options: { runner?: Runner; now?: number; home?: string; host?: string; os?: string; packageRoot?: string; settingsFile?: string; localRoot?: string; showIdentifiers?: boolean } = {}) {
  root = resolve(root)
  if (!Number.isSafeInteger(lines) || lines < 1 || lines > 1000) throw Error('lines must be 1..1000')
  const exec = options.runner ?? run, now = options.now ?? Date.now(), home = options.home ?? homedir()
  const command = (cmd: string, args: string[], cwd = root) => { const r = exec(cmd, args, cwd); return r.ok ? r.stdout.trim() : 'unavailable' }
  const configFile = await readMetadata(join(root, '.lazy-harness/monitoring-attach.json'), 65536)
  // Only this path and explicit observe state files are read; never auth, environment or sessions.
  let raw: any = {}, config: unknown = null, configNote = 'absent (default off)'
  if (configFile) {
    configNote = 'present'
    try { raw = JSON.parse(configFile.text); config = projectConfig(raw) } catch { configNote = 'present, invalid JSON (omitted)' }
  }
  const redact = options.showIdentifiers ? (v: any) => v : reportRedactor(root, raw?.catalog, options.host ?? hostname())
  if (config) config = redact(config)
  const setting = typeof raw?.observeLog === 'string' ? raw.observeLog : undefined
  const state = observeDirectory(root, setting)
  const snapshots = await readSessionSnapshots(state, now)
  const candidates: unknown[] = [], notes: string[] = []
  for (const offset of [1, 0]) {
    const date = new Date(now - offset * 86400000).toISOString().slice(0, 10)
    const file = await readMetadata(join(state, date + '.jsonl'))
    if (!file) continue
    for (const line of file.text.trim().split('\n').slice(-lines)) {
      if (!line) continue
      try { candidates.push(JSON.parse(line)) } catch { notes.push('Malformed observe row omitted.') }
    }
  }
  const projected = candidates.slice(-lines).map(projectObserve).filter((r): r is NonNullable<typeof r> => r !== null)
  const savedRoot = snapshots.find(s => s.snapshot.status.packageRoot)?.snapshot.status.packageRoot
  const pkg = await resolveReportPackage(root, options, savedRoot)
  const packageHead = pkg ? command('git', ['rev-parse', 'HEAD'], pkg.root) : 'not found'
  // `stale` is judged against the package this report resolved (what /reload would load), not merely the newest row.
  const installedHead = /^[a-f0-9]{40}$/.test(packageHead) ? packageHead.slice(0, 12) : undefined
  const sessions = sessionReport(projected, snapshots, now, redact, options.showIdentifiers, installedHead)
  const rows = sessions.rows
  const summary = summarize(rows), table = ['| Dimension | Value | Count |', '| --- | --- | ---: |']
  const cell = (s: string) => s.replace(/\|/g, '\\|').replace(/[\r\n]/g, ' ')
  for (const key of ['outcome', 'mode', 'errorClass'] as const) for (const [value, count] of summary[key]) table.push(`| ${key} | ${cell(value)} | ${count} |`)
  const host = options.showIdentifiers ? options.host ?? hostname() : await reportHostLabel(state, options.host ?? hostname()), date = new Date(now).toISOString().slice(0, 10)
  const head = command('git', ['rev-parse', 'HEAD'])
  const dirty = command('git', ['status', '--porcelain', '--untracked-files=normal'])
  const packageDirty = pkg ? command('git', ['status', '--porcelain', '--untracked-files=normal'], pkg.root) : 'unavailable'
  const submodule = pkg ? command('git', ['submodule', 'status', 'vendor/lazy-harness-monitoring'], pkg.root) || 'not found' : 'not found'
  const report = [`# Monitoring report`, '', `Host: ${host}`, `Date (UTC): ${date}`, `OS/arch: ${options.os ?? platform() + '/' + arch()}`, `Host project HEAD: ${head}`, `Host project dirty: ${dirty === 'unavailable' ? 'unknown' : Boolean(dirty)}`, '', '## lazy-harness package', '', `Package root: ${options.showIdentifiers ? pkg?.root ?? 'not found' : '<package-root>'}`, `Package git checkout: ${packageHead !== 'unavailable' && packageHead !== 'not found'}`, `Package HEAD: ${packageHead}`, `Package dirty: ${packageDirty === 'unavailable' ? 'unknown' : Boolean(packageDirty)}`, `Package version: ${pkg?.version ?? 'not found'}`, `Monitoring manifest version: ${pkg?.moduleVersion ?? 'not found'}`, '', '## Versions / pinned module', '', json({ bun: command('bun', ['--version']), node: command('node', ['--version']), pi: command('pi', ['--version']), submodule: options.showIdentifiers ? submodule : submodule.split(/\s+/).filter(Boolean)[0] ?? 'not found' }), '', '## Host-local config (allowlist only)', '', configNote, ...(config ? [json(config)] : []), '', '## Sessions', '', 'Budgets are per session; totals scale with open sessions. Rows and costs below are the selected sample, not lifetime totals. Package head `stale` means it differs from the installed package HEAD this report resolved (what /reload would load); if that is unavailable, from the newest timestamped head evidence. Not Git ancestry.', '', sessions.table, '', '## Per-session snapshots (allowlist only)', '', sessions.snapshotText, '', `## Recent observe rows (today/yesterday UTC, last ${lines} lines, v1 allowlist only)`, '', json(rows), ...new Set(notes), '', `## All sessions (sample) — Summary (${rows.length} projected rows; sample only, not lifetime totals)`, '', ...table, '', `Total model calls: ${summary.calls}`, `Reported USD: ${summary.usd ?? 'unknown'} (${summary.usdMissing} rows without reported cost)`, `Latency p50 / p95 (nearest-rank ms): ${summary.p50 ?? 'unknown'} / ${summary.p95 ?? 'unknown'}`, '', 'Offline collection only. No model calls. No conversation or record bodies collected.', options.showIdentifiers ? 'WARNING: Identifiers included; hostnames and catalog ids/paths may identify your project.' : 'Identifiers redacted by default; review metadata before sharing.', ''].join('\n')
  return { report: privacy(report, home), title: privacy(`monitoring report: ${host} ${date}`, home) }
}
export function issueCommand(repo: string, title: string, report: string, label: boolean) {
  return ['issue', 'create', '--repo', repo, '--title', title, '--body', report, ...(label ? ['--label', 'monitoring-report'] : [])]
}
export async function monitoringReport(args: string[], deps: { root?: string; runner?: Runner; print?: (s: string) => void; now?: number; home?: string; host?: string; os?: string; packageRoot?: string; settingsFile?: string; localRoot?: string; showIdentifiers?: boolean } = {}) {
  const o = parseArgs([...args]), root = deps.root ?? process.env.LAZY_HOST_ROOT ?? process.cwd(), exec = deps.runner ?? run, emit = deps.print ?? console.log
  const out = o.out ? resolve(process.env.LAZY_INVOCATION_CWD || process.cwd(), o.out) : undefined
  if (out) await assertOutsideGit(out)
  if (o.showIdentifiers) emit('WARNING: --show-identifiers includes host, catalog identifiers and local paths. Review before sharing.')
  const collected = await collectReport(root, o.lines, { ...deps, showIdentifiers: o.showIdentifiers })
  const target = privacy(`GitHub target: ${o.repo}`, deps.home ?? homedir())
  // Print the exact report and target BEFORE even a read-only GitHub lookup.
  emit(collected.report)
  if (o.issue) emit(target)
  if (out && !o.dryRun) { await writePrivate(out, collected.report); emit('Saved: ' + (o.showIdentifiers ? privacy(out, deps.home ?? homedir()) : '<report-output>')) }
  if (out && o.dryRun) emit('Would save: ' + (o.showIdentifiers ? privacy(out, deps.home ?? homedir()) : '<report-output>'))
  if (!o.issue) return
  if (o.dryRun) {
    emit('Dry run; no gh execution. Command argv (body is the exact report printed above):')
    emit(JSON.stringify(['gh', ...issueCommand(o.repo, collected.title, '<report printed above>', false)]))
    emit('At submission: add --label monitoring-report only if gh label list confirms it exists; otherwise omit.')
    return
  }
  const labels = exec('gh', ['label', 'list', '--repo', o.repo, '--search', 'monitoring-report', '--json', 'name', '--limit', '100'], root)
  let hasLabel = false
  try { hasLabel = labels.ok && JSON.parse(labels.stdout).some((l: any) => l.name === 'monitoring-report') } catch { /* missing label is not fatal */ }
  const result = exec('gh', issueCommand(o.repo, collected.title, collected.report, hasLabel), root)
  if (!result.ok) throw Error('gh issue create failed (details omitted for privacy); check gh auth status separately')
  emit(privacy(result.stdout.trim(), deps.home ?? homedir()))
}
if (import.meta.main) monitoringReport(process.argv.slice(2)).catch(() => { console.error('monitoring report failed: invalid options, unsafe path/input, credential pattern, or command failure. No sensitive details printed.'); process.exitCode = 1 })
