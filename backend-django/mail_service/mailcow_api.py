import requests
from django.conf import settings

class MailcowAdminAPI:
    def __init__(self):
        self.host = settings.MAILCOW_IMAP_HOST  # Usually same host for admin API
        self.api_key = settings.MAILCOW_API_KEY
        self.base_url = f"https://{self.host}/api/v1"
        self.headers = {"X-API-Key": self.api_key}

    def create_mailbox(self, domain, local_part, password, name=""):
        endpoint = f"{self.base_url}/add/mailbox"
        data = {
            "local_part": local_part,
            "domain": domain,
            "password": password,
            "active": 1,
            "name": name,
            "quota": 3072, # 3GB
        }
        res = requests.post(endpoint, json=data, headers=self.headers, timeout=10)
        return res.json()
