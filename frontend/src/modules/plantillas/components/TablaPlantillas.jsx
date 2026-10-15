import { FiEye, FiEdit2, FiTrash2, FiCheckCircle, FiXCircle, FiAlertCircle } from 'react-icons/fi'

export default function TablaPlantillas({
  plantillas,
  cargando,
  onVer,
  onEditar,
  onEliminar,
  onToggleActiva,
}) {
  const getBadgeTipo = (tipo) => {
    switch (tipo?.toLowerCase()) {
      case 'procedente':
        return (
          <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-bold bg-success-soft text-success border border-[#BBF7D0]">
            <FiCheckCircle size={12} /> Procedente
          </span>
        )
      case 'no_procedente':
        return (
          <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-bold bg-danger-soft text-danger border border-red-200">
            <FiXCircle size={12} /> No procedente
          </span>
        )
      case 'parcial':
        return (
          <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-bold bg-warning-soft text-warning border border-amber-200">
            <FiAlertCircle size={12} /> Parcial
          </span>
        )
      default:
        return (
          <span className="px-2.5 py-1 rounded-full text-xs font-bold bg-neutral-soft text-foreground">
            {tipo}
          </span>
        )
    }
  }

  return (
    <div className="bg-surface rounded-xl border border-border shadow-sm overflow-hidden">
      <div className="p-4 border-b border-border bg-surface flex items-center justify-between">
        <h2 className="font-bold text-foreground text-sm">
          Plantillas registradas <span className="text-muted font-normal">({plantillas.length})</span>
        </h2>
        {cargando && (
          <span className="text-xs text-muted flex items-center gap-1.5 font-medium">
            <div className="w-3 h-3 border-2 border-primary border-t-transparent rounded-full animate-spin"></div>
            Actualizando...
          </span>
        )}
      </div>

      {plantillas.length === 0 && !cargando ? (
        <div className="p-12 text-center text-muted">
          <p className="text-sm font-medium">No hay plantillas de respuesta configuradas todavía.</p>
          <p className="text-xs mt-1">Cree una plantilla utilizando el formulario superior para que el motor IA la use.</p>
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-background text-xs font-bold text-muted uppercase border-b border-border">
              <tr>
                <th className="p-4">Plantilla / Descripción</th>
                <th className="p-4">Tipo Resolución</th>
                <th className="p-4">Estado</th>
                <th className="p-4">Fecha</th>
                <th className="p-4 text-right">Acciones</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border text-foreground">
              {plantillas.map((item) => (
                <tr key={item.id} className="hover:bg-background/80 transition-colors">
                  <td className="p-4">
                    <div className="font-bold text-foreground text-sm">{item.nombre}</div>
                    <div className="text-xs text-muted font-mono mt-1 line-clamp-2 max-w-md">
                      {item.contenido}
                    </div>
                  </td>
                  <td className="p-4 whitespace-nowrap">
                    {getBadgeTipo(item.tipo_resolucion)}
                  </td>
                  <td className="p-4 whitespace-nowrap">
                    <button
                      type="button"
                      onClick={() => onToggleActiva && onToggleActiva(item)}
                      className={`px-2.5 py-1 rounded-full text-xs font-bold cursor-pointer transition-colors ${
                        item.activa
                          ? 'bg-success-soft text-success hover:bg-success-soft/70'
                          : 'bg-neutral-soft text-muted hover:bg-neutral-soft/70'
                      }`}
                      title="Haga clic para cambiar estado"
                    >
                      {item.activa ? 'Activa' : 'Inactiva'}
                    </button>
                  </td>
                  <td className="p-4 text-xs font-medium text-muted whitespace-nowrap">
                    {item.fecha_creacion
                      ? new Date(item.fecha_creacion).toLocaleDateString('es-CO', {
                          day: '2-digit',
                          month: 'short',
                          year: 'numeric',
                        })
                      : '—'}
                  </td>
                  <td className="p-4 whitespace-nowrap text-right">
                    <div className="flex gap-3 text-sm justify-end">
                      <button
                        onClick={() => onVer(item)}
                        className="text-muted hover:text-primary font-bold transition-colors inline-flex items-center gap-1 text-xs"
                        title="Ver contenido completo"
                      >
                        <FiEye size={14} /> Ver
                      </button>
                      <button
                        onClick={() => onEditar(item)}
                        className="text-muted hover:text-primary font-bold transition-colors inline-flex items-center gap-1 text-xs"
                        title="Editar plantilla"
                      >
                        <FiEdit2 size={14} /> Editar
                      </button>
                      <button
                        onClick={() => onEliminar(item)}
                        className="text-muted hover:text-danger font-bold transition-colors inline-flex items-center gap-1 text-xs"
                        title="Eliminar plantilla"
                      >
                        <FiTrash2 size={14} /> Eliminar
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
