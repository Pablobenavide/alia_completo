"""Excepciones de dominio para el Gestor de Persistencia (HU-22)."""

class PersistenciaError(Exception):
    """Error base de operaciones de persistencia."""
    pass

class DraftAlreadySavedError(PersistenciaError):
    """El borrador de la IA nunca se sobrescribe tras el primer guardado."""
    pass

class DraftConfirmationError(PersistenciaError):
    """Fallo en la confirmación de guardado exitoso antes de exponer el borrador."""
    pass

class SolicitudHuerfanaError(PersistenciaError):
    """Error transaccional que previene dejar una solicitud huérfana sin borrador."""
    pass

class TenantIsolationError(PersistenciaError):
    """Violación de aislamiento multi-tenancy entre organizaciones."""
    pass
