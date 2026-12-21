// Ring weekly device check (Ring Alarm sensors + battery cameras/doorbells).
// Uses the unofficial ring-client-api package; Ring has no public API.
// Refresh token: RING_REFRESH_TOKEN, or the file at RING_TOKEN_FILE (default
// ./.ring-token). Ring rotates the token; the new one is written back to that file.
import { RingApi } from 'ring-client-api'
import { EnvHttpProxyAgent, setGlobalDispatcher } from 'undici'
import { readFileSync, writeFileSync, existsSync } from 'node:fs'

// ring-client-api pins its own HTTP agent, which ignores HTTPS_PROXY.
// Behind a proxy (e.g. a Claude cloud session), route fetch and the alarm
// WebSocket through it instead.
if (process.env.HTTPS_PROXY || process.env.https_proxy) {
  const proxy = new EnvHttpProxyAgent()
  setGlobalDispatcher(proxy)
  const realFetch = globalThis.fetch
  globalThis.fetch = (url, opts = {}) => realFetch(url, { ...opts, dispatcher: proxy })
}

const LOW = Number(process.env.LOW_BATTERY_PERCENT ?? 30)
const tokenFile = process.env.RING_TOKEN_FILE ?? '.ring-token'
const refreshToken = process.env.RING_REFRESH_TOKEN ||
  (existsSync(tokenFile) ? readFileSync(tokenFile, 'utf8').trim() : '')
if (!refreshToken) {
  console.log(JSON.stringify({ error: 'no Ring refresh token' }))
  process.exit(1)
}

const ring = new RingApi({ refreshToken, cameraStatusPollingSeconds: 0 })
ring.onRefreshTokenUpdated.subscribe(({ newRefreshToken }) => {
  writeFileSync(tokenFile, newRefreshToken, { mode: 0o600 })
})

const out = { locations: [], problems: [] }
const flag = (type, row) => out.problems.push({ type, ...row })

for (const loc of await ring.getLocations()) {
  const L = { name: loc.name, alarm: [], cameras: [] }
  if (loc.hasHubs) {
    for (const d of await loc.getDevices()) {
      const x = d.data
      const row = {
        location: loc.name, name: x.name, type: x.deviceType,
        battery: x.batteryLevel ?? null, batteryStatus: x.batteryStatus ?? null,
        commStatus: x.commStatus ?? null, tamper: x.tamperStatus ?? null,
        faulted: x.faulted ?? null, acStatus: x.acStatus ?? null,
        batteryBackup: x.batteryBackup ?? null,
      }
      L.alarm.push(row)
      if (row.battery != null && row.battery <= LOW) flag('low_battery', row)
      else if (['low', 'critical', 'none'].includes(String(row.batteryStatus))) flag('low_battery', row)
      if (row.commStatus && row.commStatus !== 'ok') flag('offline', row)
      if (row.tamper && row.tamper !== 'ok') flag('tamper', row)
      if (row.acStatus === 'error' || row.batteryBackup === 'inUse') flag('power', row)
    }
    loc.disconnect()
  }
  for (const c of loc.cameras) {
    const row = {
      location: loc.name, name: c.name, model: c.model,
      battery: c.hasBattery ? c.batteryLevel : null, online: !c.isOffline,
    }
    L.cameras.push(row)
    if (row.battery != null && row.battery <= LOW) flag('low_battery', row)
    if (!row.online) flag('offline', row)
  }
  out.locations.push(L)
}

console.log(JSON.stringify(out, null, 1))
ring.disconnect()
process.exit(0)
