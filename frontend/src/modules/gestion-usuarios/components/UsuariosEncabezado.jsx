export default function UsuariosEncabezado({ onAsignarAnalistas, onCrearUsuario }) {
  return (
    <div className="flex justify-between items-end mb-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Gestión de usuarios</h1>
        <p className="text-muted text-sm mt-1">Administre los supervisores y analistas de su organización.</p>
      </div>
      <div className="flex gap-3">
        <button onClick={onAsignarAnalistas} className="px-4 py-2 text-foreground font-bold border border-border rounded-md hover:bg-neutral-soft text-sm transition-colors bg-surface shadow-sm">
          Asignar analistas
        </button>
        <button onClick={onCrearUsuario} className="px-4 py-2 bg-primary hover:bg-primary-hover text-surface rounded-md text-sm font-bold transition-colors shadow-sm">
          + Crear usuario
        </button>
      </div>
    </div>
  )
}
