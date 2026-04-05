import os
import io
import json
import argparse
import logging
import shutil
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from googleapiclient.errors import HttpError

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Scopes now include Drive Readonly (or Full if needed for uploads later, sticking to readonly/metadata for org)
# But user said "organize and download", organize might imply moving files on Drive. 
# Let's use full drive scope to be safe for "organizing" future requests.
SCOPES = [
    'https://www.googleapis.com/auth/drive',
    'https://www.googleapis.com/auth/calendar', # Keeping these to share token usage if possible, 
    'https://www.googleapis.com/auth/gmail.modify' # though tokens might need re-auth if scopes change.
]
# NOTE: Changing scopes invalidates old tokens. User will need to re-auth.

CONFIG_FILE = "config/config.json"

def load_config():
    with open(CONFIG_FILE, 'r') as f:
        return json.load(f)

def get_credentials(account_name, token_file):
    creds = None
    if os.path.exists(token_file):
        try:
            creds = Credentials.from_authorized_user_file(token_file, SCOPES)
        except Exception:
            logger.warning(f"Token file {token_file} invalid or scopes changed. Re-authenticating.")
            creds = None
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception:
                logger.warning("Token refresh failed. Re-authenticating.")
                creds = None
        
        if not creds:
            if not os.path.exists('.secrets/credentials.json'):
                 raise FileNotFoundError(".secrets/credentials.json not found in root.")
            flow = InstalledAppFlow.from_client_secrets_file('.secrets/credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        
        with open(token_file, 'w') as token:
            token.write(creds.to_json())
            
    return creds

def get_service(account_name, config):
    account_config = config['accounts'].get(account_name)
    if not account_config:
        raise ValueError(f"Account '{account_name}' not found in config.")
        
    token_file = account_config['token_file']
    creds = get_credentials(account_name, token_file)
    return build('drive', 'v3', credentials=creds)

def list_files(service, query=None, limit=20):
    """Lists files matching the query."""
    q = query if query else "trashed = false"
    results = service.files().list(
        q=q, pageSize=limit, fields="nextPageToken, files(id, name, mimeType)").execute()
    items = results.get('files', [])
    
    if not items:
        logger.info('No files found.')
    else:
        logger.info('Files:')
        for item in items:
            logger.info(u'{0} ({1}) - {2}'.format(item['name'], item['id'], item['mimeType']))
    return items

def download_file(service, file_id, dest_path):
    """Downloads a file or exports a Google Doc."""
    try:
        file = service.files().get(fileId=file_id).execute()
        mime_type = file['mimeType']
        name = file['name']
        
        request = None
        
        # Mapping Google types to export types
        EXPORT_MIME_TYPES = {
            'application/vnd.google-apps.document': ('application/vnd.openxmlformats-officedocument.wordprocessingml.document', '.docx'),
            'application/vnd.google-apps.spreadsheet': ('application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', '.xlsx'),
            'application/vnd.google-apps.presentation': ('application/pdf', '.pdf')
        }
        
        final_dest = dest_path
        
        if mime_type in EXPORT_MIME_TYPES:
            export_mime, ext = EXPORT_MIME_TYPES[mime_type]
            if not final_dest.endswith(ext):
                final_dest += ext
            request = service.files().export_media(fileId=file_id, mimeType=export_mime)
            logger.info(f"Exporting {name} to {final_dest}")
        else:
            request = service.files().get_media(fileId=file_id)
            logger.info(f"Downloading {name} to {final_dest}")
            
        fh = io.BytesIO()
        downloader = MediaIoBaseDownload(fh, request)
        done = False
        while done is False:
            status, done = downloader.next_chunk()
            # logger.info(f"Download {int(status.progress() * 100)}%.")
            
        with open(final_dest, 'wb') as f:
            f.write(fh.getbuffer())
        logger.info("Download complete.")
        
    except HttpError as error:
        logger.error(f"An error occurred: {error}")

def download_folder(service, folder_id, local_dir):
    """Recursively downloads a folder."""
    if not os.path.exists(local_dir):
        os.makedirs(local_dir)
        
    # List children
    query = f"'{folder_id}' in parents and trashed = false"
    children = list_files(service, query=query, limit=1000)
    
    for child in children:
        child_id = child['id']
        child_name = child['name']
        child_mime = child['mimeType']
        
        safe_name = "".join([c for c in child_name if c.isalpha() or c.isdigit() or c in (' ', '.', '_')]).rstrip()
        child_path = os.path.join(local_dir, safe_name)
        
        if child_mime == 'application/vnd.google-apps.folder':
            download_folder(service, child_id, child_path)
        else:
            download_file(service, child_id, child_path)

def main():
    parser = argparse.ArgumentParser(description="Google Drive Manager")
    parser.add_argument("--action", required=True, choices=['list', 'download_file', 'download_folder'])
    parser.add_argument("--account", required=True, help="Account name from config")
    parser.add_argument("--query", help="Query for listing files")
    parser.add_argument("--file_id", help="File ID for download")
    parser.add_argument("--folder_id", help="Folder ID for recursive download")
    parser.add_argument("--dest", help="Destination path for download")
    
    args = parser.parse_args()
    config = load_config()
    
    try:
        service = get_service(args.account, config)
        
        if args.action == 'list':
            list_files(service, query=args.query)
            
        elif args.action == 'download_file':
            if not args.file_id or not args.dest:
                print("Error: --file_id and --dest required")
                return
            download_file(service, args.file_id, args.dest)
            
        elif args.action == 'download_folder':
            if not args.folder_id or not args.dest:
                print("Error: --folder_id and --dest required")
                return
            download_folder(service, args.folder_id, args.dest)
            
    except Exception as e:
        logger.error(f"Error: {e}")

if __name__ == "__main__":
    main()
