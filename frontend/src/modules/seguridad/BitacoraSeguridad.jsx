import { useEffect, useState } from 'react'
import { getEventosSeguridad } from './seguridad.service'
import FiltrosSeguridad from './components/FiltrosSeguridad'
import TablaEventos from './components/TablaEventos'

export default function BitacoraSeguridad() {
  const [eventos, setEventos] = useState([])
  const [loading, setLoading] = useState(true)
  const [filtroTipo, setFiltroTipo] = useState('todos')
  const [busqueda, setBusqueda] = useState('')

  useEffect(() => {
    let active = true
    getEventosSeguridad().then((res) => {
      if (active) {
        setEventos(res.eventos)
        setLoading(false)
      }
    })
    return () => {
      active = false
    }
  }, [])

  const filtrados = eventos.filter((ev) => {
    const coincideTipo = filtroTipo === 'todos' || ev.tipo === filtroTipo
    const coincideBusqueda =
      busqueda.trim() === '' ||
      `${ev.usuario} ${ev.accion} ${ev.detalle}`.toLowerCase().includes(busqueda.toLowerCase())
    return coincideTipo && coincideBusqueda
  })

  return (
    <div className="max-w-7xl mx-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-foreground">Bitácora de seguridad</h1>
        <p className="text-muted text-sm mt-1">
          Eventos de acceso, restablecimiento de contraseñas y cambios de permisos.
        </p>
      </div>

      <FiltrosSeguridad
        busqueda={busqueda}
        onCambiarBusqueda={setBusqueda}
        filtroTipo={filtroTipo}
        onCambiarFiltroTipo={setFiltroTipo}
        totalFiltrados={filtrados.length}
      />

      <TablaEventos eventos={filtrados} cargando={loading} />
    </div>
  )
}
