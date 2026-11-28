import { fileURLToPath } from 'node:url'

/** Source-layout root of the package actually executing this extension, never the host cwd. */
export const HARNESS_PACKAGE_ROOT = fileURLToPath(new URL('../../../../../', import.meta.url))
