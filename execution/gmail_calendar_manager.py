
import os
import datetime
import json
import argparse
import logging
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

SCOPES = [
    'https://www.googleapis.com/auth/gmail.modify',
    'https://www.googleapis.com/auth/calendar'
]

CONFIG_FILE = "config/config.json"

def load_config():
    with open(CONFIG_FILE, 'r') as f:
        return json.load(f)

def get_credentials(account_name, token_file):
    """Gets valid user credentials from storage."""
    creds = None
    if os.path.exists(token_file):
        creds = Credentials.from_authorized_user_file(token_file, SCOPES)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists('.secrets/credentials.json'):
                 raise FileNotFoundError(".secrets/credentials.json not found. Cannot authenticate.")
            flow = InstalledAppFlow.from_client_secrets_file(
                '.secrets/credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        
        # Save the credentials for the next run
        with open(token_file, 'w') as token:
            token.write(creds.to_json())
            
    return creds

def get_service(api, version, account_name, config):
    account_config = config['accounts'].get(account_name)
    if not account_config:
        raise ValueError(f"Account '{account_name}' not found in config.")
        
    token_file = account_config['token_file']
    creds = get_credentials(account_name, token_file)
    return build(api, version, credentials=creds)

def update_schedule(config, account_name, source_file):
    """Reads schedule from source_file and adds to Calendar."""
    logger.info(f"Updating schedule for account: {account_name}")
    
    if not os.path.exists(source_file):
        logger.error(f"Source file {source_file} not found.")
        return

    with open(source_file, 'r') as f:
        shifts = json.load(f)
        
    service = get_service('calendar', 'v3', account_name, config)
    calendar_id = config['accounts'][account_name].get('calendar_id', 'primary')
    
    for shift in shifts:
        # Check if event already exists (simplistic check by time)
        start_time = shift['start']
        end_time = shift['end']
        
        events_result = service.events().list(
            calendarId=calendar_id, timeMin=start_time + "Z", timeMax=end_time + "Z",
            singleEvents=True, orderBy='startTime').execute()
        events = events_result.get('items', [])
        
        duplicate = False
        for event in events:
            if event['summary'] == shift['summary']:
                duplicate = True
                break
        
        if duplicate:
            logger.info(f"Skipping duplicate event: {shift['summary']} at {start_time}")
            continue
            
        event_body = {
            'summary': shift['summary'],
            'location': shift.get('location', ''),
            'description': 'Imported from Target MyTime',
            'start': {'dateTime': start_time, 'timeZone': 'America/New_York'}, # default TZ needs config
            'end': {'dateTime': end_time, 'timeZone': 'America/New_York'},
        }
        
        service.events().insert(calendarId=calendar_id, body=event_body).execute()
        logger.info(f"Added event: {shift['summary']} at {start_time}")

def sync_calendars(config):
    """Syncs calendars based on config 'sync_to'."""
    logger.info("Starting Calendar Sync...")
    
    accounts = config['accounts']
    for source_name, source_conf in accounts.items():
        targets = source_conf.get('sync_to', [])
        if not targets:
            continue
            
        logger.info(f"Syncing from {source_name} to {targets}")
        source_service = get_service('calendar', 'v3', source_name, config)
        
        # Get events for next 7 days
        now = datetime.datetime.utcnow().isoformat() + 'Z'  # 'Z' indicates UTC time
        week_later = (datetime.datetime.utcnow() + datetime.timedelta(days=7)).isoformat() + 'Z'
        
        events_result = source_service.events().list(
            calendarId='primary', timeMin=now, timeMax=week_later,
            singleEvents=True, orderBy='startTime').execute()
        source_events = events_result.get('items', [])
        
        for target_name in targets:
            target_service = get_service('calendar', 'v3', target_name, config)
            
            for event in source_events:
                # Create a placeholder event
                summary = f"[Sync] Busy ({source_name})"
                start = event['start']
                end = event['end']
                
                # Check for existence
                existing = target_service.events().list(
                    calendarId='primary', timeMin=start.get('dateTime'), timeMax=end.get('dateTime'),
                    q=summary, singleEvents=True).execute()
                
                if not existing.get('items'):
                    body = {
                        'summary': summary,
                        'start': start,
                        'end': end,
                        'description': f"Synced from {source_name}"
                    }
                    target_service.events().insert(calendarId='primary', body=body).execute()
                    logger.info(f"Synced event to {target_name}: {summary}")

def organize_inbox(config, account_name):
    """Organizes inbox based on rules."""
    logger.info(f"Organizing inbox for: {account_name}")
    service = get_service('gmail', 'v1', account_name, config)
    rules = config['accounts'][account_name].get('email_rules', {})
    
    # 1. Archive Newsletters (Example Rule)
    if rules.get('archive_newsletters'):
        results = service.users().messages().list(userId='me', q="category:promotions is:unread").execute()
        messages = results.get('messages', [])
        if messages:
             logger.info(f"Archiving {len(messages)} promotional emails.")
             batch = {'ids': [m['id'] for m in messages], 'removeLabelIds': ['INBOX']}
             service.users().messages().batchModify(userId='me', body=batch).execute()

    # 2. Flag Keywords
    keywords = rules.get('flag_keywords', [])
    for word in keywords:
        query = f"subject:{word} is:unread -is:starred"
        results = service.users().messages().list(userId='me', q=query).execute()
        messages = results.get('messages', [])
        if messages:
            logger.info(f"Flagging {len(messages)} emails with keyword '{word}'")
            # STAR them (Label ID for Starred is usually 'STARRED')
            batch = {'ids': [m['id'] for m in messages], 'addLabelIds': ['STARRED']}
            service.users().messages().batchModify(userId='me', body=batch).execute()

def main():
    parser = argparse.ArgumentParser(description="Personal Assistant Manager")
    parser.add_argument("--action", required=True, choices=['update_schedule', 'sync_calendars', 'organize_inbox'])
    parser.add_argument("--account", help="Account name to act on (or 'all' for inbox).")
    parser.add_argument("--source", help="Source file for schedule update.")
    
    args = parser.parse_args()
    config = load_config()
    
    try:
        if args.action == 'update_schedule':
            if not args.account or not args.source:
                print("Error: --account and --source required for update_schedule")
                return
            update_schedule(config, args.account, args.source)
            
        elif args.action == 'sync_calendars':
            sync_calendars(config)
            
        elif args.action == 'organize_inbox':
            if args.account == 'all':
                for acc in config['accounts']:
                    organize_inbox(config, acc)
            elif args.account:
                organize_inbox(config, args.account)
            else:
                print("Error: --account required")
                
    except Exception as e:
        logger.error(f"Global Error: {e}")
        # raise # Uncomment for debug

if __name__ == "__main__":
    main()
