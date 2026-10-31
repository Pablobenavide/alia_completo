export default function RestrictedAccess() {
  return (
    <div className="max-w-4xl mx-auto my-12 p-8 bg-surface rounded-xl border border-border shadow-sm text-center">
      <h2 className="text-xl font-bold text-foreground mb-2">Acceso restringido</h2>
      <p className="text-sm text-muted">
        Solo el usuario con rol <strong>Maestro</strong> de la organización tiene permisos para ver y parametrizar los términos de respuesta de la entidad.
      </p>
    </div>
  )
}
