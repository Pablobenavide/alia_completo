import logging
import smtplib
from datetime import datetime, timezone
from email.header import Header
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Any

from app.core.config import settings

logger = logging.getLogger("email_service")


class EmailService:
    """Servicio de envío de correos electrónicos para el sistema Asistente PQR."""

    # Historial de correos en memoria para pruebas y depuración en modo desarrollo
    historial_correos: list[dict[str, Any]] = []

    @classmethod
    def limpiar_historial(cls) -> None:
        """Limpia el historial de correos enviados en memoria (útil en tests)."""
        cls.historial_correos.clear()

    @classmethod
    def obtener_ultimo_correo(cls) -> dict[str, Any] | None:
        """Retorna el último correo registrado en memoria."""
        return cls.historial_correos[-1] if cls.historial_correos else None

    @classmethod
    def _construir_plantilla_html(
        cls, nombre_usuario: str, token: str, minutos_validez: int
    ) -> str:
        """Genera el contenido HTML con estilo corporativo de ALIA / Asistente PQR."""
        return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Restablecimiento de Contraseña - Asistente PQR</title>
</head>
<body style="margin: 0; padding: 0; background-color: #0b1222; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; color: #f8fafc;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background-color: #0b1222; padding: 40px 20px;">
    <tr>
      <td align="center">
        <table role="presentation" width="100%" style="max-width: 560px; background-color: #111c35; border: 1px solid #1e293b; border-radius: 16px; overflow: hidden; box-shadow: 0 10px 30px rgba(0,0,0,0.5);">
          <!-- Header con Brand ALIA -->
          <tr>
            <td style="padding: 32px 36px; background: linear-gradient(135deg, #0d1b38 0%, #172554 100%); border-bottom: 1px solid #1e293b;">
              <table role="presentation" width="100%">
                <tr>
                  <td>
                    <span style="display: inline-block; font-size: 20px; font-weight: 800; color: #00c3ff; letter-spacing: 0.5px;">ALIA</span>
                    <span style="font-size: 14px; color: #94a3b8; margin-left: 8px;">| Asistente Inteligente PQR</span>
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          <!-- Contenido Principal -->
          <tr>
            <td style="padding: 36px 36px 28px 36px;">
              <h1 style="margin: 0 0 16px 0; font-size: 22px; font-weight: 700; color: #f8fafc; line-height: 1.3;">
                Restablecimiento de Contraseña
              </h1>
              <p style="margin: 0 0 20px 0; font-size: 14px; line-height: 1.6; color: #cbd5e1;">
                Estimado(a) <strong>{nombre_usuario}</strong>,
              </p>
              <p style="margin: 0 0 24px 0; font-size: 14px; line-height: 1.6; color: #cbd5e1;">
                Hemos recibido una solicitud para restablecer la contraseña de su cuenta de <strong>Usuario Maestro</strong>. Utilice el siguiente código de verificación de un solo uso para completar el procedimiento:
              </p>

              <!-- Tarjeta con Token -->
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin: 28px 0;">
                <tr>
                  <td align="center" style="background-color: #070d1e; border: 1px solid #00c3ff44; border-radius: 12px; padding: 24px;">
                    <div style="font-size: 11px; text-transform: uppercase; letter-spacing: 2px; color: #00c3ff; font-weight: 700; margin-bottom: 8px;">
                      Código de Verificación
                    </div>
                    <div style="font-size: 36px; font-weight: 800; letter-spacing: 10px; color: #38bdf8; font-family: monospace, Courier;">
                      {token}
                    </div>
                    <div style="font-size: 12px; color: #94a3b8; margin-top: 8px;">
                      Válido durante los próximos <strong>{minutos_validez} minutos</strong>
                    </div>
                  </td>
                </tr>
              </table>

              <p style="margin: 0 0 16px 0; font-size: 13px; line-height: 1.6; color: #94a3b8;">
                Ingrese este código en el formulario del sistema junto con su nueva contraseña.
              </p>

              <div style="background-color: #1e293b55; border-left: 3px solid #f59e0b; padding: 12px 16px; border-radius: 4px; margin-top: 24px;">
                <p style="margin: 0; font-size: 12px; line-height: 1.5; color: #e2e8f0;">
                  <strong>Importante:</strong> Si usted no solicitó este cambio de contraseña, ignore este mensaje. Su cuenta permanecerá segura y su contraseña actual no será modificada.
                </p>
              </div>
            </td>
          </tr>

          <!-- Footer -->
          <tr>
            <td style="padding: 24px 36px; background-color: #0a1122; border-top: 1px solid #1e293b; text-align: center;">
              <p style="margin: 0; font-size: 11px; color: #64748b; line-height: 1.5;">
                Este es un mensaje automático de seguridad generado por el Asistente PQR.<br>
                Por favor, no responda a este correo electrónico.
              </p>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""

    @classmethod
    def _construir_plantilla_texto(
        cls, nombre_usuario: str, token: str, minutos_validez: int
    ) -> str:
        """Genera el contenido en texto plano."""
        return (
            f"ALIA - Asistente Inteligente de Respuesta PQR\n"
            f"Restablecimiento de Contraseña - Usuario Maestro\n\n"
            f"Estimado(a) {nombre_usuario},\n\n"
            f"Hemos recibido una solicitud para restablecer la contraseña de su cuenta de Usuario Maestro.\n\n"
            f"Su código de verificación es: {token}\n\n"
            f"Este código es válido durante los próximos {minutos_validez} minutos.\n\n"
            f"Si no solicitó este cambio, por favor ignore este mensaje.\n\n"
            f"Equipo Asistente PQR - ALIA"
        )

    @classmethod
    def enviar_token_restablecimiento(
        cls,
        destinatario: str,
        nombre_usuario: str,
        token: str,
        minutos_validez: int | None = None,
    ) -> bool:
        """
        Envía el correo con el token de restablecimiento al usuario maestro.
        Si no hay servidor SMTP configurado (entorno de pruebas o desarrollo local),
        registra el envío en memoria y en los logs del sistema sin fallar.
        """
        validez = minutos_validez or settings.password_reset_token_expiration_minutes
        asunto = "Código para restablecer su contraseña - Asistente PQR"
        destinatario_limpio = destinatario.strip().lower()

        cuerpo_html = cls._construir_plantilla_html(nombre_usuario, token, validez)
        cuerpo_texto = cls._construir_plantilla_texto(nombre_usuario, token, validez)

        # Registrar en historial en memoria (para auditoría, dev y tests)
        registro = {
            "destinatario": destinatario_limpio,
            "nombre_usuario": nombre_usuario,
            "token": token,
            "asunto": asunto,
            "html": cuerpo_html,
            "texto": cuerpo_texto,
            "fecha": datetime.now(timezone.utc),
        }
        cls.historial_correos.append(registro)

        # Si no hay host SMTP configurado, estamos en modo simulación / desarrollo local
        if not settings.smtp_host or not settings.smtp_host.strip():
            logger.info(
                f"[EmailService - MODO SIMULACIÓN] Código '{token}' para {destinatario_limpio} "
                f"({nombre_usuario}) registrado exitosamente. (Validez: {validez}m)"
            )
            return True

        # Envío real vía SMTP
        remitente_formateado = (
            f'"{settings.smtp_from_name}" <{settings.smtp_from_email}>'
        )

        mensaje = MIMEMultipart("alternative")
        mensaje["Subject"] = Header(asunto, "utf-8").encode()
        mensaje["From"] = remitente_formateado
        mensaje["To"] = destinatario_limpio

        parte_texto = MIMEText(cuerpo_texto, "plain", "utf-8")
        parte_html = MIMEText(cuerpo_html, "html", "utf-8")
        mensaje.attach(parte_texto)
        mensaje.attach(parte_html)

        try:
            if settings.smtp_use_ssl:
                server = smtplib.SMTP_SSL(
                    settings.smtp_host,
                    settings.smtp_port,
                    timeout=settings.smtp_timeout_seconds,
                )
            else:
                server = smtplib.SMTP(
                    settings.smtp_host,
                    settings.smtp_port,
                    timeout=settings.smtp_timeout_seconds,
                )
                if settings.smtp_use_tls:
                    server.starttls()

            if settings.smtp_user and settings.smtp_password:
                server.login(settings.smtp_user, settings.smtp_password)

            server.sendmail(
                settings.smtp_from_email,
                [destinatario_limpio],
                mensaje.as_string(),
            )
            server.quit()
            logger.info(
                f"[EmailService] Correo con token de restablecimiento enviado exitosamente a {destinatario_limpio}."
            )
            return True
        except Exception as exc:
            logger.error(
                f"[EmailService] Error al enviar correo SMTP a {destinatario_limpio}: {exc}",
                exc_info=True,
            )
            # En caso de falla del servidor SMTP externo, no interrumpir fatalmente el flujo de desarrollo
            return False
