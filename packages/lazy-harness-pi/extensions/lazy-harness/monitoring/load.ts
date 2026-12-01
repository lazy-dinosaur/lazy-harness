import type { ExtensionAPI } from '@earendil-works/pi-coding-agent'
import { resolveMonitoring } from './global.ts'
import { HARNESS_PACKAGE_ROOT } from './package-root.ts'
import { notifyMonitoringStatus, statusSessionHash } from './status-save.ts'
import { handleMonitoringControl } from './manage.ts'

export const MONITORING_INSTALL_HINT = 'From the lazy-harness source checkout run: git submodule update --init --recursive vendor/lazy-harness-monitoring; bun install --frozen-lockfile; (cd vendor/lazy-harness-monitoring && bun install --frozen-lockfile). Then lazy pi install and /reload.'
type Module = typeof import('./index.ts')
type Loader = () => Promise<Pick<Module, 'installMonitoringPhase1'>>
/** No runtime vendor imports on the off path. Import failures are advisory, never a hook denial. */
export function installOptionalMonitoring(pi: ExtensionAPI, root: string, load: Loader = () => import('./index.ts')) {
  const effective = resolveMonitoring(root), { config, configSource } = effective
  let reason = config.references.stage === 'off' ? effective.reason : 'awaiting_session_start', notified = false
  const notice = reason.startsWith('invalid_') || reason === 'no_catalog_documents'
  if (notice) pi.on('session_start', async (_event, ctx) => {
    if (!notified) { notified = true; try { ctx.ui.notify(`Monitoring off: ${reason}`, 'warning') } catch { /* advisory */ } }
  })
  let command: { handler: (args: string, ctx: any) => unknown } | undefined
  pi.registerCommand('monitoring', { description: 'Monitoring enable/disable and status (no model calls)', handler: async (args, ctx) => {
    if (handleMonitoringControl(args, root, ctx.ui)) return
    if (command) { await command.handler(args, ctx); return }
    await notifyMonitoringStatus(args, ctx.ui, root, config.observeLog, () => ({ attached: false, paused: false, rebuilding: false, ready: false, stage: 'off', packageRoot: HARNESS_PACKAGE_ROOT, configSource, configReason: effective.reason, allowlistMember: effective.allowlistMember, reason, installHint: MONITORING_INSTALL_HINT }), undefined, statusSessionHash(ctx))
  } })
  if (config.references.stage !== 'observe') return
  let started = false
  const starts: Array<(event: any, ctx: any) => unknown> = []
  pi.on('session_start', async (event, ctx) => {
    if (started) {
      try { for (const start of starts) await start(event, ctx) } catch { /* advisory only */ }
      return
    }
    started = true
    // Preserve the real initiating event: the module registers synchronously after import,
    // but Pi already took its session_start handler snapshot. All later events use Pi normally.
    const scoped = new Proxy(pi, { get(target, key) {
      if (key === 'on') return (name: string, handler: any) => {
        if (name === 'session_start') { starts.push(handler); return }
        return (target.on as any)(name, handler)
      }
      if (key === 'registerCommand') return (name: string, spec: any) => {
        if (name === 'monitoring') command = spec
        else target.registerCommand(name, spec)
      }
      const value = Reflect.get(target, key)
      return typeof value === 'function' ? value.bind(target) : value
    } })
    try {
      let module: Pick<Module, 'installMonitoringPhase1'>
      try { module = await load() } catch { reason = 'monitoring_module_unavailable'; return }
      module.installMonitoringPhase1(scoped, root)
      for (const start of starts) await start(event, ctx)
      // The bootstrap itself forwards subsequent starts; never mutate Pi's current handler list.
      reason = 'attached'
    } catch { command = undefined; reason = 'monitoring_start_failed' }
    finally {
      if (reason !== 'attached' && !notified) {
        notified = true
        try { ctx.ui.notify(`Monitoring off: ${reason}. ${MONITORING_INSTALL_HINT}`, 'warning') } catch { /* UI is optional; never block */ }
      }
    }
  })
}
