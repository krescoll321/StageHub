import os
import smtplib
from email.message import EmailMessage

from dotenv import load_dotenv

load_dotenv()  # backend/.env

def send_email_notification(target_email, message_text):
    """Sends an automated email notification using Gmail's SMTP server."""

    # 1. Credentials come from backend/.env
    sender_email = os.environ["GMAIL_SENDER"] # The account you made the App Password with
    app_password = os.environ["GMAIL_APP_PASSWORD"] # The 16-letter App Password
    
    # 2. Build the email
    msg = EmailMessage()
    msg.set_content(message_text)
    msg['Subject'] = "Rehearsal Reminder"
    msg['From'] = sender_email
    msg['To'] = target_email
    
    # 3. Connect to Google's server and send
    try:
        # Port 465 is the standard secure port for Gmail SMTP
        server = smtplib.SMTP_SSL('smtp.gmail.com', 465)
        server.login(sender_email, app_password)
        server.send_message(msg)
        server.quit()
        
        print(f"  -> Email sent successfully to {target_email}!")
        
    except Exception as e:
        print(f"  -> Failed to send email to {target_email}: {e}")

target_user = "krescoll@isu.edu"
send_email_notification(target_user, "You are late for rehearsal! Please inform the director immediately.")