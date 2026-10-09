import smtplib
from email.message import EmailMessage

def send_email_notification(target_email, message_text):
    """Sends an automated email notification using Gmail's SMTP server."""
    
    # 1. Enter your credentials here
    sender_email = "krescoll@isu.edu" # The account you used to make the App Password
    app_password = "uzsm npaz xnem iqjx" # Paste the 16-letter password here
    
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

# Example usage in your main loop:
target_user = "collin.m.kress@gmail.com" #row_data[email_column_index] 
send_email_notification(target_user, "You are late for rehearsal! Please inform the director immediately.")