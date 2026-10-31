import { useEffect, useState } from 'react'
import Message from '../../components/Message/Message'
import { getMatrizPermissions } from './permissions.service'
import PermissionsHeader from './components/PermissionsHeader'
import MasterAlert from './components/MasterAlert'
import PermissionsTable from './components/PermissionsTable'

export default function Permissions() {
  const [roles, setRoles] = useState([])
  const [permisos, setPermissions] = useState([])
  const [acceso, setAcceso] = useState({})
  const [loading, setLoading] = useState(true)
  const [toast, setToast] = useState(null)

  useEffect(() => {
    let active = true
    getMatrizPermissions().then((res) => {
      if (active) {
        setRoles(res.roles)
        setPermissions(res.permisos)
        setAcceso(res.accesoInicial)
        setLoading(false)
      }
    })
    return () => {
      active = false
    }
  }, [])

  const toggle = (permisoId, rol) => {
    setAcceso((prev) => ({
      ...prev,
      [permisoId]: { ...prev[permisoId], [rol]: !prev[permisoId][rol] },
    }))
  }

  if (loading) {
    return (
      <div className="max-w-7xl mx-auto">
        <div className="mb-8">
          <h1 className="text-2xl font-bold text-foreground">Administración de permisos</h1>
        </div>
        <div className="bg-surface rounded-xl border border-border animate-pulse h-96" />
      </div>
    )
  }

  return (
    <div className="max-w-7xl mx-auto">
      <PermissionsHeader onGuardar={() => setToast('El guardado de permisos está pendiente de integración con el backend.')} />
      <MasterAlert />
      <PermissionsTable
        permisos={permisos}
        roles={roles}
        acceso={acceso}
        onToggle={toggle}
      />
      <Message message={toast} onClose={() => setToast(null)} />
    </div>
  )
}
