from imapclient import IMAPClient
import mailparser
import bleach
from django.conf import settings
import ssl
from email.header import decode_header

ssl_context = ssl.create_default_context()
ssl_context.check_hostname = False
ssl_context.verify_mode = ssl.CERT_NONE

def decode_mime_words(s):
    if not s: return ""
    if isinstance(s, bytes):
        try: s_str = s.decode('ascii')
        except UnicodeDecodeError:
            if b'=?' not in s: return s.decode('utf-8', 'ignore')
            s_str = s.decode('utf-8', 'ignore')
    else: s_str = str(s)
    
    try:
        decoded_fragments = decode_header(s_str)
        result = []
        for frag, encoding in decoded_fragments:
            if isinstance(frag, bytes):
                result.append(frag.decode(encoding or 'utf-8', 'ignore'))
            else:
                result.append(str(frag))
        return "".join(result)
    except Exception:
        return s_str

class IMAPService:
    def __init__(self, email_address: str, password: str):
        self.host = settings.MAILCOW_IMAP_HOST
        self.email = email_address
        self.password = password

    def connect(self) -> IMAPClient:
        client = IMAPClient(self.host, ssl=True, port=settings.MAILCOW_IMAP_PORT, ssl_context=ssl_context)
        client.login(self.email, self.password)
        return client

    def fetch_folders(self):
        with self.connect() as client:
            folders = client.list_folders()
            # Basic MVP mappings
            folder_names = [f[2] for f in folders]
            return {"folders": folder_names}

    def fetch_inbox(self, folder='INBOX', page=1, limit=50):
        # Enforce server-side guard
        if limit > 100:
            limit = 100

        with self.connect() as client:
            client.select_folder(folder, readonly=True)
            messages = client.search('ALL')
            
            # Pagination logic (latest first)
            messages.reverse()
            start = (page - 1) * limit
            end = start + limit
            paged_ids = messages[start:end]

            if not paged_ids:
                return []

            # Fetch envelope/flags efficiently (Does NOT fetch entire heavy bodies)
            response = client.fetch(paged_ids, ['ENVELOPE', 'FLAGS', 'INTERNALDATE'])
            
            parsed_msgs = []
            for msg_id, data in response.items():
                envelope = data[b'ENVELOPE']
                
                # Robustly decode sender
                if envelope.from_ and envelope.from_[0].mailbox and envelope.from_[0].host:
                     sender_email = f"{envelope.from_[0].mailbox.decode('utf-8', 'ignore')}@{envelope.from_[0].host.decode('utf-8', 'ignore')}"
                     sender_name = decode_mime_words(envelope.from_[0].name) if envelope.from_[0].name else sender_email
                     sender = sender_name
                else:
                     sender = "Unknown Sender"
                
                # Robustly decode subject
                subject = decode_mime_words(envelope.subject) if envelope.subject else "(No Subject)"
                
                # Use Envelope date, fallback to INTERNALDATE if header was malformed
                msg_date = envelope.date
                if not msg_date:
                    msg_date = data.get(b'INTERNALDATE')
                    
                parsed_msgs.append({
                    "id": msg_id,
                    "subject": subject,
                    "sender": sender,
                    "date": msg_date.isoformat() if msg_date else None,
                    "flags": [f.decode('utf-8', 'ignore') for f in data.get(b'FLAGS', [])]
                })
            return parsed_msgs

    def fetch_message_detail(self, folder: str, msg_id: int):
        with self.connect() as client:
            client.select_folder(folder, readonly=True)
            raw_message = client.fetch([msg_id], ['RFC822'])[msg_id][b'RFC822']
            
            mail = mailparser.parse_from_bytes(raw_message)
            
            # HTML Sanitization for MVP using Bleach
            raw_html = mail.text_html[0] if mail.text_html else None
            safe_html = None
            if raw_html:
                allowed_tags = list(bleach.sanitizer.ALLOWED_TAGS) + [
                    'p', 'div', 'br', 'hr', 'span', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
                    'img', 'table', 'thead', 'tbody', 'tr', 'th', 'td', 'b', 'i', 'strong', 'em',
                    'html', 'body', 'head', 'meta', 'style', 'center', 'font'
                ]
                allowed_attrs = {
                    '*': ['class', 'style', 'id', 'width', 'height', 'bgcolor', 'border', 'cellpadding', 'cellspacing', 'align', 'valign', 'dir'],
                    'a': ['href', 'target', 'title', 'rel'],
                    'img': ['src', 'alt', 'title', 'width', 'height'],
                    'meta': ['content', 'name', 'http-equiv', 'charset']
                }
                from bleach.css_sanitizer import CSSSanitizer
                css_sanitizer = CSSSanitizer()
                
                try:
                    safe_html = bleach.clean(raw_html, tags=allowed_tags, attributes=allowed_attrs, css_sanitizer=css_sanitizer)
                except Exception:
                    # Fallback to loose clean
                    safe_html = bleach.clean(raw_html, tags=allowed_tags, attributes=allowed_attrs)

            # Enumerate attachments to assign them IDs (for the download endpoint)
            attachments = []
            for idx, att in enumerate(mail.attachments):
                attachments.append({
                    "id": idx,
                    "filename": att['filename'],
                    "content_type": att['mail_content_type']
                })

            sender_name = decode_mime_words(mail.from_[0][0]) if mail.from_ and mail.from_[0][0] else ""
            sender_email = mail.from_[0][1] if mail.from_ else ""

            return {
                "id": msg_id,
                "folder": folder,
                "subject": decode_mime_words(mail.subject),
                "sender": {"email": sender_email, "name": sender_name},
                "recipients": [{"email": r[1], "name": decode_mime_words(r[0]) if r[0] else ""} for r in mail.to],
                "date": mail.date.isoformat() if mail.date else None,
                "body_html": safe_html,
                "body_text": mail.text_plain[0] if mail.text_plain else None,
                "attachments": attachments
            }
            
    def fetch_attachment(self, folder: str, msg_id: int, attachment_id: int):
        """MVP Simple Approach: Download the whole message and extract the target attachment."""
        with self.connect() as client:
            client.select_folder(folder, readonly=True)
            raw_message = client.fetch([msg_id], ['RFC822'])[msg_id][b'RFC822']
            mail = mailparser.parse_from_bytes(raw_message)
            
            if attachment_id < 0 or attachment_id >= len(mail.attachments):
                return None
                
            att = mail.attachments[attachment_id]
            return {
                "filename": att['filename'],
                "content_type": att['mail_content_type'],
                "payload": att['payload'] # Base64 encoded payload mapped by mailparser
            }
            
    def delete_message(self, folder: str, msg_id: int):
        with self.connect() as client:
            client.select_folder(folder)
            if folder != 'Trash':
                client.copy([msg_id], 'Trash')
            client.delete_messages([msg_id])
            client.expunge()
