import { useEffect, useState } from 'react'

type DeviceCount = { device_id: string; name: string; alert_count: number }
type Analytics = {
  total_devices: number; online: number; offline: number; total_alerts: number
  by_type: { device_type: 'router' | 'switch' | 'server'; online: number; offline: number }[]
  alerts_per_device: DeviceCount[]; repeated_devices: DeviceCount[]
  latest_alerts: { id: number; device_id: string; name: string; timestamp: string; message: string }[]
}

export function AnalyticsView({ attempt }: { attempt: number }) {
  const [data, setData] = useState<Analytics | null>(null)
  const [error, setError] = useState(false)
  useEffect(() => {
    const controller = new AbortController()
    setData(null)
    setError(false)
    fetch('/analytics/devices', { signal: controller.signal }).then(async response => {
      if (!response.ok) throw new Error('Analytics unavailable')
      const result: Analytics = await response.json()
      if (!controller.signal.aborted) setData(result)
    }).catch(() => { if (!controller.signal.aborted) setError(true) })
    return () => controller.abort()
  }, [attempt])
  if (!data) return <p className={`message ${error ? 'error' : ''}`} role={error ? 'alert' : 'status'}>{error ? 'Could not load analytics. Refresh to retry.' : 'Loading analytics...'}</p>
  const maximum = Math.max(1, ...data.by_type.map(group => group.online + group.offline))
  return <section className="analytics" aria-label="Fleet analytics">
    <div><h3>Device Analytics</h3><p className="chart-key"><span>Online</span> / <span>Offline</span></p>
      {!data.total_devices ? <p>No registered devices.</p> : data.by_type.map(group => <div className="distribution" key={group.device_type}>
        <strong>{group.device_type}</strong><span>{group.online} online / {group.offline} offline</span>
        <div className="bar" aria-hidden="true"><i style={{width: `${100 * group.online / maximum}%`}} /><i style={{width: `${100 * group.offline / maximum}%`}} /></div>
      </div>)}
    </div>
    <div><h3>Alert Analytics</h3><p className="alert-count"><b>{data.total_alerts}</b> alerts <b>{data.repeated_devices.length}</b> repeated-alert devices</p>
      <h4>Repeated alerts</h4>{data.repeated_devices.length ? <table><thead><tr><th>Device</th><th>Alerts</th></tr></thead><tbody>{data.repeated_devices.map(row => <tr key={row.device_id}><td>{row.name}</td><td>{row.alert_count}</td></tr>)}</tbody></table> : <p>No devices with repeated alerts.</p>}
      <h4>Latest alert per device</h4>{data.latest_alerts.length ? data.latest_alerts.map(row => <article key={row.id}><strong>{row.name}</strong><time dateTime={row.timestamp}>{row.timestamp.replace('T', ' ')}</time><p>{row.message}</p></article>) : <p>No alerts recorded.</p>}
    </div>
  </section>
}