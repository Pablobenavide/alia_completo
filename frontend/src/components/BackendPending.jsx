export default function BackendPending({ title, description }) {
  return (
    <section className="mx-auto max-w-7xl">
      <h1 className="text-2xl font-bold text-foreground">{title}</h1>
      <div className="mt-4 rounded-xl border border-border bg-surface p-5">
        <p className="text-sm font-bold text-foreground">Integración pendiente del backend</p>
        <p className="mt-2 text-sm text-muted">{description}</p>
        <p className="mt-2 text-xs text-muted">
          Esta pantalla no muestra datos de ejemplo ni confirma operaciones hasta que exista el endpoint correspondiente.
        </p>
      </div>
    </section>
  )
}
