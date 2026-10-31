import { useState } from 'react'

export default function SearchTicket() {
  const [searchTerm, setSearchTerm] = useState('')
  const [message, setMessage] = useState('')

  const handleSearch = () => {
    setMessage(searchTerm.trim()
      ? 'La consulta de tickets estará disponible cuando el backend exponga este servicio.'
      : 'Ingrese un número de radicado para buscar.')
  }

  return (
    <div className="max-w-7xl mx-auto relative">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-foreground">Trazabilidad de tickets</h1>
        <p className="text-muted text-sm mt-1">Busque un radicado para consultar sus datos, responsables y eventos.</p>
      </div>

      <div className="bg-surface rounded-xl border border-border shadow-sm p-6 mb-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="flex-1">
            <h2 className="text-sm font-bold text-foreground mb-1">Buscar ticket</h2>
            <p className="text-xs text-muted mb-0 md:mb-4">Consulte el historial completo por número de radicado</p>
          </div>
          <div className="flex items-stretch gap-2 w-full md:w-auto md:min-w-[400px]">
            <div className="relative flex-1">
              <span className="absolute left-3 top-1/2 -translate-y-1/2 text-muted">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
              </span>
              <input
                id="buscar-radicado-input"
                aria-label="Número de radicado"
                type="text"
                placeholder="Número de radicado"
                value={searchTerm}
                onChange={(event) => setSearchTerm(event.target.value)}
                className="w-full h-full border border-border rounded-md pl-10 pr-3 py-2.5 text-sm outline-none focus:border-primary"
              />
            </div>
            <button
              type="button"
              onClick={handleSearch}
              className="bg-primary text-surface px-6 py-2.5 rounded-md text-sm font-bold hover:bg-primary-hover transition-colors flex items-center justify-center"
            >
              Buscar
            </button>
          </div>
        </div>
      </div>

      {message && (
        <div role="status" className="bg-surface border border-border p-6 rounded-xl text-sm text-muted shadow-sm">
          {message}
        </div>
      )}
    </div>
  )
}
