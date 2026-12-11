import os
import smtplib
from email.message import EmailMessage
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")  # backend/.env


def send_email_notification(target_email, message_text, subject="Rehearsal Reminder"):
    """Sends an automated email notification using Gmail's SMTP server."""
    sender_email = os.environ["GMAIL_SENDER"]
    app_password = os.environ["GMAIL_APP_PASSWORD"]

    msg = EmailMessage()
    msg.set_content(message_text)
    msg["Subject"] = subject
    msg["From"] = sender_email
    msg["To"] = target_email

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender_email, app_password)
            server.send_message(msg)
        print(f"  -> Email sent successfully to {target_email}!")
        return True
    except Exception as e:
        print(f"  -> Failed to send email to {target_email}: {e}")
        return False


if __name__ == "__main__":
    target_user = "krescoll@isu.edu"
    send_email_notification(
        target_user,
        "You are late for rehearsal! Please inform the director immediately.",
    )