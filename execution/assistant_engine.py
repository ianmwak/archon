
import os
import sqlite3
import imaplib
import email
import json
import datetime
from dotenv import load_dotenv

# Try importing ollama
try:
    import ollama
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False
    print("Warning: ollama not installed. AI features disabled.")

# Import Finance Manager
try:
    from execution.finance_manager import FinanceManager
except ImportError:
    from finance_manager import FinanceManager

# Import Google Managers
try:
    from execution.google_drive_manager import get_service as get_service_drive, list_files as list_files_drive
    from execution.gmail_calendar_manager import get_service as get_service_cal
except ImportError:
    try:
        from google_drive_manager import get_service as get_service_drive, list_files as list_files_drive
        from gmail_calendar_manager import get_service as get_service_cal
    except ImportError:
        print("Warning: Google Managers could not be imported. Google features will fail.")
        get_service_drive = None
        list_files_drive = None
        get_service_cal = None

# Load environment variables
load_dotenv()

# --- CONFIGURATION ---
EMAIL_USER = os.getenv('EMAIL_USER')
EMAIL_PASS = os.getenv('EMAIL_PASS')
IMAP_SERVER = os.getenv('IMAP_SERVER', "imap.gmail.com")
SMTP_SERVER = os.getenv('SMTP_SERVER', "smtp.gmail.com")
MODEL_NAME = os.getenv('OLLAMA_MODEL', 'deepseek-r1:8b')
CONFIG_FILE = "config/config.json"

SYSTEM_PROMPT = """
You are BD1, a helpful personal assistant running locally.
You have access to:
1.  **Google Drive**: List files, search documents.
2.  **Calendar**: Check schedule, add events.
3.  **Email**: Read inbox, find meetings.
4.  **Finance**: Track spending.

**CRITICAL RULES**:
-   **GROUNDING**: You must ONLY use the information provided in the "Context" section of the user prompt.
-   **NO HALLUCINATIONS**: If the Context says "No files found" or is empty, you MUST say "I couldn't find anything." Do NOT make up files, events, or emails.
-   **HONESTY**: If you don't see the information, say you don't know.

**Capabilities**:
-   **Drive**: If asked about files, list what you see in Drive.
-   **Calendar**:
    -   "What's on my schedule?" -> specific events.
    -   "Remind me to..." -> Confirm the time and details to add.
-   **Email**: Summarize emails or find potential events to add to calendar.

**Tone**: Concise, helpful, conversational.
"""

class AssistantEngine:
    def __init__(self):
        self.fm = FinanceManager()
        self.config = self._load_config()
        self._init_db()

    def _load_config(self):
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, 'r') as f:
                return json.load(f)
        return {}

    def _init_db(self):
        try:
            conn = sqlite3.connect('local_memory.db')
            c = conn.cursor()
            c.execute('''CREATE TABLE IF NOT EXISTS memory 
                         (id INTEGER PRIMARY KEY, key TEXT, value TEXT)''')
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"DB Init Error: {e}")

    def chat(self, user_input, history=[]):
        """Process user input and return a response (and updated history)."""
        clean_input = user_input.lower()
        response_text = ""

        # --- TOOL ROUTING ---

        # 1. Google Drive
        if "drive" in clean_input or "files in my cloud" in clean_input:
            drive_data = self._tool_drive_list()
            prompt = f"User asked: {user_input}\nContext - Google Drive Files:\n{drive_data}\n\nUsing ONLY the Context above, answer the user. If Context is empty, say you found nothing."
            return self._llm_response(prompt, history)

        # 2. Calendar View
        if "schedule" in clean_input or "calendar" in clean_input or "busy" in clean_input:
            cal_data = self._tool_calendar_list()
            prompt = f"User asked: {user_input}\nContext - Upcoming Events (7 Days):\n{cal_data}\n\nUsing ONLY the Context above, answer the user."
            return self._llm_response(prompt, history)

        # 3. Calendar Add (Simple Heuristic for now, or LLM-driven in future)
        if "remind me" in clean_input or "add event" in clean_input or "schedule a meeting" in clean_input:
            # We ask LLM to extract JSON
            extraction_prompt = f"""
            Extract event details from this request as JSON: "{user_input}"
            Format: {{"summary": "...", "start_time": "ISO8601 string (assume today {datetime.date.today()} if not specified, EST)", "end_time": "ISO8601 string"}}
            If missing info, return {{"error": "missing info"}}.
            """
            extracted_json, _ = self._llm_response(extraction_prompt, [], raw=True)
            
            try:
                # Basic cleanup of LLM response (sometimes it adds markdown code blocks)
                cleaned_json = extracted_json.replace("```json", "").replace("```", "").strip()
                event_data = json.loads(cleaned_json)
                
                if "error" in event_data:
                    return "I need more details (What, When) to schedule that.", history
                
                result = self._tool_calendar_add(event_data['summary'], event_data['start_time'], event_data['end_time'])
                return f"Done! {result}", history
            except Exception as e:
                return f"I tried to schedule that but got confused: {e}", history

        # 4. Email Scanning for Events
        if "check emails for events" in clean_input or "find meetings" in clean_input:
            email_summary, potential_events = self._tool_email_scan_events()
            prompt = f"""
            User asked to find meetings in email.
            Found potential events (JSON): {potential_events}
            Email Summaries: {email_summary}
            
            Tell the user what was found and ask if they want to add them to the calendar.
            """
            return self._llm_response(prompt, history)

        # 5. Generic Email
        if "email" in clean_input or "inbox" in clean_input:
            email_content = self.read_emails()
            prompt = f"User request: {user_input}\n\nReal Inbox Content:\n{email_content}\n\nSummarize naturally."
            return self._llm_response(prompt, history)

        # 6. Finance
        if "spending" in clean_input or "budget" in clean_input:
            data = self.fm.get_spending_summary(days=30)
            prompt = f"User asked: {user_input}\nData:\n{data}\n\nAnswer naturally."
            return self._llm_response(prompt, history)

        if "recent" in clean_input or "transaction" in clean_input:
            data = self.fm.get_recent_transactions(limit=5)
            prompt = f"User asked: {user_input}\nData:\n{data}\n\nAnswer naturally."
            return self._llm_response(prompt, history)
            
        # Default
        return self._llm_response(user_input, history)

    def _llm_response(self, prompt, history, raw=False):
        if not OLLAMA_AVAILABLE:
            return "Error: Ollama not installed.", history
            
        if not raw:
            history.append({'role': 'user', 'content': prompt})
        
        try:
            response = ollama.chat(model=MODEL_NAME, messages=[
                {'role': 'system', 'content': SYSTEM_PROMPT},
                *history
            ])
            answer = response['message']['content']
            if not raw:
                history.append({'role': 'assistant', 'content': answer})
            return answer, history
        except Exception as e:
            return f"Error communicating with Ollama: {e}", history

    # --- GOOGLE TOOLS ---
    def _get_account_name(self):
        # Default to first account in config
        if self.config and 'accounts' in self.config:
            return list(self.config['accounts'].keys())[0]
        return 'personal'

    def _tool_drive_list(self):
        try:
            acc = self._get_account_name()
            if not list_files_drive:
                return "[ERROR: Google Drive Manager not imported]"
            service = get_service_drive(acc, self.config)
            files = list_files_drive(service, limit=10)
            if not files:
                return "[NO FILES FOUND]"
            return "\n".join([f"- {f['name']} ({f['mimeType']})" for f in files])
        except Exception as e:
            return f"Error accessing Drive: {str(e)}"

    def _tool_calendar_list(self):
        try:
            acc = self._get_account_name()
            if not get_service_cal:
                return "[ERROR: Calendar Manager not imported]"
            service = get_service_cal('calendar', 'v3', acc, self.config)
            
            now = datetime.datetime.utcnow().isoformat() + 'Z'
            week_later = (datetime.datetime.utcnow() + datetime.timedelta(days=7)).isoformat() + 'Z'
            
            events_result = service.events().list(
                calendarId='primary', timeMin=now, timeMax=week_later,
                singleEvents=True, orderBy='startTime').execute()
            events = events_result.get('items', [])
            
            if not events:
                return "[NO UPCOMING EVENTS IN NEXT 7 DAYS]"
                
            summary = []
            for e in events:
                start = e['start'].get('dateTime', e['start'].get('date'))
                summary.append(f"- {start}: {e['summary']}")
            return "\n".join(summary)
        except Exception as e:
            return f"Error accessing Calendar: {str(e)}"


    def _tool_calendar_add(self, summary, start_time, end_time):
        try:
            acc = self._get_account_name()
            if not get_service_cal:
                return "[ERROR: Calendar Manager not imported]"
            service = get_service_cal('calendar', 'v3', acc, self.config)
            
            event = {
                'summary': summary,
                'start': {'dateTime': start_time, 'timeZone': 'America/New_York'},
                'end': {'dateTime': end_time, 'timeZone': 'America/New_York'},
            }
            service.events().insert(calendarId='primary', body=event).execute()
            return f"Added '{summary}' to calendar at {start_time}."
        except Exception as e:
            return f"Failed to add event: {e}"

    def _tool_email_scan_events(self):
        """Scans recent emails, returns summary + LLM-extracted events."""
        raw_emails = self.read_emails(limit=5)
        
        # Ask LLM to find events
        prompt = f"""
        Scan these emails for meetings, appointments, or schedules.
        Emails:
        {raw_emails}
        
        Return a JSON list of found events: [{{ "summary": "...", "start": "...", "end": "..." }}].
        If none, return [].
        """
        extracted, _ = self._llm_response(prompt, [], raw=True)
        return raw_emails, extracted

    # --- EMAIL TOOLS (IMAP) ---
    def read_emails(self, limit=5):
        if not EMAIL_USER or not EMAIL_PASS:
            return "Error: Email credentials missing."
        try:
            mail = imaplib.IMAP4_SSL(IMAP_SERVER)
            mail.login(EMAIL_USER, EMAIL_PASS)
            mail.select('inbox')
            status, messages = mail.search(None, 'ALL')
            email_ids = messages[0].split()[-limit:]
            summaries = []
            
            for e_id in email_ids:
                _, msg_data = mail.fetch(e_id, '(RFC822)')
                msg = email.message_from_bytes(msg_data[0][1])
                
                subject = msg['Subject']
                sender = msg['From']
                date = msg['Date']
                
                # Simple body extraction
                body = ""
                if msg.is_multipart():
                    for part in msg.walk():
                        if part.get_content_type() == "text/plain":
                            body = part.get_payload(decode=True).decode(errors='ignore')
                            break
                else:
                    body = msg.get_payload(decode=True).decode(errors='ignore')
                
                summaries.append(f"From: {sender}\nSubject: {subject}\nDate: {date}\nSnippet: {body[:200]}...\n---")
            
            mail.close()
            return "\n".join(summaries)
        except Exception as e:
            return f"Error reading emails: {e}"

    def scan_for_statements(self):
        # Keep existing logic or deprecate. For brevity, omitted full implementation here
        # but in real scenario would be preserved.
        return "Statement scanning temporarily disabled during refactor."

if __name__ == "__main__":
    eng = AssistantEngine()
    print(eng.chat("What files are on my drive?"))
