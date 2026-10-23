import { useState, useEffect, useRef } from 'react'
import { FiSave, FiX } from 'react-icons/fi'

function EditorHeader({ plantillaEnEdicion, hasContent, onLimpiar, onCancelar }) {
  return (
    <div className="flex items-center justify-between pb-4 mb-4 border-b border-border">
      <div>
        <h2 className="font-bold text-foreground text-base">
          {plantillaEnEdicion ? 'Editar plantilla de respuesta' : 'Nueva plantilla de respuesta'}
        </h2>
        <p className="text-xs text-muted">
          Configure la estructura del borrador que usará la IA cuando la resolución sea de este tipo.
        </p>
      </div>
      <div className="flex items-center gap-2">
        {hasContent && !plantillaEnEdicion && (
          <button
            type="button"
            onClick={onLimpiar}
            className="text-xs text-muted hover:text-foreground border border-border rounded-lg px-2.5 py-1 transition-colors"
            title="Limpiar todos los campos del formulario"
          >
            Limpiar campos
          </button>
        )}
        {plantillaEnEdicion && (
          <button
            type="button"
            onClick={onCancelar}
            className="flex items-center gap-1 text-xs text-muted hover:text-foreground border border-border rounded-lg px-2.5 py-1 transition-colors"
          >
            <FiX size={14} /> Cancelar edición
          </button>
        )}
      </div>
    </div>
  )
}

function MarcadoresRapidosBar({ tags, onInsertar }) {
  return (
    <div className="flex items-center gap-1.5 flex-wrap">
      <span className="text-[11px] text-muted">Insertar rápido:</span>
      {tags.map((tag) => (
        <button
          key={tag}
          type="button"
          onClick={() => onInsertar(tag)}
          className="px-2 py-0.5 rounded bg-background border border-border text-[11px] font-mono text-primary hover:bg-primary-soft/50 transition-colors"
          title={`Insertar ${tag} en el cursor`}
        >
          {tag}
        </button>
      ))}
    </div>
  )
}

function useEditorPlantillaState({ plantillaEnEdicion, marcadorAInsertar, onMarcadorConsumido }) {
  const [prevPlantilla, setPrevPlantilla] = useState(plantillaEnEdicion)
  const [nombre, setNombre] = useState(plantillaEnEdicion?.nombre || '')
  const [tipoResolucion, setTipoResolucion] = useState(plantillaEnEdicion?.tipo_resolucion || 'procedente')
  const [contenido, setContenido] = useState(plantillaEnEdicion?.contenido || '')
  const [activa, setActiva] = useState(plantillaEnEdicion ? plantillaEnEdicion.activa !== false : true)
  const [errorValidacion, setErrorValidacion] = useState(null)
  const textareaRef = useRef(null)

  if (plantillaEnEdicion !== prevPlantilla) {
    setPrevPlantilla(plantillaEnEdicion)
    if (plantillaEnEdicion) {
      setNombre(plantillaEnEdicion.nombre || '')
      setTipoResolucion(plantillaEnEdicion.tipo_resolucion || 'procedente')
      setContenido(plantillaEnEdicion.contenido || '')
      setActiva(plantillaEnEdicion.activa !== false)
    } else {
      setNombre('')
      setTipoResolucion('procedente')
      setContenido('')
      setActiva(true)
    }
    setErrorValidacion(null)
  }

  // Insertar marcador en la posición del cursor si viene desde la guía o botones
  useEffect(() => {
    if (!marcadorAInsertar || !textareaRef.current) return

    const textarea = textareaRef.current
    const start = textarea.selectionStart || 0
    const end = textarea.selectionEnd || 0
    const nuevoTexto =
      contenido.substring(0, start) +
      marcadorAInsertar +
      contenido.substring(end)
    setContenido(nuevoTexto)

    const timer = setTimeout(() => {
      textarea.focus()
      textarea.setSelectionRange(
        start + marcadorAInsertar.length,
        start + marcadorAInsertar.length
      )
    }, 50)

    if (onMarcadorConsumido) {
      onMarcadorConsumido()
    }

    return () => clearTimeout(timer)
  }, [marcadorAInsertar, contenido, onMarcadorConsumido])

  const handleInsertarTagRapido = (tag) => {
    if (textareaRef.current) {
      const textarea = textareaRef.current
      const start = textarea.selectionStart || 0
      const end = textarea.selectionEnd || 0
      const nuevoTexto =
        contenido.substring(0, start) + tag + contenido.substring(end)
      setContenido(nuevoTexto)
      setTimeout(() => {
        textarea.focus()
        textarea.setSelectionRange(start + tag.length, start + tag.length)
      }, 50)
    } else {
      setContenido((prev) => prev + tag)
    }
  }

  const limpiarFormulario = () => {
    setNombre('')
    setTipoResolucion('procedente')
    setContenido('')
    setActiva(true)
    setErrorValidacion(null)
  }

  return {
    nombre,
    setNombre,
    tipoResolucion,
    setTipoResolucion,
    contenido,
    setContenido,
    activa,
    setActiva,
    errorValidacion,
    setErrorValidacion,
    textareaRef,
    handleInsertarTagRapido,
    limpiarFormulario,
  }
}

export default function EditorPlantilla({
  plantillaEnEdicion,
  onGuardar,
  onCancelar,
  guardando,
  marcadorAInsertar,
  onMarcadorConsumido,
}) {
  const {
    nombre,
    setNombre,
    tipoResolucion,
    setTipoResolucion,
    contenido,
    setContenido,
    activa,
    setActiva,
    errorValidacion,
    setErrorValidacion,
    textareaRef,
    handleInsertarTagRapido,
    limpiarFormulario,
  } = useEditorPlantillaState({
    plantillaEnEdicion,
    marcadorAInsertar,
    onMarcadorConsumido,
  })

  const handleCancelar = () => {
    limpiarFormulario()
    if (onCancelar) onCancelar()
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setErrorValidacion(null)

    if (!nombre.trim()) {
      setErrorValidacion('Por favor ingrese un nombre descriptivo para la plantilla.')
      return
    }

    if (!contenido.trim()) {
      setErrorValidacion('El contenido de la plantilla no puede estar vacío.')
      return
    }

    const exito = await onGuardar({
      nombre: nombre.trim(),
      tipo_resolucion: tipoResolucion,
      contenido: contenido.trim(),
      activa,
    })

    if (exito !== false) {
      limpiarFormulario()
    }
  }

  const tagsComunes = [
    '(fecha_respuesta)',
    '(numero_ticket)',
    '(nombre_solicitante)',
    '(resumen_reclamacion)',
    '(respuesta_formal)',
    '(accion_solucion)',
  ]

  return (
    <div className="bg-surface rounded-xl border border-border shadow-sm p-6 mb-8 transition-colors">
      <EditorHeader
        plantillaEnEdicion={plantillaEnEdicion}
        hasContent={Boolean(nombre || contenido)}
        onLimpiar={limpiarFormulario}
        onCancelar={handleCancelar}
      />

      {errorValidacion && (
        <div className="mb-4 p-3 bg-danger-soft border border-red-200 text-danger text-xs font-bold rounded-lg animate-fade-in-up">
          {errorValidacion}
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="md:col-span-2">
            <label htmlFor="plantilla-nombre" className="block text-xs font-bold text-foreground uppercase tracking-wider mb-1">
              Nombre de la plantilla <span className="text-danger">*</span>
            </label>
            <input
              id="plantilla-nombre"
              type="text"
              value={nombre}
              onChange={(e) => setNombre(e.target.value)}
              placeholder="Ej: Carta Aceptación - Procedente Reclamos Facturación"
              className="w-full border border-border rounded-lg p-2.5 text-sm outline-none bg-background focus:border-primary transition-colors"
              disabled={guardando}
            />
          </div>

          <div>
            <label htmlFor="plantilla-tipo-resolucion" className="block text-xs font-bold text-foreground uppercase tracking-wider mb-1">
              Tipo de resolución <span className="text-danger">*</span>
            </label>
            <select
              id="plantilla-tipo-resolucion"
              value={tipoResolucion}
              onChange={(e) => setTipoResolucion(e.target.value)}
              className="w-full border border-border rounded-lg p-2.5 text-sm outline-none bg-background focus:border-primary transition-colors font-medium"
              disabled={guardando}
            >
              <option value="procedente">Procedente (Favorable al usuario)</option>
              <option value="no_procedente">No procedente (Denegada)</option>
              <option value="parcial">Procedente parcial (Aceptación mixta)</option>
            </select>
          </div>
        </div>

        <div>
          <div className="flex items-center justify-between mb-1">
            <label htmlFor="plantilla-contenido" className="block text-xs font-bold text-foreground uppercase tracking-wider">
              Contenido de la plantilla <span className="text-danger">*</span>
            </label>
            <MarcadoresRapidosBar tags={tagsComunes} onInsertar={handleInsertarTagRapido} />
          </div>
          <textarea
            id="plantilla-contenido"
            ref={textareaRef}
            rows={8}
            value={contenido}
            onChange={(e) => setContenido(e.target.value)}
            placeholder={`Bogotá D.C., (fecha_respuesta)\n\nEstimado(a) (nombre_solicitante),\n\nEn atención a su comunicación radicada el (fecha_radicacion) bajo el número (numero_ticket), procedemos a manifestarle lo siguiente:\n\n1. HECHOS Y SOLICITUD\n(resumen_reclamacion)\n\n2. RESPUESTA Y FUNDAMENTACIÓN\n(respuesta_formal)\n\n3. ACCIONES A TOMAR\n(accion_solucion)\n\nCordialmente,\nEquipo de Servicio al Cliente`}
            className="w-full border border-border rounded-lg p-3 text-sm font-mono leading-relaxed outline-none bg-background focus:border-primary transition-colors resize-y min-h-[160px]"
            disabled={guardando}
          />
        </div>

        <div className="flex items-center justify-between pt-2">
          <label htmlFor="plantilla-activa" className="flex items-center gap-2 cursor-pointer select-none">
            <input
              id="plantilla-activa"
              type="checkbox"
              checked={activa}
              onChange={(e) => setActiva(e.target.checked)}
              className="w-4 h-4 rounded text-primary focus:ring-primary border-border cursor-pointer"
              disabled={guardando}
            />
            <span className="text-sm font-medium text-foreground">
              Plantilla activa para respuestas automáticas
            </span>
          </label>

          <div className="flex items-center gap-3">
            {plantillaEnEdicion && (
              <button
                type="button"
                onClick={handleCancelar}
                className="px-4 py-2 border border-border rounded-lg text-sm font-bold text-foreground hover:bg-neutral-soft transition-colors"
                disabled={guardando}
              >
                Cancelar
              </button>
            )}
            <button
              type="submit"
              disabled={guardando}
              className="px-6 py-2 bg-primary text-surface rounded-lg text-sm font-bold hover:bg-primary-hover flex items-center gap-2 transition-colors disabled:opacity-50 shadow-sm"
            >
              {guardando ? (
                <div className="w-4 h-4 border-2 border-surface border-t-transparent rounded-full animate-spin"></div>
              ) : (
                <>
                  <FiSave size={16} />
                  {plantillaEnEdicion ? 'Actualizar plantilla' : 'Guardar plantilla'}
                </>
              )}
            </button>
          </div>
        </div>
      </form>
    </div>
  )
}
