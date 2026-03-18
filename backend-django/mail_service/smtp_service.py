import smtplib
from email.message import EmailMessage
from django.conf import settings
import ssl

ssl_context = ssl.create_default_context()
ssl_context.check_hostname = False
ssl_context.verify_mode = ssl.CERT_NONE

class SMTPService:
    def __init__(self, email_address: str, password: str):
        self.host = settings.MAILCOW_SMTP_HOST
        self.port = settings.MAILCOW_SMTP_PORT # typically 587
        self.email = email_address
        self.password = password

    def send_email(self, to_addresses: list, subject: str, html_content: str, cc: list = None, bcc: list = None):
        msg = EmailMessage()
        msg['Subject'] = subject
        msg['From'] = self.email
        msg['To'] = ", ".join(to_addresses)
        if cc:
            msg['Cc'] = ", ".join(cc)
            
        msg.set_content("Your email client does not support HTML emails.") # Fallback Content
        msg.add_alternative(html_content, subtype='html')

        # Combine all recipients for the SMTP envelope
        all_recipients = to_addresses + (cc or []) + (bcc or [])

        try:
            with smtplib.SMTP(self.host, self.port, timeout=10) as server:
                server.starttls(context=ssl_context)
                server.login(self.email, self.password)
                server.send_message(msg, from_addr=self.email, to_addrs=all_recipients)
        except smtplib.SMTPAuthenticationError:
            raise Exception("SMTP Authentication failed.")
        except Exception as e:
            raise Exception(f"Failed to send email: {str(e)}")
