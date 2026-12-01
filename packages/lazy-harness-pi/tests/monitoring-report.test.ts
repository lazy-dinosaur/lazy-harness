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

import { mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, symlinkSync, writeFileSync, realpathSync, readdirSync, utimesSync, linkSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { projectConfig, projectObserve, projectStatus, privacy, summarize } from '../../../.lazy-harness/scripts/monitoring-report-data.ts'
import { assertOutsideGit, observeDirectory, writePrivate } from '../../../.lazy-harness/scripts/monitoring-private-state.ts'
import { collectReport, monitoringReport, parseArgs, type Runner } from '../../../.lazy-harness/scripts/monitoring-report.ts'
import { observationHash } from '../extensions/lazy-harness/monitoring/observe-log.ts'
import { readSessionSnapshots, saveSessionSnapshot, retireSessionSnapshot, STATUS_RETENTION_MS } from '../../../.lazy-harness/scripts/monitoring-session-state.ts'
import { sessionReport } from '../../../.lazy-harness/scripts/monitoring-report-sessions.ts'
import { createStatusSaver, notifyMonitoringStatus } from '../extensions/lazy-harness/monitoring/status-save.ts'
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
test('plain status unchanged; explicit --save writes projected session snapshot 0600 in 0700 external directory; errors advisory', async () => {
  const dir = fixture(), notices: string[] = [], ui = { notify: (s: string) => { notices.push(s) } }, status = { attached: false, stage: 'observe', reason: 'synthetic', scope: { sessionIdHash: 'd'.repeat(64) } }
  try {
    await notifyMonitoringStatus('status', ui, join(dir, 'project'), join(dir, 'state'), () => status)
    expect(notices).toEqual([JSON.stringify(status, null, 2)])
    await notifyMonitoringStatus('status --save', ui, join(dir, 'project'), join(dir, 'state'), () => status)
    const state = observeDirectory(join(dir, 'project'), join(dir, 'state')), path = join(state, 'status-' + 'd'.repeat(16) + '.json')
    expect(JSON.parse(readFileSync(path, 'utf8'))).toMatchObject({ sessionIdHash: 'd'.repeat(64), status })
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
    await commands.get('monitoring').handler('status --save', { sessionManager: { getSessionId: () => 'synthetic-session' }, ui: { notify: (s: string) => notices.push(s) } })
    const saved = join(observeDirectory(dir, join(dir, 'state')), 'status-' + observationHash('synthetic-session').slice(0, 16) + '.json')
    expect(JSON.parse(readFileSync(saved, 'utf8')).status.reason).toBe('no_catalog_documents')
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
    expect(first.report).toContain('session-unknown'); expect(first.report).not.toContain('a'.repeat(8))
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
test('session publication: private naming, bounded retention, legacy read, safe links and independent concurrent sessions', async () => {
  const dir = fixture(), now = Date.now(), state = join(dir, 'snapshots')
  const snapshot = (n: number) => ({ savedAt: new Date(now).toISOString(), sessionIdHash: observationHash(String(n)), packageHead: '123456789abc', packageVersion: '0.1.0', monitoringManifestVersion: '0.1.1', status: projectStatus({ attached: true, prompt: 'NEVER INCLUDE' }) })
  try {
    mkdirSync(state)
    const expired = join(state, 'status-' + 'f'.repeat(16) + '.json')
    writeFileSync(expired, '{}'); utimesSync(expired, new Date(now - STATUS_RETENTION_MS - 1000), new Date(now - STATUS_RETENTION_MS - 1000))
    writeFileSync(join(state, 'status-latest.json'), JSON.stringify({ attached: true, scope: { sessionIdHash: 'e'.repeat(64) } }))
    writeFileSync(join(state, 'unrelated.json'), 'preserve')
    await Promise.all(Array.from({ length: 20 }, (_, n) => saveSessionSnapshot(state, snapshot(n), now)))
    const files = readdirSync(state).filter(f => /^status-[a-f0-9]{16}\.json$/.test(f))
    expect(files).toHaveLength(16); expect(files).not.toContain(expired.split('/').at(-1)!)
    for (const file of files) {
      const text = readFileSync(join(state, file), 'utf8'), s = JSON.parse(text)
      expect(file).toBe(`status-${s.sessionIdHash.slice(0, 16)}.json`)
      expect(statSync(join(state, file)).mode & 0o777).toBe(0o600)
      expect(text).not.toContain('NEVER INCLUDE')
    }
    expect(statSync(state).mode & 0o777).toBe(0o700)
    expect(readFileSync(join(state, 'unrelated.json'), 'utf8')).toBe('preserve')
    const saved = await readSessionSnapshots(state, now)
    expect(saved.filter(s => !s.legacy)).toHaveLength(16)
    expect(saved.find(s => s.legacy)?.snapshot.sessionIdHash).toBe('session-unknown')
    const victim = snapshot(30), path = join(state, `status-${victim.sessionIdHash.slice(0, 16)}.json`), target = join(dir, 'target')
    writeFileSync(target, 'untouched'); symlinkSync(target, path)
    await expect(saveSessionSnapshot(state, victim, now)).rejects.toThrow('symlink')
    expect(readFileSync(target, 'utf8')).toBe('untouched')
    rmSync(path); linkSync(target, path)
    await expect(saveSessionSnapshot(state, victim, now)).rejects.toThrow('unsafe')
    expect(readFileSync(target, 'utf8')).toBe('untouched')
  } finally { rmSync(dir, { recursive: true, force: true }) }
})
test('retention stale-scan cannot erase a refreshed session snapshot', async () => {
  const dir = fixture(), name = 'status-' + 'a'.repeat(16) + '.json', path = join(dir, name)
  try {
    await writePrivate(path, 'old', true)
    const old = statSync(path), entry = { name, ino: old.ino, mtimeMs: old.mtimeMs }
    await writePrivate(path, 'fresh', true)
    await retireSessionSnapshot(dir, entry)
    expect(readFileSync(path, 'utf8')).toBe('fresh')
    expect(statSync(path).nlink).toBe(1)
    expect(statSync(path).mode & 0o777).toBe(0o600)
    const current = statSync(path)
    await retireSessionSnapshot(dir, { name, ino: current.ino, mtimeMs: current.mtimeMs })
    expect(readdirSync(dir)).toEqual([])
  } finally { rmSync(dir, { recursive: true, force: true }) }
})
test('separate processes publish different session files without clobbering and converge to the 16-file cap', async () => {
  const dir = fixture(), module = new URL('../../../.lazy-harness/scripts/monitoring-session-state.ts', import.meta.url).pathname
  try {
    const children = [0, 1, 2, 3].map(worker => {
      const script = `import { saveSessionSnapshot } from ${JSON.stringify(module)}; import { createHash } from 'node:crypto'; for (let n = 0; n < 6; n++) { const hash = createHash('sha256').update(${JSON.stringify(String(worker))} + ':' + n).digest('hex'); await saveSessionSnapshot(${JSON.stringify(dir)}, { savedAt: new Date().toISOString(), sessionIdHash: hash, status: { counters: { framesSeen: n } } }); }`
      return Bun.spawn([process.execPath, '-e', script], { cwd: dir, stdout: 'pipe', stderr: 'pipe' })
    })
    const results = await Promise.all(children.map(async child => ({ code: await child.exited, error: await new Response(child.stderr).text() })))
    expect(results).toEqual(results.map(() => ({ code: 0, error: '' })))
    const saved = await readSessionSnapshots(dir)
    expect(saved).toHaveLength(16)
    expect(new Set(saved.map(s => s.snapshot.sessionIdHash)).size).toBe(16)
    for (const s of saved) expect(s.snapshot.status.counters.framesSeen).toBeGreaterThanOrEqual(0)
    expect(readdirSync(dir).filter(f => f.startsWith('.monitoring-'))).toHaveLength(0)
  } finally { rmSync(dir, { recursive: true, force: true }) }
})
test('automatic saver: fake-clock 60s throttle, explicit bypass, rollback, no blocking and best-effort shutdown/failures', async () => {
  let now = 100000, writes = 0, captures = 0
  const hash = 'c'.repeat(64), received: any[] = []
  const saver = createStatusSaver('/synthetic', undefined, () => { captures++; return { attached: true, scope: { sessionIdHash: hash }, prompt: 'NEVER INCLUDE' } }, { now: () => now, provenance: () => ({ packageHead: '123456789abc' }), save: async (_dir, s) => { writes++; received.push(s); return 'synthetic-path' } })
  expect(saver.boundary()).toBeUndefined(); expect(writes).toBe(0)
  saver.boundary(); now += 59999; saver.boundary(); await saver.idle()
  expect(writes).toBe(1); expect(captures).toBe(1)
  now++; saver.boundary(); await saver.idle(); expect(writes).toBe(2)
  await saver.save(); expect(writes).toBe(3)
  now -= 1000; saver.boundary(); await saver.idle(); expect(writes).toBe(3)
  saver.boundary(hash, true); await saver.idle(); expect(writes).toBe(4)
  expect(received[0]).toMatchObject({ sessionIdHash: hash, packageHead: '123456789abc' })
  expect(JSON.stringify(received)).not.toContain('NEVER INCLUDE')
  const fail = createStatusSaver('/synthetic', undefined, () => ({}), { provenance: () => ({}), save: async () => { throw Error('offline failure') } })
  expect(() => fail.boundary(hash, true)).not.toThrow(); await fail.idle()
  const captureFail = createStatusSaver('/synthetic', undefined, () => { throw Error('capture failure') }, { provenance: () => ({}) })
  expect(() => captureFail.boundary(hash, true)).not.toThrow(); await captureFail.idle()
})
test('stale is judged against the installed package HEAD, not the newest row (old window writing last)', async () => {
  const { sessionReport } = await import('../../../.lazy-harness/scripts/monitoring-report-sessions.ts')
  const NEW = 'fa0411433cd1', OLD = 'f005da662d9a', now = Date.now(), at = (s: number) => new Date(now - s * 1000).toISOString()
  const rows = [{ ...row, time: at(30), sessionIdHash: '1'.repeat(64), packageHead: NEW }, { ...row, time: at(5), sessionIdHash: '2'.repeat(64), packageHead: OLD }]
  const line = (t: string, s: string) => t.split('\n').find(l => l.startsWith('| ' + s + ' '))!
  const installed = sessionReport(rows, [], now, (v: any) => v, false, NEW).table
  expect(line(installed, 's-1')).toContain(`| ${NEW} |`); expect(line(installed, 's-2')).toContain(`| ${OLD} stale |`)
  const fallback = sessionReport(rows, [], now, (v: any) => v, false, undefined).table
  expect(line(fallback, 's-1')).toContain(`| ${NEW} stale |`)
})
test('three-session report: stale head, source gap, missing snapshot, labels and opt-in hash truncation', async () => {
  const dir = fixture(), root = join(dir, 'host'), base = join(dir, 'observe'), now = Date.now(), hashes = ['1'.repeat(64), '2'.repeat(64), '3'.repeat(64)]
  try {
    mkdirSync(join(root, '.lazy-harness'), { recursive: true })
    writeFileSync(join(root, '.lazy-harness/monitoring-attach.json'), JSON.stringify({ observeLog: base }))
    const state = observeDirectory(root, base); mkdirSync(state, { recursive: true })
    const rows = [
      { ...row, time: new Date(now - 40000).toISOString(), sessionIdHash: hashes[0], packageHead: 'aaaaaaaabbbb', decisionMode: 'run' },
      { ...row, time: new Date(now - 30000).toISOString(), sessionIdHash: hashes[1], packageHead: 'ccccccccdddd', outcome: 'skipped', decisionMode: null, modelCalls: 0, errorClass: 'source_gap:frame_unavailable' },
      { ...row, time: new Date(now - 20000).toISOString(), sessionIdHash: hashes[2], packageHead: 'ccccccccdddd', decisionMode: 'defer' },
    ]
    writeFileSync(join(state, new Date(now).toISOString().slice(0, 10) + '.jsonl'), rows.map(r => JSON.stringify(r)).join('\n') + '\n')
    for (const n of [0, 1]) await saveSessionSnapshot(state, { savedAt: new Date(now - (n === 0 ? 35000 : 25000)).toISOString(), sessionIdHash: hashes[n], packageHead: n === 0 ? 'aaaaaaaabbbb' : 'ccccccccdddd', status: projectStatus({ attached: true, ready: true, rebuilding: false, reason: 'source_gap_recovered', scope: { sessionIdHash: hashes[n] }, counters: { framesSeen: 10, sourceGaps: n, sourceGapRecoveries: n }, window: { state: 'running', lastReason: 'accepted' }, budget: { used: { calls: 1 }, remaining: { calls: 9 } } }) }, now)
    const deps = { runner: fake, now, host: 'synthetic-private-host', home: dir, localRoot: root, settingsFile: join(dir, 'absent') }
    const { report } = await collectReport(root, 20, deps)
    expect(report).toContain('## Sessions'); expect(report).toContain('## All sessions (sample)')
    expect(report).toContain('Budgets are per session; totals scale with open sessions')
    expect(report).toContain('| s-1 | aaaaaaaabbbb stale |'); expect(report).toContain('| s-2 | ccccccccdddd |'); expect(report).toContain('| s-3 | ccccccccdddd |')
    const table = report.split('## Sessions')[1].split('## Per-session snapshots')[0]
    expect(table.split('\n').find(l => l.startsWith('| s-1'))).toContain('| 1 | 1/0/0 | 0 | 0 | 0 | 1 |')
    expect(table.split('\n').find(l => l.startsWith('| s-2'))).toContain('| 1 | 0/0/0 | 1 | 0 | 1 | 0 |')
    expect(table.split('\n').find(l => l.startsWith('| s-3'))).toContain('no snapshot')
    expect(report).toContain('"session": "s-3"')
    for (const hash of hashes) expect(report).not.toContain(hash.slice(0, 8))
    const explicit = (await collectReport(root, 20, { ...deps, showIdentifiers: true })).report
    for (const hash of hashes) { expect(explicit).toContain(hash.slice(0, 8)); expect(explicit).not.toContain(hash.slice(0, 9)) }
    if (process.env.LH_SYNTHETIC_REPORT_OUT) await writePrivate(process.env.LH_SYNTHETIC_REPORT_OUT, report)
    // Missing old-row provenance remains visibly unknown, and snapshot-only sessions are included.
    const extra = sessionReport([projectObserve({ ...row, sessionIdHash: hashes[2] })!], await readSessionSnapshots(state, now), now, v => v)
    expect(extra.table).toContain('| s-1 | unknown |'); expect(extra.table.split('\n').filter(l => /^\| s-/.test(l))).toHaveLength(3)
  } finally { rmSync(dir, { recursive: true, force: true }) }
})
test('snapshot display bounds: newest eight plus legacy; every snapshot-only session gets a table row', () => {
  const now = Date.now()
  const snapshots = Array.from({ length: 12 }, (_, n) => ({ mtimeMs: now - n * 1000, snapshot: { savedAt: new Date(now - n * 1000).toISOString(), sessionIdHash: observationHash(String(n)), status: projectStatus({ framesSeen: n, scope: { sessionIdHash: observationHash(String(n)) } }) } }))
  const legacy = { legacy: true, mtimeMs: now, snapshot: { savedAt: new Date(now).toISOString(), sessionIdHash: 'session-unknown', status: projectStatus({ scope: { sessionIdHash: 'e'.repeat(64) } }) } }
  const result = sessionReport([], [...snapshots, legacy], now, v => v)
  expect(result.table.split('\n').filter(l => l.startsWith('| s-'))).toHaveLength(12)
  expect(result.snapshotText.split('\n').filter(l => l.startsWith('### s-'))).toHaveLength(8)
  expect(result.snapshotText).toContain('### session-unknown (legacy)')
  expect(result.snapshotText).toContain('### s-1'); expect(result.snapshotText).not.toContain('### s-9')
  for (const s of snapshots) expect(result.snapshotText + result.table).not.toContain(s.snapshot.sessionIdHash.slice(0, 8))
  expect(result.snapshotText).not.toContain('eeeeeeee')
})
test('strict CLI validation', () => {
  for (const a of [['report', '--lines', '-1'], ['report', '--lines', '0'], ['report', '--lines', '1001'], ['report', '--repo', 'bad'], ['report', '--out'], ['oops'], ['report', '--unknown']]) expect(() => parseArgs(a)).toThrow()
})
