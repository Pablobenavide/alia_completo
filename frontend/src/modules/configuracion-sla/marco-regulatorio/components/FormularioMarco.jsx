export default function FormularioMarco({ modoEdicion, formData, onCambiar, onGuardar, onCancelar }) {
  return (
    <div className="bg-white p-6 rounded-xl border border-blue-200 shadow-md mb-8 animate-fade-in-down">
      <h2 className="text-lg font-bold text-gray-900 mb-4">
        {modoEdicion === 'crear' ? 'Crear Marco Regulatorio' : 'Editar Marco Regulatorio'}
      </h2>
      <form onSubmit={onGuardar}>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
          <div>
            <label htmlFor="marco-nombre" className="block text-sm font-medium text-gray-700 mb-1">Nombre de la norma</label>
            <input
              id="marco-nombre"
              aria-label="Nombre de la norma"
              type="text"
              value={formData.nombre}
              onChange={e => onCambiar({ ...formData, nombre: e.target.value })}
              required
              className="w-full border border-gray-300 rounded-md p-2 text-sm outline-none focus:border-blue-500"
            />
          </div>
          <div className="flex items-center mt-6">
            <label className="flex items-center gap-2 cursor-pointer text-sm text-gray-700">
              <input
                type="checkbox"
                checked={formData.activa}
                onChange={e => onCambiar({ ...formData, activa: e.target.checked })}
                className="w-4 h-4 text-blue-600"
              />
              Habilitar marco en el sistema
            </label>
          </div>
          <div className="md:col-span-2">
            <label htmlFor="marco-descripcion" className="block text-sm font-medium text-gray-700 mb-1">Descripción / Notas</label>
            <textarea
              id="marco-descripcion"
              aria-label="Descripción / Notas"
              value={formData.descripcion}
              onChange={e => onCambiar({ ...formData, descripcion: e.target.value })}
              className="w-full border border-gray-300 rounded-md p-2 text-sm outline-none focus:border-blue-500 h-20"
            ></textarea>
          </div>
        </div>
        <div className="flex justify-end gap-3 pt-4 border-t border-gray-100">
          <button
            type="button"
            onClick={onCancelar}
            className="px-4 py-2 text-gray-700 hover:bg-gray-100 rounded text-sm font-medium transition-colors"
          >
            Cancelar
          </button>
          <button
            type="submit"
            className="bg-blue-600 text-white px-4 py-2 rounded text-sm font-medium hover:bg-blue-700 transition-colors"
          >
            Guardar cambios
          </button>
        </div>
      </form>
    </div>
  )
}
