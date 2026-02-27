import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from app.core.config import settings
from fastapi_mail import FastMail, MessageSchema, ConnectionConfig
from pydantic import EmailStr


def send_email(
    to_email: str,
    subject: str,
    body: str,
    attachment_path: str | None = None,
):

    print(f"Preparing email to {to_email}")

    msg = MIMEMultipart()
    msg["From"] = settings.EMAIL_FROM
    msg["To"] = to_email
    msg["Subject"] = subject

    msg.attach(MIMEText(body, "html"))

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
        print("⚠ No attachment found or path invalid")

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)

        print("Email successfully sent")

    except Exception as e:
        print("SMTP ERROR:", str(e))
        raise
