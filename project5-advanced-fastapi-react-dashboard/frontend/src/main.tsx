import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { Activity, ArrowUpRight, CircleCheck, CircleOff, Database, RefreshCw, Server } from 'lucide-react'
import './styles.css'

type Device = {
  device_id: string
  name: string
  device_type: 'router' | 'switch' | 'server'
  ip_address: string
  status: 'online' | 'offline'
}

type LoadState = 'loading' | 'ready' | 'error'

function App() {
  const [devices, setDevices] = useState<Device[]>([])
  const [state, setState] = useState<LoadState>('loading')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    setState('loading')
    fetch('/devices', { signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error('Unable to load devices')
        return response.json() as Promise<Device[]>
      })
      .then((data) => {
        setDevices(data)
        setState('ready')
      })
      .catch(() => {
        if (!controller.signal.aborted) setState('error')
      })
    return () => controller.abort()
  }, [attempt])

  const online = devices.filter((device) => device.status === 'online').length
  const offline = devices.filter((device) => device.status === 'offline').length
  const value = (count: number) => state === 'ready' ? count : '--'

  return (
    <>
      <header className="topbar">
        <div className="brand">
          <span className="brand-mark"><Activity size={25} aria-hidden="true" /></span>
          <div><h1>NetPulse</h1><p>NETWORK OPERATIONS CONSOLE</p></div>
        </div>
        <div className="topbar-meta">
          <span className="storage"><Database size={14} aria-hidden="true" /> SQLITE / PERSISTENT</span>
          <a href="/docs" target="_blank" rel="noreferrer">API DOCS <ArrowUpRight size={14} aria-hidden="true" /></a>
        </div>
      </header>

      <main className="workspace">
        <div className="page-heading">
          <div><p className="eyebrow">NETWORK / OVERVIEW</p><h2>Device inventory</h2><p className="subtitle">Your network at a glance.</p></div>
          <span className={`connection ${state}`}><span className="dot" />{state === 'ready' ? 'API connected' : state === 'error' ? 'API unavailable' : 'Connecting'}</span>
        </div>

        <section className="stats" aria-label="Device summary">
          <div className="stat"><div className="stat-top"><span>Total Devices</span><Server size={18} aria-hidden="true" /></div><strong>{value(devices.length)}</strong><span className="stat-note">REGISTERED DEVICES</span></div>
          <div className="stat online"><div className="stat-top"><span>Online Devices</span><CircleCheck size={18} aria-hidden="true" /></div><strong>{value(online)}</strong><span className="stat-note">OPERATIONAL</span></div>
          <div className="stat offline"><div className="stat-top"><span>Offline Devices</span><CircleOff size={18} aria-hidden="true" /></div><strong>{value(offline)}</strong><span className="stat-note">REQUIRES ATTENTION</span></div>
        </section>

        <section className="inventory" aria-labelledby="inventory-heading">
          <div className="inventory-head"><div><p className="eyebrow">01 / FLEET</p><h3 id="inventory-heading">All devices</h3></div><div className="inventory-actions"><span>{state === 'ready' ? `${devices.length} devices` : ''}</span><button type="button" title="Refresh devices" aria-label="Refresh devices" onClick={() => setAttempt((current) => current + 1)}><RefreshCw size={17} aria-hidden="true" /></button></div></div>
          {state === 'loading' && <p className="message" role="status">Loading devices...</p>}
          {state === 'error' && <p className="message error" role="alert">Could not load devices. Check that the API is running, then refresh.</p>}
          {state === 'ready' && devices.length === 0 && <p className="message" role="status">No devices found.</p>}
          {state === 'ready' && devices.length > 0 && <div className="table-scroll"><table><thead><tr><th scope="col">Device ID</th><th scope="col">Name</th><th scope="col">Type</th><th scope="col">IP address</th><th scope="col">Status</th></tr></thead><tbody>{devices.map((device) => <tr key={device.device_id}><td className="device-id">{device.device_id}</td><td className="device-name">{device.name}</td><td className="type">{device.device_type}</td><td className="address">{device.ip_address}</td><td><span className={`status ${device.status}`}><span className="dot" />{device.status}</span></td></tr>)}</tbody></table></div>}
        </section>
        <footer><span>NETPULSE / NETWORK OPERATIONS</span><span>SQLITE BACKED INVENTORY</span></footer>
      </main>
    </>
  )
}

createRoot(document.getElementById('root')!).render(<App />)