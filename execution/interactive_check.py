import imaplib
import getpass

user = "ianmwak@gmail.com"
print(f"Testing login for: {user}")
print("Please copy and paste your 16-character App Password below:")

# Securely ask for password (it won't show on screen as you type)
password = getpass.getpass("App Password: ").strip().replace(" ", "")

try:
    print("\nConnecting to Gmail...")
    mail = imaplib.IMAP4_SSL("imap.gmail.com")
    mail.login(user, password)
    print("\n✅ SUCCESS! That password works perfectly.")
    mail.logout()
except Exception as e:
    print("\n❌ FAILED. Google rejected that password.")
    print(f"Error: {e}")
