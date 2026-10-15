import { PARAMETROS_SLA } from '../data/organizacionMock'

export default function ParametrosSla({ slaParams, onCambiar, onGuardar }) {
  return (
    <div className="bg-surface rounded-xl border border-border shadow-sm p-6 mb-8">
      <div className="flex justify-between items-start mb-6">
        <div>
          <h2 className="text-sm font-bold text-foreground">Parámetros de SLA</h2>
          <p className="text-xs font-medium text-muted mt-1">Días hábiles máximos para emitir una respuesta.</p>
        </div>
        <button onClick={onGuardar} className="border border-border rounded-md text-sm font-bold px-4 py-2 hover:bg-neutral-soft transition-colors text-foreground">Guardar cambios</button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        {PARAMETROS_SLA.map(parametro => (
          <div key={parametro.key}>
            <label className="block text-xs font-bold text-foreground mb-1">{parametro.label}</label>
            <div className="relative">
              <input
                type="number"
                value={slaParams[parametro.key] ?? ''}
                onChange={e => onCambiar({ ...slaParams, [parametro.key]: e.target.value === '' ? '' : Number(e.target.value) })}
                className="w-full border border-border rounded p-2 text-sm outline-none pr-10 text-foreground focus:border-primary"
              />
              <span className="absolute right-3 top-2 text-xs font-bold text-muted">días</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
