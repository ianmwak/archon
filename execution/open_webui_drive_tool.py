
import os
import json
import logging
from typing import Dict, Any, List

# --- Embedded Dependencies ---
try:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
except ImportError:
    pass

# --- Configuration Constants ---
PROJECT_ROOT = r"c:\Users\themo\OneDrive\Documents\anti_projects"
CONFIG_FILE = os.path.join(PROJECT_ROOT, "config", "config.json")
CREDENTIALS_FILE = os.path.join(PROJECT_ROOT, ".secrets", "credentials.json")
SCOPES = ['https://www.googleapis.com/auth/drive'] # Reduced scope if possible, or keep full

class Tools:
    def __init__(self):
        self.config = self._load_config()

    def _load_config(self) -> Dict[str, Any]:
        try:
            with open(CONFIG_FILE, 'r') as f:
                return json.load(f)
        except Exception:
            return {}

    def _get_credentials(self, account_name: str, token_file: str):
        creds = None
        if not os.path.isabs(token_file):
            token_file = os.path.join(PROJECT_ROOT, token_file)

        if os.path.exists(token_file):
            try:
                creds = Credentials.from_authorized_user_file(token_file, SCOPES)
            except Exception:
                # Try with broader scopes if that failed? 
                # For now assume tokens match scopes or fail.
                pass
        
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception:
                    return None
            else:
                return None
        return creds

    def _get_service(self, account_name: str):
        account_config = self.config.get('accounts', {}).get(account_name)
        if not account_config:
            raise ValueError(f"Account '{account_name}' not found.")
            
        token_file = account_config['token_file']
        creds = self._get_credentials(account_name, token_file)
        
        if not creds:
             raise ValueError(f"Authentication failed for {account_name}.")

        return build('drive', 'v3', credentials=creds)

    def list_drive_files(self, account_name: str = 'personal', query: str = None, limit: int = 10) -> str:
        """
        List files in Google Drive.
        :param account_name: 'personal' or 'work'. Defaults to 'personal'.
        :param query: Optional search query.
        """
        try:
            self.config = self._load_config()
            service = self._get_service(account_name)
            
            q = query if query else "trashed = false"
            results = service.files().list(
                q=q, pageSize=limit, fields="files(id, name, mimeType)").execute()
            items = results.get('files', [])
            
            if not items:
                return "No files found."
            
            output = f"**Drive Files ({account_name}):**\n"
            for item in items:
                output += f"- **{item['name']}** (ID: `{item['id']}`)\n"
            return output
        except Exception as e:
            return f"Error listing files: {e}"
