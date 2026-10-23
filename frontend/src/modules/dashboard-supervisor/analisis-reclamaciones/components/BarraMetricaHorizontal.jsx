export default function BarraMetricaHorizontal({ label, val, max }) {
  const porcentaje = max > 0 ? (val / max) * 100 : 0

  return (
    <div>
      <div className="flex justify-between items-end mb-1.5">
        <span className="text-xs font-medium text-muted">{label}</span>
        <span className="text-xs font-bold text-foreground">{val}</span>
      </div>
      <div className="h-8 bg-neutral-soft rounded-full overflow-hidden w-full relative">
        <div
          className="absolute top-0 left-0 h-full bg-primary rounded-full transition-[width] duration-1000"
          style={{ width: `${porcentaje}%` }}
        />
      </div>
    </div>
  )
}
