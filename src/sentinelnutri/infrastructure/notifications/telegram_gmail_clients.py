"""
Clientes de Notificación para los Canales Cibernéticos del MSV:
- Telegram Bot API: Señales algedónicas directas al S5 (Consejo Regional), solicitudes de aprobación
  humana para el S3 (GRDS) y alertas de fallas de extracción si un portal público cambia su diseño.
- Gmail SMTP: Envío de boletines ejecutivos y señales algedónicas por correo electrónico.
"""

from email.message import EmailMessage
import json
import logging
import os
import smtplib
import ssl
from typing import Dict, List, Optional
import urllib.parse
import urllib.request

logger = logging.getLogger("sentinelnutri.notifications")


def _describe_error(exc: Exception) -> str:
    """Describe un error de red sin exponer la URL (que contiene el token del bot)."""
    code = getattr(exc, "code", None)
    return f"{type(exc).__name__}" + (f" HTTP {code}" if code else "")


def _md(value: object) -> str:
    """
    Escapa un valor dinámico para el Markdown clásico de Telegram (`_`, `*`, `` ` ``, `[`).
    Sin esto, un texto como «S5_ALGEDONICO» deja una entidad sin cerrar: Telegram rechaza el
    mensaje y el reintento en texto plano muestra los asteriscos y acentos graves literales.
    """
    text = str(value)
    for ch in ("\\", "_", "*", "`", "["):
        text = text.replace(ch, "\\" + ch)
    return text


class TelegramNotificationAdapter:
    """Adaptador de Telegram Bot API con envío HTTP real y fallback de trazabilidad."""

    def __init__(self, bot_token: Optional[str] = None, default_chat_id: Optional[str] = None) -> None:
        self.bot_token = (bot_token or os.getenv("TELEGRAM_BOT_TOKEN", "")).strip().strip('"')
        self.default_chat_id = (
            default_chat_id
            or os.getenv("TELEGRAM_CHAT_ID_S5_CONSEJO")
            or os.getenv("TELEGRAM_CHAT_ID_S3_APROBACION")
            or os.getenv("TELEGRAM_CHAT_ID_ADMIN_TECH")
            or ""
        ).strip().strip('"')
        self.sent_messages: List[Dict[str, object]] = []

    @property
    def is_configured(self) -> bool:
        """True si hay token de bot y chat de destino para enviar mensajes reales."""
        return bool(self.bot_token) and bool(self.default_chat_id) and "tu_token" not in self.bot_token

    def _post_message_to_telegram(self, text: str, chat_id: Optional[str] = None) -> bool:
        target_chat_id = (chat_id or self.default_chat_id).strip()
        if not self.bot_token or not target_chat_id or "tu_token" in self.bot_token:
            logger.warning("Telegram no configurado (falta TELEGRAM_BOT_TOKEN o chat_id): mensaje no enviado.")
            return False
        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        payload = json.dumps({"chat_id": target_chat_id, "text": text, "parse_mode": "Markdown"}).encode("utf-8")
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=8) as response:
                return response.status == 200
        except Exception as first_exc:
            # Reintento sin markdown por si algún caracter especial rompe el formato
            try:
                payload_plain = json.dumps({"chat_id": target_chat_id, "text": text}).encode("utf-8")
                req_plain = urllib.request.Request(url, data=payload_plain, headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req_plain, timeout=8) as response:
                    return response.status == 200
            except Exception as retry_exc:
                logger.warning(
                    "Telegram rechazó o no recibió el mensaje (intento: %s; reintento sin Markdown: %s).",
                    _describe_error(first_exc),
                    _describe_error(retry_exc),
                )
                return False

    def send_algedonic_alert_s5(
        self,
        ubigeo: str,
        provincia: str,
        distrito: str,
        dci_proyectada_pct: float,
        sintesis: str,
        chat_id: Optional[str] = None,
    ) -> Dict[str, object]:
        message = (
            f"🚨 *[SEÑAL ALGEDÓNICA S1/S4 -> S5 CONSEJO REGIONAL HVC]*\n\n"
            f"📍 *Distrito:* {_md(distrito)} ({_md(provincia)} - Ubigeo `{ubigeo}`)\n"
            f"📈 *DCI Proyectada:* `{dci_proyectada_pct:.2f}%` (Supera umbral crítico de 25.0%)\n"
            f"📋 *Diagnóstico S4:* {_md(sintesis)}\n\n"
            f"_Canal Algedónico Directo (Beer, 1979) · Sin intermediación humana_"
        )
        delivered = self._post_message_to_telegram(message, chat_id=chat_id or os.getenv("TELEGRAM_CHAT_ID_S5_CONSEJO"))
        entry = {
            "channel": "TELEGRAM_S5_ALGEDONICO",
            "ubigeo": ubigeo,
            "distrito": distrito,
            "dci_proyectada_pct": dci_proyectada_pct,
            "message": message,
            "delivered_http": delivered,
        }
        self.sent_messages.append(entry)
        return entry

    def send_scraper_error_alert(
        self, fuente: str, url: str, detalle_error: str, chat_id: Optional[str] = None
    ) -> Dict[str, object]:
        message = (
            f"⚠️ *[AUTODIAGNÓSTICO S4 · FALLO DE EXTRACCIÓN]*\n\n"
            f"🌐 *Fuente:* {_md(fuente)}\n"
            f"🔗 *URL:* {_md(url)}\n"
            f"🛠 *Detalle:* `{str(detalle_error).replace('`', chr(39))}`"
        )
        delivered = self._post_message_to_telegram(message, chat_id=chat_id or os.getenv("TELEGRAM_CHAT_ID_ADMIN_TECH"))
        entry = {
            "channel": "TELEGRAM_ADMIN_SCRAPER_ERROR",
            "fuente": fuente,
            "message": message,
            "delivered_http": delivered,
        }
        self.sent_messages.append(entry)
        return entry


class GmailNotificationAdapter:
    """Adaptador de correo electrónico SMTP SSL real (smtp.gmail.com:465) con fallback de trazabilidad."""

    def __init__(self, username: str | None = None, password: str | None = None) -> None:
        self.username = (username or os.getenv("GMAIL_USER", "")).strip().strip('"')
        self.password = (password or os.getenv("GMAIL_APP_PASSWORD", "")).strip().strip('"')
        self.smtp_host = os.getenv("GMAIL_SMTP_HOST", "smtp.gmail.com").strip()
        self.smtp_port = int(os.getenv("GMAIL_SMTP_PORT", "465"))
        self.sent_emails: List[Dict[str, object]] = []

    @property
    def is_configured(self) -> bool:
        """True si hay credenciales SMTP reales (usuario y contraseña de aplicación)."""
        return (
            bool(self.username)
            and bool(self.password)
            and "tu_" not in self.password.lower()
            and "placeholder" not in self.password.lower()
        )

    def _send_via_smtp_ssl(self, recipient: str, subject: str, body: str) -> bool:
        if not self.is_configured or not recipient:
            return False
        msg = EmailMessage()
        msg["From"] = self.username
        msg["To"] = recipient
        msg["Subject"] = subject
        msg.set_content(body)
        try:
            context = ssl.create_default_context()
            with smtplib.SMTP_SSL(self.smtp_host, self.smtp_port, timeout=8, context=context) as server:
                server.login(self.username, self.password)
                server.send_message(msg)
            return True
        except Exception as exc:
            logger.warning("Gmail SMTP no entregó el correo: %s.", _describe_error(exc))
            return False

    def send_algedonic_email_s5(
        self,
        ubigeo: str,
        provincia: str,
        distrito: str,
        dci_proyectada_pct: float,
        sintesis: str,
    ) -> Dict[str, object]:
        to_addr = os.getenv("GMAIL_RECIPIENT_S5", "consejo.regional@regionhuancavelica.gob.pe")
        subject = f"[ALERTA S5] DCI Proyectada Crítica en {distrito}: {dci_proyectada_pct:.2f}%"
        body = (
            f"SEÑAL ALGEDÓNICA S1/S4 -> S5 (CONSEJO REGIONAL DE HUANCAVELICA)\n"
            f"Distrito: {distrito} ({provincia} - Ubigeo {ubigeo})\n"
            f"Proyección DCI: {dci_proyectada_pct:.2f}% (> 25.0% Umbral Crítico)\n\n"
            f"Diagnóstico S4:\n{sintesis}\n"
        )
        delivered = self._send_via_smtp_ssl(to_addr, subject, body)
        entry = {
            "channel": "GMAIL_S5_ALGEDONICO",
            "to": to_addr,
            "subject": subject,
            "body": body,
            "delivered_smtp": delivered,
            "status": "DELIVERED_SMTP" if delivered else "SIMULATED_FALLBACK",
        }
        self.sent_emails.append(entry)
        return entry

    def send_email_alert(self, recipient: str, subject: str, body: str) -> Dict[str, object]:
        delivered = self._send_via_smtp_ssl(recipient, subject, body)
        entry = {
            "channel": "GMAIL_SMTP",
            "recipient": recipient,
            "subject": subject,
            "body": body,
            "delivered_smtp": delivered,
            "status": "DELIVERED_SMTP" if delivered else "SENT_OR_SIMULATED",
        }
        self.sent_emails.append(entry)
        return entry
