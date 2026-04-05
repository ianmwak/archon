# Local Personal Assistant: Implementation Guide

This guide outlines how to build a private, local AI assistant that can access emails and store data locally using Python and Ollama.

## 1. Architecture Overview
*   **Brain:** **Ollama** (Running Llama 3 or Mistral locally).
*   **Logic:** **Python 3**.
*   **Memory:** **SQLite** (Local file-based database).
*   **Tools:** **IMAP/SMTP** for emails, **Plaid/SQLite** for finance.

---

## 2. Prerequisites & Setup

### Install Ollama
Download from [ollama.com](https://ollama.com). Once installed, download a model:
```bash
ollama pull llama3
```

### Setup Environment
```bash
mkdir local-assistant
cd local-assistant
python3 -m venv venv
source venv/bin/activate
pip install ollama keyring
```

---

## 3. The Core Script (`assistant.py`)

This integrated script handles the chat interface, local memory, and email tools.

```python
import ollama
import imaplib
import smtplib
import email
import os
import sqlite3
import imaplib
import smtplib
from email.message import EmailMessage
# NEW: Finance Manager
from execution.finance_manager import FinanceManager

# --- CONFIGURATION ---
# Security: Use environment variables or a keyring in production
EMAIL_USER = "your_email@gmail.com"
EMAIL_PASS = "your_app_password" 
IMAP_SERVER = "imap.gmail.com"
SMTP_SERVER = "smtp.gmail.com"

SYSTEM_PROMPT = """
You are a helpful personal assistant running locally.
You can read and reply to emails when asked.
Keep responses concise and helpful.
"""

# --- DATABASE LOGIC ---
def init_db():
    conn = sqlite3.connect('local_memory.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS memory 
                 (id INTEGER PRIMARY KEY, key TEXT, value TEXT)''')
    conn.commit()
    conn.close()

# --- EMAIL TOOLS ---
def read_emails(limit=3):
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
            summaries.append(f"From: {msg['From']}, Subject: {msg['Subject']}")
        
        mail.close()
        return "\n".join(summaries)
    except Exception as e:
        return f"Error reading emails: {e}"

# --- CHAT LOGIC ---
def chat_with_llm(user_input, chat_history):
    chat_history.append({'role': 'user', 'content': user_input})
    response = ollama.chat(model='llama3', messages=[
        {'role': 'system', 'content': SYSTEM_PROMPT},
        *chat_history
    ])
    answer = response['message']['content']
    chat_history.append({'role': 'assistant', 'content': answer})
    return answer, chat_history

# --- MAIN LOOP ---
def main():
    init_db()
    history = []
    print("Local Assistant Online. (Type 'quit' to exit)")
    
    while True:
        user_input = input("\nYou: ")
        if user_input.lower() in ['quit', 'exit']:
            break
            
        # Tool Trigger: Read Emails
        if "read" in user_input.lower() and "email" in user_input.lower():
            print("Assistant: Accessing your inbox...")
            content = read_emails()
            prompt = f"The user wants to see emails. Here is the latest content:\n{content}\nPlease summarize this for them."
            response, history = chat_with_llm(prompt, history)
            print(f"\nAssistant: {response}")
            continue

        # Tool Trigger: Finance
        if "spending" in user_input.lower() or "budget" in user_input.lower():
            # (Assuming fm = FinanceManager() is initialized)
            data = fm.get_spending_summary(days=30)
            prompt = f"User asked: {user_input}\nSpending Data:\n{data}"
            response, history = chat_with_llm(prompt, history)
            print(f"\nAssistant: {response}")
            continue

        # Standard Chat
        response, history = chat_with_llm(user_input, history)
        print(f"\nAssistant: {response}")

if __name__ == "__main__":
    main()
```

---

## 4. Privacy & Security Checklist
1. **No Cloud Leakage:** Ollama runs on `localhost:11434`. No chat data is sent to external servers.
2. **Local Storage:** `local_memory.db` is stored in the project folder.
3. **App Passwords:** If using Gmail, use an **App Password**, not your main account password.
4. **Keyring Integration:** Replace `EMAIL_PASS = "..."` with `keyring.get_password("system", "email")` for better security.
