import os
import sys
import sqlite3
import imaplib
import smtplib
import email
from email.message import EmailMessage
import logging

# Check for required packages
try:
    import ollama
    from dotenv import load_dotenv
except ImportError:
    print("Missing dependencies. Please run: pip install -r requirements.txt")
    sys.exit(1)

# Import Finance Manager
# Import Finance Manager
try:
    from execution.finance_manager import FinanceManager
except ImportError:
    from finance_manager import FinanceManager

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Load environment variables
load_dotenv()

# --- CONFIGURATION ---
EMAIL_USER = os.getenv("EMAIL_USER")
EMAIL_PASS = os.getenv("EMAIL_PASS")
IMAP_SERVER = os.getenv("IMAP_SERVER", "imap.gmail.com")
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
MODEL_NAME = os.getenv("OLLAMA_MODEL", "llama3")

DB_FILE = "local_memory.db"

SYSTEM_PROMPT = """
You are a helpful personal assistant running locally on the user's machine.
You have access to their emails, local database of facts, and financial data.

Capabilities:
1. Email: specific summaries of emails, sending emails.
2. Finance: Provide spending summaries, list recent transactions.
   - If asked about "spending", "budget", or "finance", use the finance summary.
   - If asked about "recent transactions" or "What did I buy", use the recent transactions list.

When the user asks to read emails, summarize the most recent ones.
When the user asks to send an email, guide them through it.
When the user asks about money, give a clear financial summary.

Keep your responses concise and conversational.
"""

# --- DATABASE LOGIC ---
def init_db():
    """Initialize the SQLite database for local memory."""
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS memory 
                     (id INTEGER PRIMARY KEY, key TEXT UNIQUE, value TEXT)''')
        conn.commit()
        conn.close()
    except Exception as e:
        logging.error(f"Database initialization failed: {e}")

def save_memory(key, value):
    """Save a fact to the local database."""
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute("INSERT OR REPLACE INTO memory (key, value) VALUES (?, ?)", (key, value))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logging.error(f"Failed to save memory: {e}")
        return False

def get_memory(key):
    """Retrieve a fact from the local database."""
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute("SELECT value FROM memory WHERE key=?", (key,))
        result = c.fetchone()
        conn.close()
        return result[0] if result else None
    except Exception as e:
        logging.error(f"Failed to get memory: {e}")
        return None

# --- EMAIL TOOLS ---
def read_emails(limit=5):
    """Fetch and summarize the latest emails."""
    if not EMAIL_USER or not EMAIL_PASS:
        return "Error: Email credentials are not set in the .env file."

    try:
        logging.info("Connecting to IMAP server...")
        mail = imaplib.IMAP4_SSL(IMAP_SERVER)
        mail.login(EMAIL_USER, EMAIL_PASS)
        mail.select('inbox')
        
        # Search for all emails
        status, messages = mail.search(None, 'ALL')
        if not messages[0]:
            return "No emails found in Inbox."

        email_ids = messages[0].split()[-limit:] # Get last 'limit' emails
        
        summaries = []
        for e_id in email_ids:
            _, msg_data = mail.fetch(e_id, '(RFC822)')
            msg = email.message_from_bytes(msg_data[0][1])
            
            subject = msg['Subject']
            sender = msg['From']
            date = msg['Date']
            
            # Robust body extraction
            body = ""
            html_body = None
            
            if msg.is_multipart():
                for part in msg.walk():
                    content_type = part.get_content_type()
                    if content_type == "text/plain":
                        body = part.get_payload(decode=True).decode(errors='ignore')
                    elif content_type == "text/html":
                        html_body = part.get_payload(decode=True).decode(errors='ignore')
            else:
                content_type = msg.get_content_type()
                if content_type == "text/plain":
                    body = msg.get_payload(decode=True).decode(errors='ignore')
                elif content_type == "text/html":
                    html_body = msg.get_payload(decode=True).decode(errors='ignore')

            # Fallback to HTML if no plain text
            if not body and html_body:
                import re
                body = re.sub('<[^<]+?>', '', html_body) # Basic tag stripping

            # Clean up whitespace and limit length
            body = " ".join(body.split())
            body_snippet = (body[:500] + '...') if len(body) > 500 else body
            
            summaries.append(f"Date: {date}\nFrom: {sender}\nSubject: {subject}\nSnippet: {body_snippet}\n---")
        
        mail.close()
        mail.logout()
        return "\n".join(summaries)
    except Exception as e:
        logging.error(f"Error reading emails: {e}")
        return f"Error reading emails: {e}"

def send_email(to_email, subject, body):
    """Send an email via SMTP."""
    if not EMAIL_USER or not EMAIL_PASS:
        return "Error: Email credentials are not set in the .env file."

    try:
        msg = EmailMessage()
        msg.set_content(body)
        msg['Subject'] = subject
        msg['From'] = EMAIL_USER
        msg['To'] = to_email

        logging.info(f"Sending email to {to_email}...")
        with smtplib.SMTP_SSL(SMTP_SERVER, 465) as smtp:
            smtp.login(EMAIL_USER, EMAIL_PASS)
            smtp.send_message(msg)
        return "Email sent successfully."
    except Exception as e:
        logging.error(f"Error sending email: {e}")
        return f"Error sending email: {e}"

def scan_for_statements(limit=10):
    """Scan emails for CSV attachments and save them."""
    if not EMAIL_USER or not EMAIL_PASS:
        return "Error: Email credentials missing."

    download_dir = r"C:\Users\themo\OneDrive\Documents\money"
    
    try:
        logging.info("Scanning for CSV attachments...")
        mail = imaplib.IMAP4_SSL(IMAP_SERVER)
        mail.login(EMAIL_USER, EMAIL_PASS)
        mail.select('inbox')
        
        status, messages = mail.search(None, 'ALL')
        email_ids = messages[0].split()[-limit:]
        
        count = 0
        for e_id in email_ids:
            _, msg_data = mail.fetch(e_id, '(RFC822)')
            msg = email.message_from_bytes(msg_data[0][1])
            
            for part in msg.walk():
                if part.get_content_maintype() == 'multipart':
                    continue
                if part.get('Content-Disposition') is None:
                    continue
                    
                filename = part.get_filename()
                if filename and filename.lower().endswith('.csv'):
                    filepath = os.path.join(download_dir, filename)
                    # Avoid overwriting or maybe append timestamp? 
                    # For now simple save.
                    with open(filepath, 'wb') as f:
                        f.write(part.get_payload(decode=True))
                    count += 1
                    logging.info(f"Downloaded: {filename}")

        mail.close()
        mail.logout()
        return f"Downloaded {count} CSV files to {download_dir}."
    except Exception as e:
        logging.error(f"Error scanning attachments: {e}")
        return f"Error: {e}"

# --- CHAT LOGIC ---
def chat_with_llm(user_input, chat_history):
    """Send input to Ollama and get a response."""
    chat_history.append({'role': 'user', 'content': user_input})
    
    try:
        response = ollama.chat(model=MODEL_NAME, messages=[
            {'role': 'system', 'content': SYSTEM_PROMPT},
            *chat_history
        ])
        answer = response['message']['content']
        chat_history.append({'role': 'assistant', 'content': answer})
        return answer, chat_history
    except Exception as e:
        return f"Error communicating with Ollama: {e}. Is Ollama running?", chat_history

# --- MAIN LOOP ---
def main():
    init_db()
    
    # Initialize Finance Manager
    fm = FinanceManager()
    
    history = []
    
    print("="*60)
    print(f"Local Assistant Online (Model: {MODEL_NAME})")
    print("Type 'quit' or 'exit' to stop.")
    print("Commands: 'read email', 'scan', 'import', 'dashboard', 'spending'")
    print("="*60)
    
    # Check dependencies warning
    if not EMAIL_USER:
        print("Warning: EMAIL_USER not found in .env. Email features will not work.")
    
    while True:
        try:
            user_input = input("\nYou: ").strip()
        except KeyboardInterrupt:
            print("\nExiting...")
            break

        if not user_input:
            continue

        if user_input.lower() in ['quit', 'exit']:
            print("Goodbye!")
            break
            
        # --- SIMPLE TOOL ROUTING ---
        clean_input = user_input.lower()
        
        # 1. Email Tools
        if "read email" in clean_input or "check email" in clean_input:
            print("\nAssistant: Checking your inbox...")
            email_content = read_emails()
            prompt = f"The user asked to check emails. Here is the raw content:\n{email_content}\nSummarize these."
            response, history = chat_with_llm(prompt, history)
            print(f"Assistant: {response}")
            continue

        if "scan" in clean_input and "statement" in clean_input:
            print("\nAssistant: Scanning for CSV attachments...")
            result = scan_for_statements()
            print(f"Assistant: {result}")
            continue
            
        if "send email" in clean_input:
            print("\nAssistant: Sure, I can help send an email.")
            to = input("To: ")
            subject = input("Subject: ")
            body = input("Body: ")
            
            confirm = input(f"Send to {to}? (y/n): ")
            if confirm.lower() == 'y':
                result = send_email(to, subject, body)
                print(f"Assistant: {result}")
            else:
                print("Assistant: Cancelled.")
            continue

        # 2. Finance Tools
        if "dashboard" in clean_input:
            print("\nAssistant: Launching Dashboard...")
            import subprocess
            # Run dashboard.py in a separate process
            subprocess.Popen([sys.executable, "execution/dashboard.py"])
            print("Assistant: Dashboard running on http://127.0.0.1:5000")
            continue

        if "import" in clean_input and "csv" in clean_input:
             print("\nAssistant: Importing CSVs...")
             result = fm.import_csvs()
             print(f"Assistant: {result}")
             continue

        if "spending" in clean_input or "budget" in clean_input or "how much" in clean_input:
            print("\nAssistant: Analyzing spending...")
            data = fm.get_spending_summary(days=30)
            prompt = f"User asked: {user_input}\nContext - Spending Data (30 days):\n{data}\n\nAnswer the user naturally using this data."
            response, history = chat_with_llm(prompt, history)
            print(f"Assistant: {response}")
            continue

        if "recent" in clean_input or "transaction" in clean_input:
            print("\nAssistant: Fetching recent transactions...")
            data = fm.get_recent_transactions(limit=5)
            prompt = f"User asked: {user_input}\nContext - Recent Transactions:\n{data}\n\nAnswer the user naturally using this data."
            response, history = chat_with_llm(prompt, history)
            print(f"Assistant: {response}")
            continue

        # --- DEFAULT CHAT ---
        response, history = chat_with_llm(user_input, history)
        print(f"Assistant: {response}")

if __name__ == "__main__":
    main()
