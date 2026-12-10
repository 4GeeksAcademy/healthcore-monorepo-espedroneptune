"""Transactional email delivery for account recovery."""

import httpx
from html import escape

from ..config import get_settings


class EmailDeliveryError(RuntimeError):
    """Raised when a configured email provider rejects or cannot send a message."""


def send_password_reset_email(email: str, reset_url: str, expires_minutes: int) -> None:
    """Send a responsive, plain-HTML password reset email with Resend."""
    settings = get_settings()
    if not settings.resend_api_key or not settings.email_from:
        raise EmailDeliveryError("Email delivery is not configured")

    app_name = escape(settings.app_name)
    safe_reset_url = escape(reset_url, quote=True)
    html = f"""<!doctype html>
<html><body style="margin:0;background:#f4f6f3;font-family:Arial,sans-serif;color:#18332b">
  <main style="max-width:560px;margin:24px auto;padding:24px;background:#fff;border-radius:8px">
    <h1 style="font-size:22px">{app_name} password reset</h1>
    <p>We received a request to reset your password. Use the button below to choose a new password.</p>
    <p style="margin:28px 0"><a href="{safe_reset_url}" style="display:inline-block;padding:14px 22px;background:#174c3c;color:#fff;text-decoration:none;border-radius:5px">Reset Password</a></p>
    <p>This link expires in {expires_minutes} minutes. If the button does not work, copy this link into your browser:</p>
    <p style="word-break:break-all"><a href="{safe_reset_url}">{safe_reset_url}</a></p>
    <p>If you did not request a password reset, you can safely ignore this email.</p>
  </main>
</body></html>"""
    try:
        response = httpx.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {settings.resend_api_key}"},
            json={
                "from": settings.email_from,
                "to": [email],
                "subject": f"Reset your {app_name} password",
                "html": html,
            },
            timeout=10.0,
        )
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise EmailDeliveryError("Password reset email could not be sent") from exc