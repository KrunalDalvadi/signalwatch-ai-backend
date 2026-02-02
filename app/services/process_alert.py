import os
import smtplib
from email.message import EmailMessage


ALERT_THRESHOLD = 4


def send_email_alert(insight: dict):
    print("🚨 ALERT FUNCTION CALLED")
    print("Urgency score:", insight["urgency_score"])
    if insight["urgency_score"] < ALERT_THRESHOLD:
        return
    # print("🚨 FORCING EMAIL SEND FOR TEST")
    msg = EmailMessage()
    msg["Subject"] = f"[SignalWatch AI] High Urgency Alert ({insight['category']})"
    msg["From"] = os.getenv("SMTP_USER")
    msg["To"] = os.getenv("ALERT_EMAIL_TO")

    msg.set_content(
        f"""
High urgency competitor change detected.

Summary:
{insight['summary']}

Category: {insight['category']}
Impact: {insight['impact_level']}
Urgency Score: {insight['urgency_score']}

Strategic Implication:
{insight['strategic_implication']}
"""
    )

    with smtplib.SMTP(os.getenv("SMTP_HOST"), int(os.getenv("SMTP_PORT"))) as server:
        server.starttls()
        server.login(
            os.getenv("SMTP_USER"),
            os.getenv("SMTP_PASSWORD"),
        )
        server.send_message(msg)
