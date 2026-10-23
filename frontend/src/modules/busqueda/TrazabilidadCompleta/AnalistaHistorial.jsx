import { useState } from 'react'
import { FiSearch } from 'react-icons/fi'

export default function AnalistaHistorial() {
  const [searchTerm, setSearchTerm] = useState('')

  return (
    <div className="max-w-7xl mx-auto pb-12 animate-fade-in-up">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-foreground">Historial de respuestas</h1>
        <p className="text-sm text-muted mt-1 font-medium">PQR revisadas y enviadas por usted.</p>
      </div>

      <div className="bg-surface border border-border rounded-xl shadow-sm overflow-hidden flex flex-col">
        <div className="p-4 border-b border-border flex flex-col md:flex-row gap-4 justify-between items-center bg-background">
          <div className="relative w-full md:w-96">
            <FiSearch className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
            <input
              id="historial-busqueda-ticket"
              aria-label="Buscar por número de ticket"
              type="text"
              placeholder="Buscar por número de ticket"
              value={searchTerm}
              onChange={(event) => setSearchTerm(event.target.value)}
              className="pl-9 pr-4 py-2 w-full border border-border rounded-lg text-sm bg-surface outline-none focus:border-primary"
            />
          </div>
          <div className="flex gap-3">
            <select aria-label="Filtrar por tipo de trámite" className="border border-border text-sm rounded outline-none px-3 py-2 bg-surface text-foreground focus:border-primary">
              <option>Todos los tipos</option>
              <option>Petición</option>
              <option>Queja</option>
              <option>Reclamo</option>
            </select>
            <select aria-label="Filtrar por período de tiempo" className="border border-border text-sm rounded outline-none px-3 py-2 bg-surface text-foreground focus:border-primary">
              <option>Últimos 30 días</option>
              <option>Este año</option>
            </select>
          </div>
        </div>

        <div className="w-full overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-border">
                <th className="py-4 px-6 text-[10px] font-bold text-muted uppercase tracking-wider">Ticket</th>
                <th className="py-4 px-6 text-[10px] font-bold text-muted uppercase tracking-wider">Asunto</th>
                <th className="py-4 px-6 text-[10px] font-bold text-muted uppercase tracking-wider">Tipo</th>
                <th className="py-4 px-6 text-[10px] font-bold text-muted uppercase tracking-wider">Enviada</th>
                <th className="py-4 px-6 text-[10px] font-bold text-muted uppercase tracking-wider">Resultado</th>
                <th className="py-4 px-6 text-[10px] font-bold text-muted uppercase tracking-wider text-right">Acción</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td colSpan="6" className="py-8 px-6 text-sm text-muted text-center">
                  El historial estará disponible cuando el backend exponga el servicio de consulta.
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <div className="p-4 border-t border-border flex justify-between items-center bg-background">
          <span className="text-xs text-muted font-medium">0 respuestas disponibles</span>
          <div className="flex gap-2">
            <button className="px-3 py-1 border border-border rounded text-xs font-bold text-muted cursor-not-allowed" disabled>Anterior</button>
            <button className="px-3 py-1 border border-border rounded text-xs font-bold text-muted cursor-not-allowed" disabled>Siguiente</button>
          </div>
        </div>
      </div>
    </div>
  )
}
