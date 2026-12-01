import { spawnSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { HARNESS_PACKAGE_ROOT } from './package-root.ts'

let cached: Readonly<{ packageHead?: string; packageVersion?: string; monitoringManifestVersion?: string }> | undefined
/** Resolve once per process, at composition/save, never once per observed input. No model access. */
export function monitoringProvenance() {
  if (cached) return cached
  const version = (path: string) => {
    try { const v = JSON.parse(readFileSync(join(HARNESS_PACKAGE_ROOT, path), 'utf8')).version; return typeof v === 'string' && /^[a-zA-Z0-9.+_-]{1,64}$/.test(v) ? v : undefined } catch { return undefined }
  }
  const git = spawnSync('git', ['rev-parse', '--short=12', 'HEAD'], { cwd: HARNESS_PACKAGE_ROOT, encoding: 'utf8', timeout: 1000, maxBuffer: 4096, stdio: ['ignore', 'pipe', 'ignore'] })
  const head = git.status === 0 ? git.stdout.trim() : ''
  cached = Object.freeze({ packageHead: /^[a-f0-9]{12}$/.test(head) ? head : undefined, packageVersion: version('packages/lazy-harness-pi/package.json'), monitoringManifestVersion: version('vendor/lazy-harness-monitoring/lazy-harness.module.json') })
  return cached
}
