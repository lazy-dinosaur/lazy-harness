import { createHash } from 'node:crypto'
import type { saveSessionSnapshot } from '../../../../../.lazy-harness/scripts/monitoring-session-state.ts'
import { monitoringProvenance } from './provenance.ts'

export const STATUS_INTERVAL_MS = 60000
/** One bounded queue per owner. Capture synchronously, reserve throttle before starting I/O, sink every failure. */
export function createStatusSaver(root: string, setting: false | string | undefined, status: () => unknown, options: { now?: () => number; save?: typeof saveSessionSnapshot; provenance?: () => ReturnType<typeof monitoringProvenance> } = {}) {
  const now = options.now ?? Date.now
  const provenance = (options.provenance ?? monitoringProvenance)()
  let lastAuto = -Infinity, pending: Promise<unknown> = Promise.resolve(), queued = 0
  function enqueue(sessionIdHash?: string) {
    const raw = status(), at = now()
    const hash = sessionIdHash ?? (raw as { scope?: { sessionIdHash?: string } })?.scope?.sessionIdHash
    if (typeof hash !== 'string' || !/^[a-f0-9]{64}$/.test(hash)) throw Error('session hash unavailable')
    if (queued >= 4) return Promise.reject(Error('status queue full'))
    queued++
    const work = pending.then(async () => {
      // Lazy imports keep absent/off installations loadable without the source script tree.
      const [{ observeDirectory }, { projectStatus }, { saveSessionSnapshot }] = await Promise.all([
        import('../../../../../.lazy-harness/scripts/monitoring-private-state.ts'),
        import('../../../../../.lazy-harness/scripts/monitoring-report-data.ts'),
        import('../../../../../.lazy-harness/scripts/monitoring-session-state.ts'),
      ])
      return (options.save ?? saveSessionSnapshot)(observeDirectory(root, setting), { savedAt: new Date(at).toISOString(), sessionIdHash: hash, ...provenance, status: projectStatus(raw) }, at)
    })
    pending = work.catch(() => {}).finally(() => { queued-- })
    return work
  }
  return {
    save: enqueue,
    boundary(hash?: string, shutdown = false) {
      try {
        const at = now()
        if (!shutdown && at - lastAuto < STATUS_INTERVAL_MS) return
        lastAuto = at
        void enqueue(hash).catch(() => { /* best-effort; never reject into Pi */ })
      } catch { /* capture/status/clock failures are advisory too */ }
    },
    async idle() { await pending },
  }
}
export const statusSessionHash = (ctx: { sessionManager?: { getSessionId?: () => string } }) => {
  const id = ctx.sessionManager?.getSessionId?.()
  return id ? createHash('sha256').update(id).digest('hex') : undefined
}
/** Plain status is unchanged. Explicit saves bypass the automatic throttle and await atomic publication. */
export async function notifyMonitoringStatus(args: string, ui: { notify: (message: string, level: 'info' | 'warning') => void }, root: string, setting: false | string | undefined, status: () => unknown, saver?: ReturnType<typeof createStatusSaver>, sessionIdHash?: string) {
  const value = args.trim()
  if (value && value !== 'status' && !/^status\s+--save$/.test(value)) { ui.notify('Usage: /monitoring status [--save]', 'info'); return }
  ui.notify(JSON.stringify(status(), null, 2), 'info')
  if (/^status\s+--save$/.test(value)) {
    try {
      const path = await (saver ?? createStatusSaver(root, setting, status)).save(sessionIdHash)
      ui.notify('Monitoring status saved: ' + path, 'info')
    } catch { ui.notify('Monitoring status save failed: unsafe or unavailable external state path or missing session identity', 'warning') }
  }
}
