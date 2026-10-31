export default function BrandPanel() {
  return (
    <div className="hidden lg:flex lg:w-1/2 min-h-screen flex-col justify-between p-12 relative z-10 pointer-events-none self-stretch">
      {/* Encabezado / Logo superior: ALIA - GESTIÓN DE SOLICITUDES con z-index 10 */}
      <div className="flex items-center gap-3 select-none pointer-events-auto">
        <img
            src="/ALIA_LOGOS/ALIA_V5.svg"
            alt=""
            aria-hidden="true"
            className="h-20 w-20 object-contain"
          />
        <div>
          <h1 className="font-bold leading-tight text-lg text-white tracking-wide">ALIA</h1>
          <p className="text-[10px] text-white/70 uppercase tracking-[0.2em] font-semibold">
            Gestión de solicitudes
          </p>
        </div>
      </div>

      {/* Pie sutil de versión o lema de marca */}
      <div className="select-none pointer-events-auto">
        <p className="text-xs text-white/40 tracking-wider uppercase font-medium">
          ALIA · Asistente Lógico de Inteligencia y Atención.
        </p>
      </div>
    </div>
  )
}
