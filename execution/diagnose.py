import imaplib
import os
from dotenv import load_dotenv

# Load the credentials from your .env file
load_dotenv('/home/themo/hexo/local_assistant/.env')
user = os.getenv("EMAIL_USER")
password = os.getenv("EMAIL_PASS")

print(f"Attempting to log in as: {user}")

try:
    # Connect to Gmail's IMAP server
    mail = imaplib.IMAP4_SSL("imap.gmail.com")
    mail.login(user, password)
    print("\nSUCCESS: Connection and login worked perfectly!")
    mail.logout()
except Exception as e:
    print("\nFAILED: Here is the exact reason:")
    print(e)
