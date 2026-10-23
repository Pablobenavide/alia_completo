import { FiFileText, FiClock } from 'react-icons/fi'

export default function TablaDocumentos({ documentos, onAccion }) {
  return (
    <div className="bg-surface rounded-xl border border-border shadow-sm overflow-hidden">
      <div className="p-4 border-b border-border bg-surface">
        <h2 className="font-bold text-foreground text-sm">
          Documentos cargados <span className="text-muted font-normal">({documentos.length})</span>
        </h2>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="bg-background text-xs font-bold text-muted uppercase border-b border-border">
            <tr>
              <th className="p-4">Documento</th>
              <th className="p-4">Fecha de cargue</th>
              <th className="p-4">Indexación</th>
              <th className="p-4 text-right">Acciones</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border text-foreground">
            {documentos.length === 0 ? (
              <tr>
                <td colSpan={4} className="p-8 text-center text-muted text-sm">
                  No hay documentos cargados en la base de conocimiento de su organización.
                </td>
              </tr>
            ) : (
              documentos.map((doc) => (
                <tr key={doc.id} className="hover:bg-background transition-colors">
                  <td className="p-4">
                    <div className="flex items-center gap-2.5">
                      <FiFileText className="text-primary shrink-0" size={16} />
                      <div className="min-w-0">
                        <div className="font-bold text-foreground truncate">{doc.nombre}</div>
                        <div className="text-xs text-muted mt-0.5">
                          {doc.departmentCode ? `Área: ${doc.departmentCode}` : 'Documento institucional para fundamentación RAG'}
                          {doc.chunks ? ` · ${doc.chunks} fragmento(s)` : ''}
                        </div>
                      </div>
                    </div>
                  </td>
                  <td className="p-4 text-xs font-medium text-foreground whitespace-nowrap">
                    <span className="flex items-center gap-1.5 text-muted">
                      <FiClock size={12} className="shrink-0" />
                      <span className="text-foreground font-semibold">{doc.fecha || '—'}</span>
                    </span>
                  </td>
                  <td className="p-4 whitespace-nowrap">
                    <span className={`px-2 py-1 rounded text-xs font-bold ${
                      doc.indexacion === 'Indexado' ? 'bg-success-soft text-success' :
                      doc.indexacion === 'Procesando' ? 'bg-warning-soft text-warning' :
                      'bg-danger-soft text-danger'
                    }`}>
                      {doc.indexacion}
                    </span>
                  </td>
                  <td className="p-4 whitespace-nowrap">
                    <div className="flex gap-4 text-sm justify-end">
                      <button
                        type="button"
                        onClick={() => onAccion(doc, 'actualizar')}
                        className="text-muted hover:text-primary font-bold transition-colors cursor-pointer"
                      >
                        Actualizar
                      </button>
                      <button
                        type="button"
                        onClick={() => onAccion(doc, 'eliminar')}
                        className="text-muted hover:text-danger font-bold transition-colors cursor-pointer"
                      >
                        Eliminar
                      </button>
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
