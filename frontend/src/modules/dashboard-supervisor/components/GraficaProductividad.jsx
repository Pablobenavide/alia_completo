import { etiquetasSemanas } from '../data/dashboardSupervisorMock'

export default function GraficaProductividad() {
  return (
    <div className="lg:col-span-2 bg-surface rounded-xl border border-border p-6 shadow-sm">
      <div className="flex justify-between items-start mb-8">
        <div>
          <h3 className="font-bold text-foreground text-sm">Productividad y precisión IA</h3>
          <p className="text-xs text-muted font-medium mt-1">Evolución de las últimas 8 semanas</p>
        </div>
        <div className="flex gap-4">
          <span className="text-xs font-bold text-muted flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-primary"></span> Tickets</span>
          <span className="text-xs font-bold text-muted flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-purple-500"></span> Precisión</span>
        </div>
      </div>

      <div className="w-full h-48 relative mb-4">
        {/* Líneas de referencia */}
        <div className="absolute inset-0 flex flex-col justify-between">
          <div className="border-t border-border w-full"></div>
          <div className="border-t border-border w-full"></div>
          <div className="border-t border-border w-full"></div>
          <div className="border-t border-border w-full"></div>
          <div className="border-t border-border w-full"></div>
        </div>

        {/* Series */}
        <svg viewBox="0 0 100 40" className="absolute inset-0 w-full h-full overflow-visible" preserveAspectRatio="none">
          {etiquetasSemanas.length > 0 && (
            <>
              <path
                d="M 0 32 Q 10 31 20 30 T 40 28 T 60 22 T 80 18 T 100 15"
                fill="none"
                stroke="var(--chart-ai)"
                strokeWidth="1.5"
                strokeDasharray="2 2"
              />
              <path
                d="M 0 36 C 10 35, 20 28, 30 27 C 40 28, 50 18, 60 19 C 70 12, 80 14, 90 8 C 95 6, 98 8, 100 7"
                fill="none"
                stroke="var(--primary)"
                strokeWidth="1.5"
                className="drop-shadow-sm"
              />
            </>
          )}
        </svg>
      </div>

      <div className="flex justify-between text-[9px] font-bold text-muted uppercase tracking-widest mt-2 px-1">
        {etiquetasSemanas.map(etiqueta => (
          <span key={etiqueta}>{etiqueta}</span>
        ))}
      </div>
    </div>
  )
}
