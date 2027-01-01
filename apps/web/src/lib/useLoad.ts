import { useCallback, useEffect, useState } from 'react'

export interface Load<T> {
  data: T | null
  error: Error | null
  loading: boolean
  reload: () => void
}

/** Runs `load` whenever `key` changes and ignores results that arrive after a newer request. */
export function useLoad<T>(key: string | null, load: () => Promise<T>): Load<T> {
  const [state, setState] = useState<{ key: string | null; data: T | null; error: Error | null }>({
    key: null,
    data: null,
    error: null,
  })
  const [version, setVersion] = useState(0)
  const full = key === null ? null : `${version}:${key}`

  useEffect(() => {
    if (full === null) return
    let stale = false
    load().then(
      (data) => !stale && setState({ key: full, data, error: null }),
      (error: Error) => !stale && setState({ key: full, data: null, error }),
    )
    return () => {
      stale = true
    }
    // `load` is a new function on each render; `full` says when it has to run again.
  }, [full])

  const reload = useCallback(() => setVersion((v) => v + 1), [])
  const current = state.key === full
  // A reload of the same request keeps its data on screen. Data of another request is never shown:
  // an answer for the previous machine or date would look like the answer for this one.
  const sameRequest = state.key !== null && full !== null && state.key.slice(state.key.indexOf(':') + 1) === key
  return {
    data: sameRequest ? state.data : null,
    error: current ? state.error : null,
    loading: full !== null && !current,
    reload,
  }
}
