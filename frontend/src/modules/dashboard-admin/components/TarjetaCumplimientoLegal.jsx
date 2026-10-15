export default function TarjetaCumplimientoLegal() {
  return (
    <div className="bg-surface rounded-xl p-6 border border-border shadow-md hover:shadow-lg transition-shadow">
      <div className="flex justify-between items-center mb-6">
        <div>
          <h3 className="font-bold text-foreground">Cumplimiento de términos legales</h3>
          <p className="text-xs font-medium text-muted mt-1">Ley 1755 de 2015 · últimos 30 días</p>
        </div>
        <span className="bg-neutral-soft text-muted text-xs font-bold px-2 py-1 rounded">—</span>
      </div>
      <div className="flex items-center gap-8 justify-center mt-8">
        <div className="relative w-40 h-40 rounded-full flex items-center justify-center bg-neutral-soft">
          <div className="w-28 h-28 bg-surface rounded-full flex flex-col items-center justify-center">
            <span className="text-3xl font-bold text-primary">—</span>
            <p className="text-xs font-medium text-muted">en término</p>
          </div>
        </div>
        <div className="space-y-4">
          <div className="flex items-center gap-2">
            <span className="w-3 h-3 rounded-full bg-chart-done"></span>
            <div>
              <span className="text-sm font-bold text-foreground block">—</span>
              <span className="text-xs font-medium text-muted">Respondidas en término</span>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-3 h-3 rounded-full bg-chart-overdue"></span>
            <div>
              <span className="text-sm font-bold text-foreground block">—</span>
              <span className="text-xs font-medium text-muted">Fuera de término legal</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
