export default function FrameworksTable({ marcos, onToggleActiva, onEditar }) {
  return (
    <div className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
      <table className="w-full text-left text-sm">
        <thead className="bg-gray-50 text-gray-500 border-b border-gray-200">
          <tr>
            <th className="p-4 font-medium w-16">Selección</th>
            <th className="p-4 font-medium">Normativa</th>
            <th className="p-4 font-medium">Descripción</th>
            <th className="p-4 font-medium text-right">Acciones</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-200">
          {marcos.map(marco => (
            <tr key={marco.id} className="hover:bg-gray-50 transition-colors">
              <td className="p-4 text-center">
                <input
                  type="checkbox"
                  checked={marco.activa}
                  onChange={() => onToggleActiva(marco.id)}
                  className="w-4 h-4 text-blue-600 rounded border-gray-300 focus:ring-blue-500 cursor-pointer"
                  title="Puede seleccionar múltiples marcos regulatorios a la vez"
                />
              </td>
              <td className="p-4 font-medium text-gray-900">{marco.nombre}</td>
              <td className="p-4 text-gray-600">{marco.descripcion}</td>
              <td className="p-4 text-right">
                <button
                  onClick={() => onEditar(marco)}
                  className="text-blue-600 hover:text-blue-800 font-medium text-sm"
                >
                  Editar
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="p-4 bg-blue-50/50 border-t border-gray-200 text-xs text-blue-700">
        <strong>Nota:</strong> Puede dejar una normativa seleccionada, pero también tiene la posibilidad de seleccionar otra(s) más para que apliquen simultáneamente.
      </div>
    </div>
  )
}
