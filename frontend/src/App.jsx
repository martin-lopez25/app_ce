import { useEffect, useMemo, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import './App.css'

const API_BASE = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')

function apiUrl(path) {
  return `${API_BASE}${path}`
}

function formatDelta(value) {
  if (value === null || value === undefined) {
    return { label: 's/d', tone: 'neutral' }
  }
  if (value > 0) {
    return { label: `+${value}%`, tone: 'up' }
  }
  if (value < 0) {
    return { label: `${value}%`, tone: 'down' }
  }
  return { label: '0%', tone: 'neutral' }
}

function App() {
  const [choices, setChoices] = useState([])
  const [selectedClues, setSelectedClues] = useState('NACIONAL')
  const [loadingChoices, setLoadingChoices] = useState(true)
  const [loadingConsulta, setLoadingConsulta] = useState(false)
  const [error, setError] = useState('')
  const [consulta, setConsulta] = useState(null)

  const runConsultaFor = async (clues) => {
    if (!clues) return
    setLoadingConsulta(true)
    setError('')
    try {
      const response = await fetch(apiUrl(`/api/consulta/?clues=${encodeURIComponent(clues)}`))
      if (!response.ok) {
        throw new Error('No se pudo ejecutar la consulta de productividad')
      }
      const data = await response.json()
      setConsulta(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoadingConsulta(false)
    }
  }

  useEffect(() => {
    const loadChoices = async () => {
      setLoadingChoices(true)
      setError('')
      try {
        const response = await fetch(apiUrl('/api/choices/'))
        if (!response.ok) {
          throw new Error('No se pudo cargar el catálogo de CLUES')
        }
        const data = await response.json()
        setChoices(data)
        if (data.length > 0) {
          const initial = data.find((item) => item.value === 'NACIONAL')
            ? 'NACIONAL'
            : data[0].value
          setSelectedClues(initial)
          await runConsultaFor(initial)
        }
      } catch (err) {
        setError(err.message)
      } finally {
        setLoadingChoices(false)
      }
    }

    loadChoices()
  }, [])

  const selectedLabel = useMemo(() => {
    const row = choices.find((item) => item.value === selectedClues)
    return row ? row.label : selectedClues
  }, [choices, selectedClues])

  const runConsulta = async () => runConsultaFor(selectedClues)

  const downloadFile = (path, filename) => {
    const a = document.createElement('a')
    a.href = path
    a.download = filename
    document.body.appendChild(a)
    a.click()
    a.remove()
  }

  const descargarExcel = () => {
    downloadFile(
      apiUrl(`/api/descargar/excel/?clues=${encodeURIComponent(selectedClues)}`),
      `datos_clues_${selectedClues}.xlsx`,
    )
  }

  const descargarPptx = () => {
    downloadFile(
      apiUrl(`/api/descargar/pptx/?clues=${encodeURIComponent(selectedClues)}`),
      `reporte_productividad_${selectedClues}.pptx`,
    )
  }

  const mensualData = useMemo(() => {
    if (!consulta?.dashboard?.mensual) return []
    return consulta.dashboard.mensual.map((row) => ({
      ...row,
      label: row.mes,
    }))
  }, [consulta])

  return (
    <main className="page">
      <header className="header">
        <p className="badge">Productividad IMSS Bienestar</p>
        <h1>Productividad IMSS Bienestar</h1>
        <p className="subtitle">
          Consulta productividad por unidad medica (CLUES) con tablero y graficas.
        </p>
      </header>

      <section className="panel">
        <div className="controls">
          <label htmlFor="clues">Unidad medica</label>
          <select
            id="clues"
            value={selectedClues}
            onChange={(event) => setSelectedClues(event.target.value)}
            disabled={loadingChoices || choices.length === 0}
          >
            {choices.map((item) => (
              <option key={item.value} value={item.value}>
                {item.label}
              </option>
            ))}
          </select>
          <button type="button" onClick={runConsulta} disabled={loadingConsulta || loadingChoices}>
            {loadingConsulta ? 'Consultando...' : 'Consultar'}
          </button>
        </div>

        {error ? <p className="error">{error}</p> : null}

        {consulta && !loadingConsulta ? (
          <>
            <h2>{selectedLabel}</h2>
            <p className="meta">
              CLUES relacionadas: {consulta.clues_relacionadas.join(', ')}
            </p>

            <div className="kpi-grid">
              {consulta.dashboard.cards.map((card) => {
                const d25 = formatDelta(card.delta_vs_2025)
                const d24 = formatDelta(card.delta_vs_2024)
                return (
                  <article key={card.key} className="kpi-card">
                    <h3>{card.titulo}</h3>
                    <p className="kpi-value">{Number(card.valor).toLocaleString('es-MX')}</p>
                    <div className="kpi-delta-row">
                      <span>vs 2025</span>
                      <strong className={`delta ${d25.tone}`}>{d25.label}</strong>
                    </div>
                    <div className="kpi-delta-row">
                      <span>vs 2024</span>
                      <strong className={`delta ${d24.tone}`}>{d24.label}</strong>
                    </div>
                  </article>
                )
              })}
            </div>

            <div className="downloads">
              <button type="button" onClick={descargarExcel}>Descargar Excel</button>
              <button type="button" onClick={descargarPptx}>Descargar PowerPoint</button>
            </div>

            <section className="chart-grid">
              {consulta.dashboard.productividad.map((plot) => (
                <article key={plot.key} className="chart-card">
                  <h3>{plot.titulo} 2024-2026</h3>
                  <div className="chart-wrap">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={plot.series}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="anio" />
                        <YAxis />
                        <Tooltip formatter={(val) => Number(val).toLocaleString('es-MX')} />
                        <Legend />
                        <Bar dataKey="avance" name="Avance" fill="#1d6f66" radius={[6, 6, 0, 0]} />
                        <Bar dataKey="total" name="Total/Meta" fill="#d7c191" radius={[6, 6, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </article>
              ))}
            </section>

            <article className="chart-card wide">
              <h3>Tendencia mensual</h3>
              <div className="chart-wrap monthly">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={mensualData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="label" tick={{ fontSize: 10 }} />
                    <YAxis />
                    <Tooltip formatter={(val) => Number(val).toLocaleString('es-MX')} />
                    <Legend />
                    <Line type="monotone" dataKey="consulta_total" name="Consultas totales" stroke="#1d6f66" strokeWidth={2.4} dot={false} />
                    <Line type="monotone" dataKey="procedimientos_qx" name="Procedimientos QX" stroke="#936622" strokeWidth={2} dot={false} />
                    <Line type="monotone" dataKey="egresos" name="Egresos" stroke="#6b3848" strokeWidth={2} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </article>

            <div className="table-card">
              <h3>Ultimas 12 filas del historico</h3>
              <table>
                <thead>
                  <tr>
                    <th>Fecha</th>
                    <th>General</th>
                    <th>Especialidad</th>
                    <th>QX</th>
                    <th>Egresos</th>
                  </tr>
                </thead>
                <tbody>
                  {consulta.historico.slice(-12).map((row, idx) => (
                    <tr key={`${row.fecha}-${idx}`}>
                      <td>{row.fecha}</td>
                      <td>{Number(row.consulta_general ?? 0).toLocaleString('es-MX')}</td>
                      <td>{Number(row.consulta_especialidad ?? 0).toLocaleString('es-MX')}</td>
                      <td>{Number(row.procedimientos_qx ?? 0).toLocaleString('es-MX')}</td>
                      <td>{Number(row.egresos ?? 0).toLocaleString('es-MX')}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        ) : loadingConsulta ? (
          <p className="empty">Cargando tablero...</p>
        ) : (
          <p className="empty">Selecciona una CLUES y presiona Consultar.</p>
        )}
      </section>
    </main>
  )
}

export default App
