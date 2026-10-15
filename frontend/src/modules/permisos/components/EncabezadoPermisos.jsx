import { FiShield } from 'react-icons/fi'
import Button from '../../../components/Button/Button'

export default function EncabezadoPermisos({ onGuardar }) {
  return (
    <div className="flex justify-between items-end mb-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Administración de permisos</h1>
        <p className="text-muted text-sm mt-1">
          Controle qué puede hacer cada rol dentro de la plataforma.
        </p>
      </div>
      <Button variant="primary" onClick={onGuardar}>
        <FiShield size={16} /> Guardar cambios
      </Button>
    </div>
  )
}
