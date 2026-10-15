export default function TarjetaTicketsEstado() {
  const estados = ['Sin asignar', 'En análisis', 'Revisión', 'Respondida', 'Vencida']
  return (
    <div className="bg-surface rounded-xl p-6 border border-border shadow-md hover:shadow-lg transition-shadow">
      <div className="mb-6">
        <h3 className="font-bold text-foreground">Tickets por estado</h3>
        <p className="text-xs font-medium text-muted mt-1">Distribución del período actual</p>
      </div>
      <div className="h-40 flex items-end justify-around pb-2">
        {estados.map((estado) => (
          <div key={estado} className="flex flex-col items-center">
            <span className="text-xs font-bold text-foreground mb-1">—</span>
            <div className="w-12 h-0 rounded-t"></div>
            <span className="text-xs font-medium text-muted mt-2">{estado}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
