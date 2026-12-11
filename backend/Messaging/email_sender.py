
import os
import ssl
import smtplib
from email.message import EmailMessage
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")  # backend/.env


def send_email(target_email: str, subject: str, message_text: str) -> None:
    sender_email = os.getenv("GMAIL_SENDER")
    app_password = os.getenv("GMAIL_APP_PASSWORD")

    if not sender_email or not app_password:
        raise RuntimeError("Email service is not configured.")

    msg = EmailMessage()
    msg.set_content(message_text)
    msg["Subject"] = subject
    msg["From"] = sender_email
    msg["To"] = target_email

    context = ssl.create_default_context()

    with smtplib.SMTP_SSL(
        "smtp.gmail.com",
        465,
        context=context,
        timeout=15,
    ) as server:
        server.login(sender_email, app_password)
        server.send_message(msg)


def send_email_notification(target_email, message_text, subject="Rehearsal Reminder"):
    try:
        send_email(target_email, subject, message_text)
        print(f"Email sent successfully to {target_email}!")
        return True
    except Exception as exc:
        print(f"Failed to send email to {target_email}: {exc}")
        return False
