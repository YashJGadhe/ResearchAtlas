"""
Email templates — inline HTML + plain-text fallbacks.
Simple `str.format` interpolation (no Jinja needed for Phase 1).
"""

BASE_HTML = """\
<!doctype html>
<html>
<body style="margin:0;padding:0;background:#F9FAFB;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Arial,sans-serif;color:#111827;">
  <div style="max-width:560px;margin:32px auto;background:#FFFFFF;border:1px solid #E5E7EB;border-radius:12px;overflow:hidden;">

    <div style="background:#2563EB;color:#FFFFFF;padding:20px 28px;">
      <div style="font-size:18px;font-weight:700;">Research Atlas</div>
      <div style="font-size:12px;opacity:0.85;">Research &amp; Development Tracking</div>
    </div>

    <div style="padding:28px;">
      {body}
    </div>

    <div style="background:#F9FAFB;border-top:1px solid #E5E7EB;padding:16px 28px;font-size:11px;color:#6B7280;">
      © 2026 G H Raisoni College of Engineering<br />
      You're receiving this because you're registered on Research Atlas.
    </div>

  </div>
</body>
</html>
"""


PUBLICATION_NEW_HTML = BASE_HTML.format(body="""\
  <p style="margin:0 0 16px 0;font-size:15px;">Hi {recipient_name},</p>

  <p style="margin:0 0 20px 0;font-size:14px;line-height:1.6;">
    A new publication has been detected on your Research Atlas profile.
  </p>

  <div style="background:#EFF6FF;border-left:4px solid #2563EB;padding:14px 18px;border-radius:6px;margin-bottom:20px;">
    <div style="font-size:15px;font-weight:600;line-height:1.4;margin-bottom:6px;">{paper_title}</div>
    <div style="font-size:12px;color:#6B7280;line-height:1.5;">
      {paper_meta}
    </div>
  </div>

  <p style="margin:0 0 20px 0;font-size:13px;color:#6B7280;">
    Source: <strong>{source_label}</strong>
  </p>

  <a href="{paper_url}" style="display:inline-block;background:#2563EB;color:#FFFFFF;text-decoration:none;padding:10px 20px;border-radius:8px;font-size:13px;font-weight:600;">
    View on Research Atlas →
  </a>
""")


PUBLICATION_NEW_TEXT = """\
Hi {recipient_name},

A new publication has been detected on your Research Atlas profile.

{paper_title}
{paper_meta}
Source: {source_label}

View on Research Atlas: {paper_url}

—
Research Atlas
© 2026 G H Raisoni College of Engineering
"""


REGISTRATION_APPROVED_HTML = BASE_HTML.format(body="""\
  <p style="margin:0 0 16px 0;font-size:15px;">Hi {recipient_name},</p>

  <p style="margin:0 0 20px 0;font-size:14px;line-height:1.6;">
    Welcome to Research Atlas! Your registration has been approved.
  </p>

  <div style="background:#ECFDF5;border-left:4px solid #10B981;padding:14px 18px;border-radius:6px;margin-bottom:20px;">
    <div style="font-size:11px;font-weight:600;color:#047857;letter-spacing:0.04em;text-transform:uppercase;margin-bottom:4px;">Your Atlas ID</div>
    <div style="font-size:18px;font-weight:700;font-family:ui-monospace,monospace;color:#065F46;">{atlas_id}</div>
  </div>

  <p style="margin:0 0 20px 0;font-size:13px;color:#6B7280;line-height:1.6;">
    You can now log in and complete your profile by adding your academic IDs (ORCID, Scopus, GS, WoS).
  </p>

  <a href="{login_url}" style="display:inline-block;background:#2563EB;color:#FFFFFF;text-decoration:none;padding:10px 20px;border-radius:8px;font-size:13px;font-weight:600;">
    Log in →
  </a>
""")


REGISTRATION_REJECTED_HTML = BASE_HTML.format(body="""\
  <p style="margin:0 0 16px 0;font-size:15px;">Hi {recipient_name},</p>

  <p style="margin:0 0 20px 0;font-size:14px;line-height:1.6;">
    Your registration for Research Atlas was not approved at this time.
  </p>

  {reason_block}

  <p style="margin:0;font-size:13px;color:#6B7280;line-height:1.6;">
    If you believe this is a mistake, please contact your department admin.
  </p>
""")


PASSWORD_RESET_HTML = BASE_HTML.format(body="""\
  <p style="margin:0 0 16px 0;font-size:15px;">Hi {recipient_name},</p>

  <p style="margin:0 0 20px 0;font-size:14px;line-height:1.6;">
    Your Research Atlas password has been reset by an administrator.
  </p>

  <div style="background:#FFFBEB;border:1px solid #FDE68A;padding:14px 18px;border-radius:6px;margin-bottom:20px;">
    <div style="font-size:11px;font-weight:600;color:#B45309;text-transform:uppercase;letter-spacing:0.04em;margin-bottom:4px;">Temporary password</div>
    <div style="font-size:18px;font-weight:700;font-family:ui-monospace,monospace;color:#92400E;letter-spacing:0.05em;">{temp_password}</div>
  </div>

  <p style="margin:0 0 20px 0;font-size:13px;color:#6B7280;line-height:1.6;">
    You'll be asked to change this password on your next login.
  </p>

  <a href="{login_url}" style="display:inline-block;background:#2563EB;color:#FFFFFF;text-decoration:none;padding:10px 20px;border-radius:8px;font-size:13px;font-weight:600;">
    Log in →
  </a>
""")


# Registry — maps a template key to (subject, html, text)
TEMPLATES: dict[str, dict] = {
    "publication_new": {
        "subject": "📚 New publication on your Research Atlas profile",
        "html": PUBLICATION_NEW_HTML,
        "text": PUBLICATION_NEW_TEXT,
    },
    "registration_approved": {
        "subject": "🎉 Your Research Atlas account is approved",
        "html": REGISTRATION_APPROVED_HTML,
        "text": None,
    },
    "registration_rejected": {
        "subject": "Research Atlas — Registration update",
        "html": REGISTRATION_REJECTED_HTML,
        "text": None,
    },
    "password_reset": {
        "subject": "🔒 Your Research Atlas password was reset",
        "html": PASSWORD_RESET_HTML,
        "text": None,
    },
}


def render(template_key: str, context: dict) -> tuple[str, str, str | None]:
    """
    Return (subject, html, text) for the given template.
    Text is optional (None if not provided).
    """
    tpl = TEMPLATES.get(template_key)
    if not tpl:
        raise ValueError(f"Unknown email template: {template_key}")

    subject = tpl["subject"]
    html = tpl["html"]
    text = tpl["text"]

    # Safe interpolation — missing keys stay as empty strings
    class SafeDict(dict):
        def __missing__(self, key):
            return ""

    ctx = SafeDict(context or {})
    html_rendered = html.format_map(ctx)
    text_rendered = text.format_map(ctx) if text else None

    return subject, html_rendered, text_rendered