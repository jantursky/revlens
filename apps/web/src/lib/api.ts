import type { Client } from './client'
import { httpApi } from './http'
import { createStaticApi, readFile } from './static'

export { ApiError } from './errors'
export type { Target } from './client'

/** True in the build of the hosted demo, which has no backend. */
export const STATIC = import.meta.env.VITE_STATIC === '1'

export const api: Client = STATIC ? createStaticApi(readFile, localStorage) : httpApi
