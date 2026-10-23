import { FiSearch, FiLock } from 'react-icons/fi'

export default function ListaIntegrantes({ analistas, busqueda, onCambiarBusqueda, onSeleccionar, onResetPassword }) {
  return (
    <>
      <div className="flex justify-between items-center mb-6">
        <h3 className="font-bold text-foreground text-sm">Integrantes del equipo</h3>
        <div className="relative">
          <FiSearch className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
          <input
            type="text"
            placeholder="Buscar analista..."
            aria-label="Buscar analista por nombre o correo"
            value={busqueda}
            onChange={(e) => onCambiarBusqueda(e.target.value)}
            className="pl-9 pr-4 py-2 border border-border rounded-lg text-sm bg-surface outline-none focus:border-primary w-64"
          />
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {analistas.length === 0 ? (
          <div className="col-span-full p-8 text-center bg-surface border border-border rounded-xl text-muted text-sm">
            No se encontraron analistas asignados a tu equipo.
          </div>
        ) : (
          analistas.map((a) => (
            <div
              key={a.id || a.name}
              className="bg-surface border border-border rounded-xl p-6 shadow-sm flex flex-col hover:shadow-lg hover:-translate-y-1 transition-[box-shadow,transform] duration-300 group"
            >
              <div className="flex justify-between items-start mb-1">
                <h4 className="font-bold text-foreground group-hover:text-primary transition-colors">{a.name}</h4>
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation()
                    onResetPassword(e, a)
                  }}
                  aria-label={`Restablecer contraseña de ${a.name}`}
                  className="text-muted hover:text-primary transition-colors bg-neutral-soft/50 hover:bg-primary-soft p-1.5 rounded-md"
                  title="Restablecer contraseña"
                >
                  <FiLock size={14} />
                </button>
              </div>
              <p className="text-xs text-muted mb-3">{a.email}</p>
              <p className="text-[11px] font-bold text-success mb-6">Activo · Hace {a.time}</p>

              <div className="flex justify-between items-center mb-6">
                <div>
                  <p className="text-[10px] font-bold text-muted mb-1">Carga actual</p>
                  <p className="text-sm font-bold text-foreground">{a.load} tickets</p>
                </div>
                <div className="text-right">
                  <p className="text-[10px] font-bold text-muted mb-1">Por revisar</p>
                  <p className="text-sm font-bold text-foreground">{a.review}</p>
                </div>
              </div>

              <button
                type="button"
                onClick={() => onSeleccionar(a)}
                aria-label={`Consultar estadísticas de ${a.name}`}
                className="mt-auto w-full py-2 border border-border rounded-lg text-xs font-bold text-foreground group-hover:bg-neutral-soft group-hover:border-primary/30 transition-colors text-center cursor-pointer"
              >
                Consultar estadísticas
              </button>
            </div>
          ))
        )}
      </div>
    </>
  )
}
