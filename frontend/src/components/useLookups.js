import { useEffect, useState } from 'react'
import api from '../api/client'

const cache = new Map() // key -> { at, data }
const TTL = 60_000

/**
 * Dropdown data from /api/options/.
 * keys e.g. ['classes', 'employees', 'lk.designation']
 * Results are cached for a minute so moving between screens stays fast.
 */
export default function useLookups(keys = []) {
  const key = [...new Set(keys)].sort().join(',')
  const [data, setData] = useState(() => fromCache(key))

  useEffect(() => {
    if (!key) return
    const hit = fromCache(key)
    if (hit) { setData(hit); return }
    let alive = true
    api
      .get('/options/', { params: { include: key } })
      .then((r) => {
        for (const [k, v] of Object.entries(r.data)) cache.set(k, { at: Date.now(), data: v })
        if (alive) setData(r.data)
      })
      .catch(() => {})
    return () => { alive = false }
  }, [key])

  return data || {}
}

function fromCache(key) {
  if (!key) return {}
  const out = {}
  for (const k of key.split(',')) {
    const hit = cache.get(k)
    if (!hit || Date.now() - hit.at > TTL) return null
    out[k] = hit.data
  }
  return out
}

/** Call after saving a record that appears in dropdowns. */
export function invalidateLookups() {
  cache.clear()
}
