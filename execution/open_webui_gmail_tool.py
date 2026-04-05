
import os
import sys
import json
import base64
import logging
from email.mime.text import MIMEText
from typing import Dict, Any, List

# --- Embedded Dependencies ---
# This ensures the tool works even if local imports fail.
try:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
except ImportError:
    # If dependencies are missing, the tool will fail to load in UI.
    # The user should ensure `pip install google-auth google-auth-oauthlib google-api-python-client` 
    # was run in the Open WebUI environment.
    pass

# --- Configuration Constants ---
# HARDCODED PATHS for reliability.
PROJECT_ROOT = r"c:\Users\themo\OneDrive\Documents\anti_projects"
CONFIG_FILE = os.path.join(PROJECT_ROOT, "config", "config.json")
CREDENTIALS_FILE = os.path.join(PROJECT_ROOT, ".secrets", "credentials.json")

# Defined Scopes
SCOPES = [
    'https://www.googleapis.com/auth/gmail.modify',
    'https://www.googleapis.com/auth/calendar',
    'https://www.googleapis.com/auth/drive'
]

class Tools:
    def __init__(self):
        """
        Initialize the Gmail Tool.
        """
        self.config = self._load_config()

    def _load_config(self) -> Dict[str, Any]:
        try:
            with open(CONFIG_FILE, 'r') as f:
                return json.load(f)
        except Exception as e:
            return {}

    def _get_credentials(self, account_name: str, token_file: str):
        """Gets valid user credentials from storage."""
        creds = None
        # Ensure token file path is absolute
        if not os.path.isabs(token_file):
            token_file = os.path.join(PROJECT_ROOT, token_file)

        if os.path.exists(token_file):
            try:
                creds = Credentials.from_authorized_user_file(token_file, SCOPES)
            except Exception:
                creds = None
        
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception:
                    creds = None
            
            if not creds:
                if not os.path.exists(CREDENTIALS_FILE):
                     raise FileNotFoundError(f"Credentials file not found at: {CREDENTIALS_FILE}")
                
                # We cannot launch a browser flow from within the LLM Tool execution easily.
                # Use the existing token if possible, or warn the user.
                return None
            
            # Save the refreshed credentials
            with open(token_file, 'w') as token:
                token.write(creds.to_json())
                
        return creds

    def _get_service(self, api: str, version: str, account_name: str):
        account_config = self.config.get('accounts', {}).get(account_name)
        if not account_config:
            raise ValueError(f"Account '{account_name}' not found in config.")
            
        token_file = account_config['token_file']
        creds = self._get_credentials(account_name, token_file)
        
        if not creds:
             raise ValueError("Authentication failed. Please use the terminal script to authorize first.")

        return build(api, version, credentials=creds)

    def list_unread_emails(self, account_name: str = 'personal', limit: int = 5) -> str:
        """
        List unread emails from the specified Gmail account.
        
        :param account_name: The account to use ('personal' or 'work'). Defaults to 'personal'.
        :param limit: maximum number of emails to retrieve (default 5).
        """
        try:
            # Force reload config in case it changed
            self.config = self._load_config()
            service = self._get_service('gmail', 'v1', account_name)
            
            results = service.users().messages().list(userId='me', q="is:unread", maxResults=limit).execute()
            messages = results.get('messages', [])
            
            if not messages:
                return "No unread emails found."
                
            output = f"**Unread Emails ({account_name}):**\n"
            for msg in messages:
                m = service.users().messages().get(userId='me', id=msg['id'], format='metadata').execute()
                headers = {h['name']: h['value'] for h in m['payload']['headers']}
                subject = headers.get('Subject', '(No Subject)')
                sender = headers.get('From', '(Unknown)')
                output += f"- **From:** {sender}\n  **Subject:** {subject}\n\n"
            return output
        except Exception as e:
            return f"Error: {e}"

    def create_email_draft(self, to: str, subject: str, body: str, account_name: str = 'personal') -> str:
        """
        Create a draft email.
        
        :param to: Recipient email address.
        :param subject: Email subject.
        :param body: Email body content.
        :param account_name: 'personal' or 'work'. Defaults to 'personal'.
        """
        try:
            self.config = self._load_config()
            service = self._get_service('gmail', 'v1', account_name)
            
            message = MIMEText(body)
            message['to'] = to
            message['subject'] = subject
            raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
            
            body_payload = {'message': {'raw': raw}}
            draft = service.users().drafts().create(userId='me', body=body_payload).execute()
            
            return f"Draft created successfully! Draft ID: {draft['id']}"
        except Exception as e:
            return f"Error creating draft: {e}"
