export default function TablaDocumentos({ documentos, onAccion }) {
  return (
    <div className="bg-surface rounded-xl border border-border shadow-sm overflow-hidden">
      <div className="p-4 border-b border-border bg-surface">
        <h2 className="font-bold text-foreground text-sm">
          Documentos cargados <span className="text-muted font-normal">({documentos.length})</span>
        </h2>
      </div>

      <table className="w-full text-left text-sm">
        <thead className="bg-background text-xs font-bold text-muted uppercase border-b border-border">
          <tr>
            <th className="p-4">Documento</th>
            <th className="p-4">Fecha</th>
            <th className="p-4">Indexación</th>
            <th className="p-4 text-right">Acciones</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-border text-foreground">
          {documentos.map((doc) => (
            <tr key={doc.id} className="hover:bg-background transition-colors">
              <td className="p-4">
                <div className="font-bold text-foreground">{doc.nombre}</div>
                <div className="text-xs text-muted mt-0.5">Documento de referencia para las respuestas de la organización.</div>
              </td>
              <td className="p-4 text-xs font-medium">{doc.fecha}</td>
              <td className="p-4">
                <span className={`px-2 py-1 rounded text-xs font-bold ${
                  doc.indexacion === 'Indexado' ? 'bg-success-soft text-success' :
                  doc.indexacion === 'Procesando' ? 'bg-warning-soft text-warning' :
                  'bg-danger-soft text-danger'
                }`}>
                  {doc.indexacion}
                </span>
              </td>
              <td className="p-4">
                <div className="flex gap-4 text-sm justify-end">
                  <button onClick={() => onAccion(doc, 'actualizar')} className="text-muted hover:text-primary font-bold transition-colors">Actualizar</button>
                  <button onClick={() => onAccion(doc, 'eliminar')} className="text-muted hover:text-danger font-bold transition-colors">Eliminar</button>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
