import { useEffect, useState } from 'react'
import { FiAlertCircle, FiCheckCircle } from 'react-icons/fi'

import { getMiEquipo, restablecerContrasena } from '../gestion-usuarios/usuarios.service'
import EncabezadoEquipo from './equipo/components/EncabezadoEquipo'
import TarjetasResumenEquipo from './equipo/components/TarjetasResumenEquipo'
import DistribucionTrabajo from './equipo/components/DistribucionTrabajo'
import PanelTiemposActividad from './equipo/components/PanelTiemposActividad'
import ListaIntegrantes from './equipo/components/ListaIntegrantes'
import ModalEstadisticasAnalista from './equipo/components/ModalEstadisticasAnalista'
import ModalResetContrasena from './equipo/components/ModalResetContrasena'

export default function MiEquipo() {
  const [period, setPeriod] = useState('actual')
  const [selectedAnalyst, setSelectedAnalyst] = useState(null)
  const [searchTerm, setSearchTerm] = useState('')
  const [analistas, setAnalistas] = useState([])
  const [cargando, setCargando] = useState(true)

  const [toast, setToast] = useState(null)
  const [resetUser, setResetUser] = useState(null)

  const showToast = (message, type = 'success') => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 3500)
  }

  useEffect(() => {
    let cancel = false

    getMiEquipo()
      .then((data) => {
        if (cancel) return
        const normalizados = (data || []).map((a) => ({
          id: a.id_user,
          name: a.full_name,
          email: a.email,
          time: 'activo hoy',
          load: 0,
          review: 0,
          activo: a.activo,
        }))
        setAnalistas(normalizados)
      })
      .catch((error) => {
        if (cancel) return
        showToast(
          error.response?.data?.detail || error.message || 'No fue posible cargar el equipo.',
          'error',
        )
      })
      .finally(() => {
        if (!cancel) setCargando(false)
      })

    return () => {
      cancel = true
    }
  }, [])

  const handleOpenReset = (e, analyst) => {
    e.stopPropagation()
    setResetUser(analyst)
  }

  const confirmReset = async (idUsuario, newPassword) => {
    try {
      await restablecerContrasena(idUsuario, newPassword)
      showToast('Contraseña restablecida exitosamente.', 'success')
      setResetUser(null)
    } catch (error) {
      const msg =
        error.response?.data?.detail || error.message || 'Error al restablecer la contraseña.'
      showToast(msg, 'error')
      throw new Error(msg, { cause: error })
    }
  }

  const filteredAnalysts = analistas.filter((a) =>
    a.name.toLowerCase().includes(searchTerm.toLowerCase()),
  )

  return (
    <>
      <div className="max-w-7xl mx-auto pb-12 animate-fade-in-up">
        <EncabezadoEquipo periodo={period} onCambiarPeriodo={setPeriod} />

        <TarjetasResumenEquipo />

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
          <DistribucionTrabajo />
          <PanelTiemposActividad />
        </div>

        {cargando ? (
          <div className="p-8 text-center bg-surface border border-border rounded-xl text-muted text-sm">
            Cargando integrantes del equipo...
          </div>
        ) : (
          <ListaIntegrantes
            analistas={filteredAnalysts}
            busqueda={searchTerm}
            onCambiarBusqueda={setSearchTerm}
            onSeleccionar={setSelectedAnalyst}
            onResetPassword={handleOpenReset}
          />
        )}
      </div>

      <ModalEstadisticasAnalista analista={selectedAnalyst} onCerrar={() => setSelectedAnalyst(null)} />

      <ModalResetContrasena
        usuario={resetUser}
        onCerrar={() => setResetUser(null)}
        onConfirmar={confirmReset}
      />

      {/* Notificación Toast */}
      {toast && (
        <div
          className={`fixed bottom-6 right-6 z-[80] animate-fade-in-up flex items-center gap-3 bg-surface border shadow-lg rounded-lg p-4 max-w-sm ${
            toast.type === 'error'
              ? 'border-danger border-l-4 border-l-danger text-danger'
              : 'border-success border-l-4 border-l-success'
          }`}
        >
          <div
            className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 ${
              toast.type === 'error' ? 'bg-danger-soft text-danger' : 'bg-success-soft text-success'
            }`}
          >
            {toast.type === 'error' ? <FiAlertCircle /> : <FiCheckCircle />}
          </div>
          <p className="text-sm font-bold text-foreground">{toast.message}</p>
        </div>
      )}
    </>
  )
}
