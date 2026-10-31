export default function TokensPerDayChart({ tokensPorDia }) {
  const maxTokensDia = tokensPorDia.length
    ? Math.max(...tokensPorDia.map((d) => d.tokens))
    : 0

  return (
    <div className="bg-surface rounded-xl p-6 border border-border shadow-sm">
      <h3 className="font-bold text-foreground text-sm mb-1">Consumo de tokens por día</h3>
      <p className="text-xs font-medium text-muted mb-6">Últimos 14 días</p>
      <div className="flex items-end justify-between gap-1 h-40">
        {tokensPorDia.map((d) => (
          <div key={d.label} className="flex flex-col items-center flex-1">
            <span className="text-[9px] font-bold text-foreground mb-1">
              {Math.round(d.tokens / 1000)}k
            </span>
            <div
              className="w-full bg-chart-ai rounded-t"
              style={{ height: `${(d.tokens / maxTokensDia) * 100}%` }}
            />
          </div>
        ))}
      </div>
      <div className="flex justify-between mt-2 text-[9px] font-bold text-muted uppercase tracking-widest">
        {tokensPorDia.length > 0 && (
          <>
            <span>{tokensPorDia[0].label}</span>
            <span>{tokensPorDia[Math.floor(tokensPorDia.length / 2)].label}</span>
            <span>{tokensPorDia[tokensPorDia.length - 1].label}</span>
          </>
        )}
      </div>
    </div>
  )
}
