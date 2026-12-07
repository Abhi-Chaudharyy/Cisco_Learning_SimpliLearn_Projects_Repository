import { useEffect, useState, type FormEvent } from 'react'
import { createRoot } from 'react-dom/client'
import { Activity, ArrowUpRight, CircleCheck, CircleOff, Database, Plus, RefreshCw, Server, X } from 'lucide-react'
import './styles.css'
import { AnalyticsView } from './Analytics'

type Device = {
  device_id: string
  name: string
  device_type: 'router' | 'switch' | 'server'
  ip_address: string
  status: 'online' | 'offline'
}

type LoadState = 'loading' | 'ready' | 'error'

function isValidIPv4(address: string): boolean {
  const parts = address.split('.')
  return parts.length === 4 && parts.every((part) => /^\d{1,3}$/.test(part) && Number(part) <= 255 && String(Number(part)) === part)
}

function App() {
  const [devices, setDevices] = useState<Device[]>([])
  const [state, setState] = useState<LoadState>('loading')
  const [attempt, setAttempt] = useState(0)
  const [formOpen, setFormOpen] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [formError, setFormError] = useState('')
  const [success, setSuccess] = useState('')
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [typeFilter, setTypeFilter] = useState('')
  const [filteredDevices, setFilteredDevices] = useState<Device[]>([])
  const [filterState, setFilterState] = useState<LoadState>('loading')
  const hasFilters = Boolean(search.trim() || statusFilter || typeFilter)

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

  useEffect(() => {
    if (!hasFilters) return
    const controller = new AbortController()
    const params = new URLSearchParams()
    if (search.trim()) params.set('search', search.trim())
    if (statusFilter) params.set('status', statusFilter)
    if (typeFilter) params.set('device_type', typeFilter)
    setFilterState('loading')
    fetch(`/devices?${params}`, { signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error('Unable to load devices')
        return response.json() as Promise<Device[]>
      })
      .then((data) => {
        setFilteredDevices(data)
        setFilterState('ready')
      })
      .catch(() => {
        if (!controller.signal.aborted) setFilterState('error')
      })
    return () => controller.abort()
  }, [search, statusFilter, typeFilter, attempt, hasFilters])

  const online = devices.filter((device) => device.status === 'online').length
  const offline = devices.filter((device) => device.status === 'offline').length
  const value = (count: number) => state === 'ready' ? count : '--'
  const visibleDevices = hasFilters ? filteredDevices : devices
  const inventoryState = hasFilters ? filterState : state

  async function registerDevice(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const payload = {
      device_id: String(form.get('device_id') ?? '').trim(),
      name: String(form.get('name') ?? '').trim(),
      device_type: String(form.get('device_type') ?? ''),
      ip_address: String(form.get('ip_address') ?? '').trim(),
    }
    if (!payload.device_id || !payload.name || !payload.device_type || !payload.ip_address) {
      setFormError('Complete all fields before adding the device.')
      return
    }
    if (!isValidIPv4(payload.ip_address)) {
      setFormError('Enter a valid IPv4 address, such as 192.168.80.10.')
      return
    }
    setFormError('')
    setSubmitting(true)
    try {
      const response = await fetch('/devices', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })
      if (!response.ok) {
        const body: { detail?: string | { msg?: string }[] } = await response.json().catch(() => ({}))
        const detail = typeof body.detail === 'string' ? body.detail : body.detail?.map((issue) => issue.msg).filter(Boolean).join(' ')
        throw new Error(detail || `Could not add device (HTTP ${response.status}).`)
      }
      setFormOpen(false)
      setSuccess(`${payload.name} was added successfully.`)
      setAttempt((current) => current + 1)
    } catch (error) {
      setFormError(error instanceof TypeError ? 'Cannot reach the API. Check the connection and try again.' : error instanceof Error ? error.message : 'Could not add device.')
    } finally {
      setSubmitting(false)
    }
  }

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
          <div className="heading-actions"><span className={`connection ${state}`}><span className="dot" />{state === 'ready' ? 'API connected' : state === 'error' ? 'API unavailable' : 'Connecting'}</span><button className="primary-button" type="button" onClick={() => { setFormOpen(true); setFormError(''); setSuccess('') }}><Plus size={16} aria-hidden="true" /> Add Device</button></div>
        </div>

        {success && <p className="notice" role="status">{success}</p>}
        {formOpen && <section className="registration" aria-labelledby="registration-heading">
          <div className="registration-head"><div><p className="eyebrow">DEVICE / REGISTRATION</p><h3 id="registration-heading">Add device</h3></div><button type="button" aria-label="Close add device form" title="Close" disabled={submitting} onClick={() => setFormOpen(false)}><X size={17} aria-hidden="true" /></button></div>
          <form onSubmit={registerDevice}>
            <div className="form-grid">
              <label>Device ID<input name="device_id" maxLength={64} required autoFocus placeholder="RTR-106" /></label>
              <label>Device name<input name="name" maxLength={120} required placeholder="Chennai-Edge-Router" /></label>
              <label>Device type<select name="device_type" defaultValue="router" required><option value="router">Router</option><option value="switch">Switch</option><option value="server">Server</option></select></label>
              <label>IP address<input name="ip_address" required inputMode="decimal" placeholder="192.168.80.10" /></label>
            </div>
            {formError && <p className="form-error" role="alert">{formError}</p>}
            <div className="form-actions"><button className="secondary-button" type="button" disabled={submitting} onClick={() => setFormOpen(false)}>Cancel</button><button className="primary-button" type="submit" disabled={submitting}>{submitting ? 'Adding...' : 'Add device'}</button></div>
          </form>
        </section>}

        <section className="stats" aria-label="Device summary">
          <div className="stat"><div className="stat-top"><span>Total Devices</span><Server size={18} aria-hidden="true" /></div><strong>{value(devices.length)}</strong><span className="stat-note">REGISTERED DEVICES</span></div>
          <div className="stat online"><div className="stat-top"><span>Online Devices</span><CircleCheck size={18} aria-hidden="true" /></div><strong>{value(online)}</strong><span className="stat-note">OPERATIONAL</span></div>
          <div className="stat offline"><div className="stat-top"><span>Offline Devices</span><CircleOff size={18} aria-hidden="true" /></div><strong>{value(offline)}</strong><span className="stat-note">REQUIRES ATTENTION</span></div>
        </section>

        <AnalyticsView attempt={attempt} />
        <section className="inventory" aria-labelledby="inventory-heading">
          <div className="inventory-head"><div><p className="eyebrow">01 / FLEET</p><h3 id="inventory-heading">All devices</h3></div><div className="inventory-actions"><span>{inventoryState === 'ready' ? `${visibleDevices.length} devices` : ''}</span><button type="button" title="Refresh devices" aria-label="Refresh devices" onClick={() => setAttempt((current) => current + 1)}><RefreshCw size={17} aria-hidden="true" /></button></div></div>
          <div className="filters" role="search" aria-label="Filter devices">
            <label>Search<input type="search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search by name" /></label>
            <label>Status<select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}><option value="">All statuses</option><option value="online">Online</option><option value="offline">Offline</option></select></label>
            <label>Device type<select value={typeFilter} onChange={(event) => setTypeFilter(event.target.value)}><option value="">All types</option><option value="router">Router</option><option value="switch">Switch</option><option value="server">Server</option></select></label>
            <button type="button" className="secondary-button clear-button" disabled={!hasFilters} onClick={() => { setSearch(''); setStatusFilter(''); setTypeFilter('') }}>Clear Filters</button>
          </div>
          {inventoryState === 'loading' && <p className="message" role="status">Loading devices...</p>}
          {inventoryState === 'error' && <p className="message error" role="alert">Could not load devices. Check that the API is running, then refresh.</p>}
          {inventoryState === 'ready' && visibleDevices.length === 0 && <p className="message" role="status">{hasFilters ? 'No devices match your filters.' : 'No devices found.'}</p>}
          {inventoryState === 'ready' && visibleDevices.length > 0 && <div className="table-scroll"><table><thead><tr><th scope="col">Device ID</th><th scope="col">Name</th><th scope="col">Type</th><th scope="col">IP address</th><th scope="col">Status</th></tr></thead><tbody>{visibleDevices.map((device) => <tr key={device.device_id}><td className="device-id">{device.device_id}</td><td className="device-name">{device.name}</td><td className="type">{device.device_type}</td><td className="address">{device.ip_address}</td><td><span className={`status ${device.status}`}><span className="dot" />{device.status}</span></td></tr>)}</tbody></table></div>}
        </section>
        <footer><span>NETPULSE / NETWORK OPERATIONS</span><span>SQLITE BACKED INVENTORY</span></footer>
      </main>
    </>
  )
}

createRoot(document.getElementById('root')!).render(<App />)