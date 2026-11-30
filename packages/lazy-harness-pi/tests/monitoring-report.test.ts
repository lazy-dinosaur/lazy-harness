import { afterEach, beforeEach, test, expect } from 'bun:test'

let reportEnv: NodeJS.ProcessEnv, reportHome: string
beforeEach(() => {
  reportEnv = { ...process.env }; reportHome = fixture()
  process.env.HOME = reportHome; process.env.XDG_CONFIG_HOME = join(reportHome, 'config')
  process.env.XDG_CACHE_HOME = join(reportHome, 'cache'); process.env.XDG_STATE_HOME = join(reportHome, 'state')
  process.env.PI_CODING_AGENT_DIR = join(reportHome, 'pi')
})
afterEach(() => { process.env = reportEnv; rmSync(reportHome, { recursive: true, force: true }) })
import { resolveReportPackage } from '../../../.lazy-harness/scripts/monitoring-report-package.ts'

test('#54 report separates host and runtime package checkout and projects manifest version only', async () => {
  const dir = fixture(), root = join(dir, 'host'), pkg = join(dir, 'installed')
  try {
    mkdirSync(root); mkdirSync(join(pkg, 'packages/lazy-harness-pi'), { recursive: true })
    mkdirSync(join(pkg, 'vendor/lazy-harness-monitoring'), { recursive: true })
    writeFileSync(join(pkg, 'packages/lazy-harness-pi/package.json'), JSON.stringify({ name: '@lazy-dinosaur/lazy-harness-pi', version: '0.1.0', secret: 'NEVER INCLUDE' }))
    writeFileSync(join(pkg, 'vendor/lazy-harness-monitoring/lazy-harness.module.json'), JSON.stringify({ version: '0.1.1', body: 'NEVER INCLUDE' }))
    mkdirSync(join(root, '.lazy-harness')); writeFileSync(join(root, '.lazy-harness/monitoring-attach.json'), JSON.stringify({ observeLog: join(dir, 'state') }))
    const state = observeDirectory(root, join(dir, 'state')); mkdirSync(state, { recursive: true })
    writeFileSync(join(state, 'status-latest.json'), JSON.stringify({ packageRoot: pkg }))
    const seen: string[] = []
    const runner: Runner = (cmd, args, cwd) => {
      if (cmd !== 'git') return fake(cmd, args, cwd)
      seen.push(cwd + ':' + args.join(' '))
      return { ok: true, stdout: args[0] === 'rev-parse' ? cwd === root ? 'host-head' : 'package-head' : args[0] === 'status' ? cwd === root ? ' M synthetic' : '' : ' 123456 vendor/lazy-harness-monitoring' }
    }
    const { report } = await collectReport(root, 20, { runner, home: dir, settingsFile: join(dir, 'absent') })
    expect(report).toContain('Host project HEAD: host-head'); expect(report).toContain('Host project dirty: true')
    expect(report).toContain('Package root: <package-root>'); expect(report).toContain('Package HEAD: package-head'); expect(report).toContain('Package dirty: false')
    expect(report).toContain('Package version: 0.1.0'); expect(report).toContain('Monitoring manifest version: 0.1.1')
    expect(report).not.toContain('NEVER INCLUDE'); expect(report).not.toContain('lazy-harness HEAD:')
    expect(seen).toContain(pkg + ':submodule status vendor/lazy-harness-monitoring')
    expect(seen).not.toContain(root + ':submodule status vendor/lazy-harness-monitoring')
    const settings = join(dir, 'settings.json'); writeFileSync(settings, JSON.stringify({ packages: [{ source: join(pkg, 'packages/lazy-harness-pi') }] }))
    expect((await resolveReportPackage(root, { settingsFile: settings, home: dir, localRoot: root }))?.root).toBe(pkg)
    expect(await resolveReportPackage(root, { settingsFile: join(dir, 'absent'), home: dir, localRoot: root })).toBeUndefined()
  } finally { rmSync(dir, { recursive: true, force: true }) }
})

import { mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, symlinkSync, writeFileSync, realpathSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { projectConfig, projectObserve, projectStatus, privacy, summarize } from '../../../.lazy-harness/scripts/monitoring-report-data.ts'
import { assertOutsideGit, observeDirectory, writePrivate } from '../../../.lazy-harness/scripts/monitoring-private-state.ts'
import { collectReport, monitoringReport, parseArgs, type Runner } from '../../../.lazy-harness/scripts/monitoring-report.ts'
import { notifyMonitoringStatus } from '../extensions/lazy-harness/monitoring/status-save.ts'
import { installOptionalMonitoring } from '../extensions/lazy-harness/monitoring/load.ts'

const row = { schema: 'lazy-harness-observe/v1', time: '2026-11-14T12:00:00.000Z', outcome: 'judged', decisionMode: 'skip', modelCalls: 1, reportedUsd: .001, latencyMs: 100, selectedDocuments: [{ id: 'synthetic', version: 'abc', body: 'NEVER INCLUDE' }], compaction: { kept: 1, withinBudget: true, body: 'NEVER INCLUDE' }, budgetRemaining: { calls: 0, usd: 0, tokens: 0, body: 'NEVER INCLUDE' }, conversation: 'NEVER INCLUDE' }
const fixture = () => realpathSync(mkdtempSync(join(tmpdir(), 'lh-report-')))
const fake: Runner = (cmd, args) => ({ ok: cmd !== 'pi', stdout: cmd === 'git' ? args[0] === 'rev-parse' ? '983796570cb5b30ddc181d1ad5c7458fc657c9d9' : args[0] === 'status' ? '' : ' 659cdc782bef43fd77a79bbc5e77a16ad61d22ab vendor/lazy-harness-monitoring' : cmd === 'bun' ? '1.3.14' : 'v24.0.0' })
test('v1 nested allowlist drops extras and unknown schemas; status also reprojects', () => {
  expect(JSON.stringify(projectObserve(row))).not.toContain('NEVER INCLUDE')
  expect(projectObserve({ ...row, schema: 'future' })).toBeNull()
  expect(JSON.stringify(projectStatus({ conversation: 'NEVER INCLUDE', budget: { used: { calls: 1, prompt: 'NEVER INCLUDE' } }, lastOutcomes: [row] }))).not.toContain('NEVER INCLUDE')
})
test('config projection exposes only permitted fields and numeric budget', () => {
  expect(projectConfig({ references: { stage: 'observe', secret: 'NO' }, catalog: [{ id: 'x', path: '.lazy-harness/spec/x.md', body: 'NO' }], readFormat: 'unknown', observeLog: '/private', apiKey: 'NO', budget: { maxCalls: 2, maxReservedUsd: .01, timeoutMs: 'secret', other: 9 } })).toEqual({ stage: 'observe', catalog: [{ id: 'x', path: '.lazy-harness/spec/x.md' }], readFormat: 'unknown', budget: { maxCalls: 2, maxReservedUsd: .01 } })
})
test('redacts home paths, strips terminal controls and refuses credential patterns without echoing', () => {
  expect(privacy('/Users/synthetic/repo /Users/synthetic/a\u001b', '/Users/synthetic')).toBe('~/repo ~/a')
  for (const credential of ['sk-test', 'ghp_test', 'Bearer test', 'api_key=test', '-----BEGIN RSA PRIVATE KEY-----', '-----BEGIN PRIVATE KEY-----', 'github_pat_test']) expect(() => privacy(credential, '/Users/synthetic')).toThrow('credential pattern')
})
test('private output refuses normal/linked/nested Git worktrees and symlinks', async () => {
  const dir = fixture()
  try {
    for (const linked of [false, true]) {
      const repo = join(dir, String(linked)); mkdirSync(repo)
      if (linked) writeFileSync(join(repo, '.git'), 'gitdir: /synthetic')
      else mkdirSync(join(repo, '.git'))
      await expect(writePrivate(join(repo, 'new/report.md'), 'safe')).rejects.toThrow('Git')
    }
    symlinkSync(dir, join(dir, 'link'))
    await expect(assertOutsideGit(join(dir, 'link/out.md'))).rejects.toThrow('symlink')
    await writePrivate(join(dir, 'state/out.md'), 'safe')
    expect(statSync(join(dir, 'state/out.md')).mode & 0o777).toBe(0o600)
  } finally { rmSync(dir, { recursive: true, force: true }) }
})
test('status report preserves readiness booleans but drops unknown fields', () => {
  const s = projectStatus({ attached: true, paused: false, rebuilding: true, ready: false, body: 'NEVER INCLUDE' })
  expect(s).toMatchObject({ attached: true, paused: false, rebuilding: true, ready: false })
  expect(s).not.toHaveProperty('body')
})
test('plain status unchanged; explicit --save writes same JSON 0600 in 0700 external directory; errors advisory', async () => {
  const dir = fixture(), notices: string[] = [], ui = { notify: (s: string) => { notices.push(s) } }, status = { attached: false, stage: 'observe', reason: 'synthetic' }
  try {
    await notifyMonitoringStatus('status', ui, join(dir, 'project'), join(dir, 'state'), () => status)
    expect(notices).toEqual([JSON.stringify(status, null, 2)])
    await notifyMonitoringStatus('status --save', ui, join(dir, 'project'), join(dir, 'state'), () => status)
    const state = observeDirectory(join(dir, 'project'), join(dir, 'state')), path = join(state, 'status-latest.json')
    expect(JSON.parse(readFileSync(path, 'utf8'))).toEqual(status)
    expect(statSync(path).mode & 0o777).toBe(0o600)
    expect(statSync(state).mode & 0o777).toBe(0o700)
    expect(notices.at(-1)).toContain(path)
    mkdirSync(join(dir, 'project')); mkdirSync(join(dir, 'project/.git'))
    await notifyMonitoringStatus('status --save', ui, join(dir, 'project'), join(dir, 'project/state'), () => status)
    expect(notices.at(-1)).toContain('save failed')
  } finally { rmSync(dir, { recursive: true, force: true }) }
})
test('unavailable bootstrap status --save works without loading vendor or model', async () => {
  const dir = fixture(), commands = new Map<string, any>(), notices: string[] = []
  try {
    mkdirSync(join(dir, '.lazy-harness'))
    writeFileSync(join(dir, '.lazy-harness/monitoring-attach.json'), JSON.stringify({ references: { stage: 'observe' }, observeLog: join(dir, 'state') }))
    installOptionalMonitoring({ registerCommand: (n: string, s: any) => commands.set(n, s), on() {} } as any, dir, async () => { throw Error('must not load for status') })
    await commands.get('monitoring').handler('status --save', { ui: { notify: (s: string) => notices.push(s) } })
    const saved = join(observeDirectory(dir, join(dir, 'state')), 'status-latest.json')
    expect(JSON.parse(readFileSync(saved, 'utf8')).reason).toBe('no_catalog_documents')
  } finally { rmSync(dir, { recursive: true, force: true }) }
})
test('synthetic collector uses today/yesterday, bounded tail, stale snapshot and no gh in dry-run', async () => {
  const dir = fixture(), root = join(dir, 'project'), stateBase = join(dir, 'state'), printed: string[] = [], commands: string[] = []
  try {
    mkdirSync(join(root, '.lazy-harness'), { recursive: true })
    writeFileSync(join(root, '.lazy-harness/monitoring-attach.json'), JSON.stringify({ references: { stage: 'observe' }, catalog: [], observeLog: stateBase }))
    const state = observeDirectory(root, stateBase); mkdirSync(state, { recursive: true })
    writeFileSync(join(state, '2026-11-13.jsonl'), JSON.stringify({ ...row, outcome: 'skipped', modelCalls: 0 }) + '\n')
    writeFileSync(join(state, '2026-11-14.jsonl'), JSON.stringify(row) + '\n')
    writeFileSync(join(state, '2026-11-12.jsonl'), JSON.stringify({ ...row, outcome: 'failed' }) + '\n')
    writeFileSync(join(state, 'status-latest.json'), JSON.stringify({ stage: 'observe', attached: true, body: 'NEVER INCLUDE', log: { path: '/Users/synthetic/state/file' } }))
    const runner: Runner = (cmd, args, cwd) => { commands.push(cmd); if (cmd === 'gh') throw Error('no gh permitted'); return fake(cmd, args, cwd) }
    await monitoringReport(['report', '--issue', '--dry-run', '--lines', '2'], { root, runner, print: s => printed.push(s), now: Date.parse('2026-11-14T12:00:00Z'), home: '/Users/synthetic', host: 'synthetic-mac', os: 'darwin/arm64' })
    const result = printed.join('\n')
    expect(commands).not.toContain('gh'); expect(result).toContain('GitHub target: lazy-dinosaur/lazy-harness')
    expect(result).toContain('"issue","create"'); expect(result).toContain('Snapshot age:'); expect(result).toContain('<observe-log>'); expect(result).not.toContain('~/state/file')
    expect(result).toContain('Summary (2 projected rows'); expect(result).not.toContain('NEVER INCLUDE'); expect(result).toContain('unavailable')
    const one = await collectReport(root, 1, { runner, now: Date.parse('2026-11-14T12:00:00Z') })
    expect(one.report).toContain('Summary (1 projected rows')
    // The optional synthetic sample is written only outside Git, never committed.
    if (process.env.LH_SYNTHETIC_REPORT_OUT) await writePrivate(process.env.LH_SYNTHETIC_REPORT_OUT, printed[0])
  } finally { rmSync(dir, { recursive: true, force: true }) }
})
test('summary nearest-rank percentiles and reported cost unknowns', () => {
  const s = summarize([{ outcome: 'judged', decisionMode: 'skip', modelCalls: 1, reportedUsd: .1, latencyMs: 10 }, { outcome: 'skipped', modelCalls: 0, reportedUsd: null, latencyMs: 100 }])
  expect([s.calls, s.usd, s.usdMissing, s.p50, s.p95]).toEqual([1, .1, 1, 10, 100])
})
test('report is private by default, stable salted host, short hashes, explicit opt-in and public consent', async () => {
  const dir = fixture(), root = join(dir, 'project'), base = join(dir, 'observe')
  try {
    mkdirSync(join(root, '.lazy-harness/ssot'), { recursive: true })
    writeFileSync(join(root, '.lazy-harness/ssot/private-fixture.md'), 'offline bytes')
    writeFileSync(join(root, '.lazy-harness/monitoring-attach.json'), JSON.stringify({ references: { stage: 'observe' }, observeLog: base, catalog: [{ id: 'ssot:private-fixture', path: '.lazy-harness/ssot/private-fixture.md' }] }))
    const state = observeDirectory(root, base); mkdirSync(state, { recursive: true })
    writeFileSync(join(state, 'status-latest.json'), JSON.stringify({ packageRoot: '/private/installed-package', reason: 'failure:ssot:private-fixture', configReason: 'private-fixture-machine', scope: { sessionIdHash: 'a'.repeat(64) }, catalog: { documents: [{ id: 'ssot:private-fixture', version: 'b'.repeat(64) }] }, log: { path: '/private/observe.jsonl' } }))
    const deps = { runner: fake, host: 'private-fixture-machine', settingsFile: join(dir, 'absent'), localRoot: root }
    const first = await collectReport(root, 20, deps), second = await collectReport(root, 20, deps)
    expect(first.title).toBe(second.title)
    expect(first.report).toContain('Host: host-'); expect(first.report).toContain('"id": "doc-1"')
    expect(first.report).toContain('"bytes": 13'); expect(first.report).toContain('"layer": "ssot"')
    expect(first.report).toContain('aaaaaaaa'); expect(first.report).not.toContain('a'.repeat(9))
    for (const secret of ['private-fixture-machine', 'private-fixture.md', 'ssot:private-fixture', '/private/', '~/', dir, 'b'.repeat(64)]) expect(first.report + first.title).not.toContain(secret)
    expect(statSync(join(state, 'report-salt')).mode & 0o777).toBe(0o600)
    const printed: string[] = []
    await monitoringReport(['report', '--show-identifiers'], { root, ...deps, print: s => printed.push(s) })
    expect(printed[0]).toContain('WARNING'); expect(printed.join('\n')).toContain('private-fixture-machine'); expect(printed.join('\n')).toContain('ssot:private-fixture')
    const before = printed.length
    await expect(monitoringReport(['report', '--show-identifiers', '--issue'], { root, ...deps, print: s => printed.push(s) })).rejects.toThrow('--i-understand-public')
    expect(printed.length).toBe(before)
    expect(parseArgs(['report', '--show-identifiers', '--issue', '--i-understand-public']).showIdentifiers).toBe(true)
  } finally { rmSync(dir, { recursive: true, force: true }) }
})
test('strict CLI validation', () => {
  for (const a of [['report', '--lines', '-1'], ['report', '--lines', '0'], ['report', '--lines', '1001'], ['report', '--repo', 'bad'], ['report', '--out'], ['oops'], ['report', '--unknown']]) expect(() => parseArgs(a)).toThrow()
})
