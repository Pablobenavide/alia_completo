import { useState } from 'react'
import { FiPlus, FiCheck, FiTrash2, FiTag, FiX } from 'react-icons/fi'

export default function OrganizationAreas({
  areas = [],
  cargando = false,
  guardando = false,
  mostrarFormulario = false,
  onToggleFormulario,
  onCrearArea,
  onEliminarArea,
  isMaestro = true,
}) {
  const [nuevoCodigo, setNuevoCodigo] = useState('')
  const [nuevoNombre, setNuevoNombre] = useState('')
  const [nuevaDescripcion, setNuevaDescripcion] = useState('')
  const [errorLocal, setErrorLocal] = useState('')
  const [areaAEliminar, setAreaAEliminar] = useState(null)

  const resetForm = () => {
    setNuevoCodigo('')
    setNuevoNombre('')
    setNuevaDescripcion('')
    setErrorLocal('')
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setErrorLocal('')

    const cod = nuevoCodigo.trim().toUpperCase()
    const nom = nuevoNombre.trim()

    if (!cod || cod.length < 2) {
      setErrorLocal('El código del área debe tener al menos 2 caracteres.')
      return
    }

    if (!nom || nom.length < 2) {
      setErrorLocal('El nombre del área debe tener al menos 2 caracteres.')
      return
    }

    const exito = await onCrearArea({
      codigo: cod,
      nombre: nom,
      descripcion: nuevaDescripcion.trim(),
    })

    if (exito) {
      resetForm()
    }
  }

  const handleCancelar = () => {
    resetForm()
    onToggleFormulario(false)
  }

  const handleConfirmarEliminacion = async () => {
    if (!areaAEliminar) return
    const id = areaAEliminar.id_area || areaAEliminar.codigo
    const exito = await onEliminarArea(id, areaAEliminar.codigo)
    if (exito) {
      setAreaAEliminar(null)
    }
  }

  return (
    <div className="bg-surface rounded-xl border border-border shadow-sm p-6 mb-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6 pb-4 border-b border-border/60">
        <div>
          <div className="flex items-center gap-2">
            <div>
              <h2 className="text-base font-bold text-foreground">Áreas de la organización</h2>
              <p className="text-xs text-muted mt-0.5">
                Áreas y departamentos existentes para asignación de PQRs, triaje y base de conocimiento.
              </p>
            </div>
          </div>
        </div>

        {isMaestro && !mostrarFormulario && (
          <button
            type="button"
            onClick={() => {
              resetForm()
              onToggleFormulario(true)
            }}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-primary text-white text-xs font-bold hover:bg-primary/90 transition-colors shadow-sm self-start sm:self-auto"
          >
            <FiPlus size={14} /> Crear nueva área
          </button>
        )}
      </div>

      {/* Formulario para crear nueva área */}
      {mostrarFormulario && (
        <form
          onSubmit={handleSubmit}
          className="mb-6 p-5 rounded-xl border border-primary/20 bg-primary-soft/10 transition-all animate-fadeIn"
        >
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-bold text-foreground flex items-center gap-2">
              <FiTag className="text-primary" /> Registrar nueva área o departamento
            </h3>
            <button
              type="button"
              onClick={handleCancelar}
              className="text-muted hover:text-foreground p-1 transition-colors"
              title="Cancelar"
            >
              <FiX size={16} />
            </button>
          </div>

          {errorLocal && (
            <div className="mb-4 p-2.5 rounded bg-danger/10 border border-danger/30 text-danger text-xs font-medium">
              {errorLocal}
            </div>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
            <div>
              <label htmlFor="area-codigo" className="block text-xs font-bold text-foreground mb-1">
                Código del área <span className="text-danger">*</span>
              </label>
              <input
                id="area-codigo"
                type="text"
                value={nuevoCodigo}
                onChange={(e) => setNuevoCodigo(e.target.value.toUpperCase())}
                placeholder="EJ: FACTURACION, GARANTIAS, LEGAL"
                disabled={guardando}
                className="w-full border border-border rounded-lg p-2.5 text-xs bg-surface outline-none text-foreground font-mono uppercase focus:border-primary focus:ring-1 focus:ring-primary disabled:opacity-50"
              />
              <p className="text-[11px] text-muted mt-1">Identificador en mayúsculas usado para filtros y enrutamiento.</p>
            </div>

            <div>
              <label htmlFor="area-nombre" className="block text-xs font-bold text-foreground mb-1">
                Nombre descriptivo <span className="text-danger">*</span>
              </label>
              <input
                id="area-nombre"
                type="text"
                value={nuevoNombre}
                onChange={(e) => setNuevoNombre(e.target.value)}
                placeholder="EJ: Facturación y Cobranza, Asuntos Legales"
                disabled={guardando}
                className="w-full border border-border rounded-lg p-2.5 text-xs bg-surface outline-none text-foreground focus:border-primary focus:ring-1 focus:ring-primary disabled:opacity-50"
              />
              <p className="text-[11px] text-muted mt-1">Nombre visible para analistas, supervisores y maestros.</p>
            </div>
          </div>

          <div className="mb-4">
            <label htmlFor="area-descripcion" className="block text-xs font-bold text-foreground mb-1">
              Descripción y responsabilidades (opcional)
            </label>
            <input
              id="area-descripcion"
              type="text"
              value={nuevaDescripcion}
              onChange={(e) => setNuevaDescripcion(e.target.value)}
              placeholder="EJ: Trámites relacionados con pagos, facturas de compras y cartera"
              disabled={guardando}
              className="w-full border border-border rounded-lg p-2.5 text-xs bg-surface outline-none text-foreground focus:border-primary focus:ring-1 focus:ring-primary disabled:opacity-50"
            />
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={handleCancelar}
              disabled={guardando}
              className="px-4 py-2 border border-border rounded-lg text-xs font-bold text-foreground hover:bg-neutral-soft transition-colors disabled:opacity-50"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={guardando}
              className="px-4 py-2 rounded-lg bg-primary text-white text-xs font-bold hover:bg-primary/90 transition-colors disabled:opacity-50 flex items-center gap-1.5 shadow-sm"
            >
              <FiCheck size={14} />
              {guardando ? 'Guardando...' : 'Guardar área'}
            </button>
          </div>
        </form>
      )}

      {/* Lista de áreas existentes */}
      {cargando ? (
        <div className="py-8 text-center text-xs text-muted flex flex-col items-center justify-center gap-2">
          <div className="w-6 h-6 border-2 border-primary border-t-transparent rounded-full animate-spin"></div>
          <span>Cargando áreas de la organización...</span>
        </div>
      ) : areas.length === 0 ? (
        <div className="py-8 text-center rounded-xl border border-dashed border-border bg-neutral-soft/30">
          <p className="text-xs font-bold text-foreground">No hay áreas configuradas aún</p>
          <p className="text-[11px] text-muted mt-0.5">Crea la primera área utilizando el botón superior.</p>
        </div>
      ) : (
        <div>
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-bold text-foreground">
              Áreas configuradas ({areas.length})
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3.5">
            {areas.map((area) => (
              <div
                key={area.id_area || area.codigo}
                className="relative p-4 rounded-xl border border-border/80 bg-surface hover:border-primary/40 hover:shadow-xs transition-all flex flex-col justify-between group"
              >
                {isMaestro && (
                  <button
                    type="button"
                    onClick={() => setAreaAEliminar(area)}
                    disabled={guardando}
                    className="absolute top-3.5 right-3.5 text-muted hover:text-danger p-1 rounded hover:bg-danger/10 transition-colors"
                    title={`Eliminar área ${area.nombre}`}
                    aria-label={`Eliminar área ${area.nombre}`}
                  >
                    <FiTrash2 size={15} />
                  </button>
                )}

                <div className="pr-7">

                  <h4 className="text-sm font-bold text-foreground mb-1 leading-snug">
                    {area.nombre}
                  </h4>

                  <p className="text-xs text-muted line-clamp-2">
                    {area.descripcion || 'Sin descripción especificada para esta área.'}
                  </p>
                </div>

                <div className="mt-3 pt-2.5 border-t border-border/40 flex items-center justify-between text-[11px] text-muted">
                  <span>Asignable a PQRs</span>
                  {area.fecha_creacion && (
                    <span>{new Date(area.fecha_creacion).toLocaleDateString()}</span>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Modal de confirmación para eliminar área */}
      {areaAEliminar && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-xs animate-fadeIn">
          <div className="bg-surface rounded-xl border border-border shadow-2xl max-w-md w-full p-6 animate-scaleIn">
            <div className="flex items-center gap-3 mb-4 text-danger">
              <div className="w-10 h-10 rounded-full bg-danger/10 flex items-center justify-center shrink-0">
                <FiTrash2 size={20} />
              </div>
              <div>
                <h3 className="text-base font-bold text-foreground">¿Eliminar área?</h3>
                <p className="text-xs text-muted">Esta acción removerá el área de la organización.</p>
              </div>
            </div>

            <p className="text-xs text-foreground mb-6 leading-relaxed">
              ¿Estás seguro de que deseas eliminar el área{' '}
              <strong className="font-bold text-foreground">"{areaAEliminar.nombre}"</strong> (
              <span className="font-mono text-primary font-bold">{areaAEliminar.codigo}</span>)?
            </p>

            <div className="flex justify-end gap-2.5">
              <button
                type="button"
                onClick={() => setAreaAEliminar(null)}
                disabled={guardando}
                className="px-4 py-2 border border-border rounded-lg text-xs font-bold text-foreground hover:bg-neutral-soft transition-colors disabled:opacity-50"
              >
                Cancelar
              </button>
              <button
                type="button"
                onClick={handleConfirmarEliminacion}
                disabled={guardando}
                className="px-4 py-2 rounded-lg bg-danger text-white text-xs font-bold hover:bg-danger/90 transition-colors disabled:opacity-50 flex items-center gap-1.5 shadow-sm"
              >
                <FiTrash2 size={13} />
                {guardando ? 'Eliminando...' : 'Eliminar área'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
