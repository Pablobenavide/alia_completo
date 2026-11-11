"""Módulo de alertas y notificaciones del sistema ALIA."""
from app.modules.alerts.email_service import EmailNotificationService, handle_pqr_approved_email

__all__ = ["EmailNotificationService", "handle_pqr_approved_email"]
