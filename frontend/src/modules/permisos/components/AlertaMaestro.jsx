import { FiLock } from 'react-icons/fi'

export default function AlertaMaestro() {
  return (
    <div className="bg-success-soft border border-success-soft rounded-lg p-4 flex items-start gap-3 mb-6">
      <FiLock className="text-success mt-0.5 shrink-0" />
      <p className="text-xs font-medium text-success">
        El rol <strong>Maestro</strong> tiene acceso total y no puede desasignarse. Los cambios se aplican a todos los usuarios con ese rol.
      </p>
    </div>
  )
}
