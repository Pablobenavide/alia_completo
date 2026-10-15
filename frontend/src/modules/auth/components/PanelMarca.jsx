import { FiCheck, FiMessageSquare } from 'react-icons/fi'

export default function PanelMarca() {
  return (
    <div
      className="hidden lg:flex w-1/2 flex-col justify-between p-14 relative overflow-hidden"
      style={{ background: 'linear-gradient(160deg, var(--navy) 0%, var(--primary) 100%)' }}
    >
      {/* Halos orgánicos */}
      <div className="absolute -top-40 -right-32 w-[30rem] h-[30rem] rounded-full bg-primary/30 blur-3xl"></div>
      <div className="absolute top-1/4 -left-32 w-[26rem] h-[26rem] rounded-full bg-accent/25 blur-3xl"></div>
      <div className="absolute -bottom-40 right-1/4 w-[28rem] h-[28rem] rounded-full bg-primary/20 blur-3xl"></div>

      <div className="relative">
        <div className="flex items-center gap-3 mb-16">
          <div className="w-10 h-10 bg-surface/10 border border-surface/20 rounded-xl flex items-center justify-center text-surface">
            <FiMessageSquare size={20} />
          </div>
          <div>
            <h1 className="font-bold leading-tight text-lg text-surface">ALIA</h1>
            <p className="text-[10px] text-surface/55 uppercase tracking-[0.2em] font-semibold">Gestión de solicitudes</p>
          </div>
        </div>

        <p className="text-[11px] font-semibold text-surface/50 uppercase tracking-[0.2em] mb-7">
          Gestión clara · Respuestas responsables
        </p>

        <h2 className="text-[3rem] font-bold leading-[1.06] text-surface">
          Su atención,<br />organizada.
        </h2>
        <p className="text-3xl font-light text-surface/55 leading-tight mt-2 mb-8">
          Su equipo, en control.
        </p>

        <p className="text-surface/70 text-lg max-w-md leading-relaxed">
          Centralice sus PQR, encuentre el contexto necesario y prepare respuestas con IA.
          Cada decisión sigue en manos de su equipo.
        </p>
      </div>

      <div className="relative max-w-md space-y-5">
        <div className="flex items-center gap-4">
          <FiCheck className="text-surface/70 shrink-0" size={16} />
          <p className="text-sm text-surface/70">Solicitud, documentos y trazabilidad en un solo lugar.</p>
        </div>
        <div className="h-px w-full bg-surface/15"></div>
        <div className="flex items-center gap-4">
        </div>
      </div>
    </div>
  )
}
