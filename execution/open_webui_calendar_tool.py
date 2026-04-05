
import os
import sys
import json
import datetime
import logging
from typing import Dict, Any, List

# --- Embedded Dependencies ---
try:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
except ImportError:
    pass

# --- Configuration Constants ---
PROJECT_ROOT = r"c:\Users\themo\OneDrive\Documents\anti_projects"
CONFIG_FILE = os.path.join(PROJECT_ROOT, "config", "config.json")
CREDENTIALS_FILE = os.path.join(PROJECT_ROOT, ".secrets", "credentials.json")

# Scopes
SCOPES = [
    'https://www.googleapis.com/auth/calendar',
    'https://www.googleapis.com/auth/gmail.modify',
    'https://www.googleapis.com/auth/drive'
]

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
                creds = None
        
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception:
                    creds = None
            
            if not creds:
                # Without explicit auth flow here, we rely on existing tokens.
                return None
            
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
             raise ValueError(f"Authentication failed for {account_name}.")

        return build(api, version, credentials=creds)

    def get_upcoming_events(self, account_name: str = 'personal', days: int = 7) -> str:
        """
        Get upcoming calendar events.
        :param account_name: 'personal' or 'work'. Defaults to 'personal'.
        :param days: Number of days to look ahead (default 7).
        """
        try:
            # Reload config
            self.config = self._load_config()
            service = self._get_service('calendar', 'v3', account_name)
            
            now = datetime.datetime.utcnow().isoformat() + 'Z'
            end = (datetime.datetime.utcnow() + datetime.timedelta(days=days)).isoformat() + 'Z'
            
            events_result = service.events().list(
                calendarId='primary', timeMin=now, timeMax=end,
                singleEvents=True, orderBy='startTime').execute()
            events = events_result.get('items', [])
            
            if not events:
                return f"No upcoming events found for {account_name} in the next {days} days."
                
            output = f"**Upcoming events for {account_name}:**\n"
            for event in events:
                start = event['start'].get('dateTime', event['start'].get('date'))
                summary = event.get('summary', 'No Title')
                output += f"- **{start}**: {summary}\n"
                
            return output
        except Exception as e:
            return f"Error fetching events: {e}"

    def add_calendar_event(self, summary: str, start_time: str, end_time: str, account_name: str = 'personal') -> str:
        """
        Add a new event to the calendar.
        :param summary: Event title
        :param start_time: Start (ISO or YYYY-MM-DD HH:MM)
        :param end_time: End (ISO or YYYY-MM-DD HH:MM)
        :param account_name: 'personal' or 'work'. Defaults to 'personal'.
        """
        try:
            self.config = self._load_config()
            service = self._get_service('calendar', 'v3', account_name)
            
            if 'T' not in start_time: start_time = start_time.replace(' ', 'T')
            if 'T' not in end_time: end_time = end_time.replace(' ', 'T')
                
            event = {
                'summary': summary,
                'start': {'dateTime': start_time, 'timeZone': 'America/New_York'},
                'end': {'dateTime': end_time, 'timeZone': 'America/New_York'},
            }
            
            created_event = service.events().insert(calendarId='primary', body=event).execute()
            return f"Event created! Link: {created_event.get('htmlLink')}"
        except Exception as e:
            return f"Error creating event: {e}"
