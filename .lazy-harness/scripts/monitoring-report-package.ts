import { homedir } from 'node:os'
import { dirname, isAbsolute, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { readMetadata } from './monitoring-private-state.ts'

/** Read only bounded package/settings metadata; never import extensions, auth or model clients. */
export async function resolveReportPackage(host: string, options: { home?: string; packageRoot?: string; settingsFile?: string; localRoot?: string } = {}, savedRoot?: unknown) {
  const home = options.home ?? homedir()
  const candidates: string[] = []
  const add = (value: unknown, base = home) => {
    if (typeof value !== 'string' || value.startsWith('npm:') || value.startsWith('git:')) return
    const path = resolve(base, value.startsWith('~/') ? join(home, value.slice(2)) : value)
    candidates.push(path.endsWith('/packages/lazy-harness-pi') ? resolve(path, '../..') : path)
  }
  if (options.packageRoot) add(options.packageRoot)
  if (typeof savedRoot === 'string' && isAbsolute(savedRoot)) add(savedRoot)
  // Local settings override global settings, just as Pi's package registration does.
  for (const file of [join(host, '.pi/settings.json'), options.settingsFile ?? join(process.env.PI_CODING_AGENT_DIR || join(home, '.pi/agent'), 'settings.json')]) {
    try {
      const text = await readMetadata(file, 65536)
      const packages = text && JSON.parse(text.text).packages
      if (Array.isArray(packages)) for (const entry of packages) {
        const source = typeof entry === 'string' ? entry : entry?.source
        if (typeof source === 'string' && /(?:^|\/)lazy-harness-pi\/?$/.test(source)) add(source.replace(/\/$/, ''), dirname(file))
      }
    } catch { /* unavailable settings are not evidence of a package */ }
  }
  add(options.localRoot ?? fileURLToPath(new URL('../..', import.meta.url)))
  add(join(process.env.XDG_CACHE_HOME || join(home, '.cache'), 'lazy-harness/source'))
  for (const root of [...new Set(candidates)]) {
    try {
      const text = await readMetadata(join(root, 'packages/lazy-harness-pi/package.json'), 65536)
      const pkg = text && JSON.parse(text.text)
      if (pkg?.name !== '@lazy-dinosaur/lazy-harness-pi') continue
      const manifest = await readMetadata(join(root, 'vendor/lazy-harness-monitoring/lazy-harness.module.json'), 65536)
      let moduleVersion: unknown
      try { moduleVersion = manifest && JSON.parse(manifest.text).version } catch { /* invalid manifest */ }
      return { root, version: typeof pkg.version === 'string' ? pkg.version : 'unavailable', moduleVersion: typeof moduleVersion === 'string' ? moduleVersion : 'unavailable' }
    } catch { /* unreadable candidates are not found */ }
  }
  return undefined
}
