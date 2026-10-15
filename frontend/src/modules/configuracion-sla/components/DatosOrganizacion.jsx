import { FiPlus, FiEye } from 'react-icons/fi'

export default function DatosOrganizacion({ razonSocial, nit, idOrganizacion, formulario, onCrearFormulario, onEditarFormulario, onCopiarEnlace }) {
  const enlace = `${window.location.origin}/form/${idOrganizacion || ''}`

  return (
    <div className="flex-1 bg-surface rounded-xl border border-border shadow-sm p-6">
      <h2 className="text-sm font-bold text-foreground mb-6">Datos de la organización</h2>

      <div className="mb-4">
        <label className="block text-xs font-bold text-foreground mb-1">Razón social</label>
        <input type="text" value={razonSocial || ''} readOnly className="w-full border border-border rounded p-2 text-sm bg-neutral-soft outline-none text-foreground" />
      </div>

      <div className="mb-6">
        <label className="block text-xs font-bold text-foreground mb-1">NIT</label>
        <input type="text" value={nit || ''} readOnly className="w-full border border-border rounded p-2 text-sm bg-neutral-soft outline-none text-foreground" />
      </div>

      <div className="mb-4">
        <div className="flex justify-between items-end mb-1">
          <label className="block text-xs font-bold text-foreground">Enlace del formulario PQR público</label>
        </div>
        <div className="flex gap-2">
          <input type="text" value={enlace} readOnly className="flex-1 border border-primary-soft bg-primary-soft/30 rounded p-2 text-sm text-primary outline-none" />
          <button onClick={() => onCopiarEnlace(enlace)} className="border border-border text-foreground font-bold text-sm px-4 rounded hover:bg-neutral-soft transition-colors">Copiar</button>
        </div>
      </div>

      <p className="text-xs text-muted mb-4 font-medium">
        {formulario.title}<br />
        {formulario.fields.length} campos configurados
      </p>

      <div className="flex gap-3 mb-2">
        <button onClick={onCrearFormulario} className="text-primary font-bold text-sm flex items-center gap-1 border border-border rounded px-3 py-1.5 hover:bg-neutral-soft transition-colors">
          <FiPlus /> Crear formulario
        </button>
        <button onClick={onEditarFormulario} className="text-foreground font-bold text-sm border border-border rounded px-3 py-1.5 hover:bg-neutral-soft transition-colors">
          Editar formulario
        </button>
        <a href={`/form/${idOrganizacion || ''}`} target="_blank" rel="noreferrer" className="text-primary font-bold text-sm flex items-center gap-1 hover:underline ml-2 transition-colors">
          <FiEye /> Abrir formulario
        </a>
      </div>
    </div>
  )
}
