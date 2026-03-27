import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders

from sqlalchemy.orm import Session
from app.core.config import settings
from fastapi_mail import FastMail, MessageSchema, ConnectionConfig
from pydantic import EmailStr

from app.database.models.alert import Alert


def send_email(
    to_email: str,
    subject: str,
    body: str,
    attachment_path: str | None = None,
    is_html: bool = False,
):
    print(f"Preparing email to {to_email}")

    msg = MIMEMultipart()
    msg["From"] = settings.EMAIL_FROM
    msg["To"] = to_email
    msg["Subject"] = subject

    content_type = "html" if is_html else "plain"
    msg.attach(MIMEText(body, content_type))

    if attachment_path and os.path.exists(attachment_path):
        print(f"📎 Attaching file {attachment_path}")
        with open(attachment_path, "rb") as attachment:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(attachment.read())

        encoders.encode_base64(part)
        part.add_header(
            "Content-Disposition",
            f'attachment; filename="{os.path.basename(attachment_path)}"',
        )
        msg.attach(part)
    else:
        if attachment_path:
            print(f"⚠ Attachment path not found: {attachment_path}")

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)

        print("✅ Email successfully sent")

    except Exception as e:
        print("❌ SMTP ERROR:", str(e))
        raise


def ensure_default_alert(db: Session, org_id: int, email: str):
    existing = db.query(Alert).filter(Alert.org_id == org_id).first()

    if existing:
        return

    alert = Alert(
        org_id=org_id,
        alert_type="page",
        min_severity="medium",
        recipient_email=email,
        is_active=True,
    )

    db.add(alert)
    db.commit()
