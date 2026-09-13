"""Transactional email for OmniSearchIQ (password reset).

Provider details are kept internal — never surfaced to customers. If no email
provider is configured, delivery is skipped honestly (no fake success, and the
reset token/link is NEVER logged).
"""
import asyncio
import logging

import resend

from .config import RESEND_API_KEY, RESEND_FROM

logger = logging.getLogger("osq.email")


def _reset_html(reset_url: str, expire_minutes: int) -> str:
    return f"""\
<!doctype html>
<html>
  <body style="margin:0;padding:0;background:#060A16;font-family:Arial,Helvetica,sans-serif;">
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#060A16;padding:32px 0;">
      <tr><td align="center">
        <table role="presentation" width="480" cellpadding="0" cellspacing="0" style="background:#0B1220;border:1px solid #1e2a44;border-radius:16px;overflow:hidden;">
          <tr><td style="padding:28px 32px 8px 32px;">
            <span style="font-size:20px;font-weight:700;color:#ffffff;">OmniSearch<span style="color:#34E3A6;">IQ</span></span>
          </td></tr>
          <tr><td style="padding:8px 32px 4px 32px;">
            <h1 style="color:#ffffff;font-size:20px;margin:12px 0;">Reset your password</h1>
            <p style="color:#94a3b8;font-size:14px;line-height:1.6;margin:0 0 20px 0;">
              We received a request to reset the password for your OmniSearchIQ account.
              Reset your password using the secure link below.
            </p>
          </td></tr>
          <tr><td align="center" style="padding:8px 32px 20px 32px;">
            <a href="{reset_url}" style="display:inline-block;background:#34E3A6;color:#04120C;text-decoration:none;font-weight:700;font-size:15px;padding:13px 28px;border-radius:999px;">Reset Password</a>
          </td></tr>
          <tr><td style="padding:0 32px 24px 32px;">
            <p style="color:#64748b;font-size:12px;line-height:1.6;margin:0;">
              This link expires in {expire_minutes} minutes.<br/>
              If you didn't request a password reset, you can safely ignore this email.
            </p>
          </td></tr>
        </table>
      </td></tr>
    </table>
  </body>
</html>"""


async def send_password_reset_email(to_email: str, reset_url: str, expire_minutes: int) -> dict:
    """Send the branded reset email and return the ACTUAL provider result.

    Never logs the reset URL/token. Returns a dict:
      {status: 'sent'|'failed'|'skipped', message_id: str|None, error: str|None}
    Delivery is never faked — if the provider rejects it (e.g. Resend test mode),
    status is 'failed' with the real error recorded for admin/debug.
    """
    if not RESEND_API_KEY:
        logger.warning("Password reset email delivery skipped: email provider not configured.")
        return {"status": "skipped", "message_id": None, "error": "email_provider_not_configured"}
    resend.api_key = RESEND_API_KEY
    params = {
        "from": RESEND_FROM,
        "to": [to_email],
        "subject": "Reset your OmniSearchIQ password",
        "html": _reset_html(reset_url, expire_minutes),
    }
    try:
        result = await asyncio.to_thread(resend.Emails.send, params)
        message_id = result.get("id") if isinstance(result, dict) else None
        logger.info("Password reset email dispatched (message_id=%s).", message_id)
        return {"status": "sent", "message_id": message_id, "error": None}
    except Exception as e:  # noqa: BLE001 — never surface provider internals to customers
        err = str(e)
        logger.error("Password reset email failed to send: %s", err[:300])
        return {"status": "failed", "message_id": None, "error": err[:500]}
