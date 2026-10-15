export default function EncabezadoPublico({ compacto = false }) {
  return (
    <div className={`flex items-center ${compacto ? 'gap-2' : 'gap-3'} mb-1`}>
      <div className={`${compacto ? 'w-8 h-8 rounded-lg' : 'w-9 h-9 rounded-xl shadow-sm'} bg-blue-600 flex items-center justify-center text-white`}>
        <svg width={compacto ? 18 : 20} height={compacto ? 18 : 20} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path></svg>
      </div>
      <div>
        <h1 className={`font-bold text-gray-900 leading-tight ${compacto ? 'text-lg' : 'text-xl'}`}>PQR Assist</h1>
        <p className="text-[10px] text-gray-500 font-bold tracking-widest uppercase">Gestión de solicitudes</p>
      </div>
    </div>
  )
}
