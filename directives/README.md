# Local Personal Assistant

A private, local AI assistant that can manage your emails and run offline using Ollama.

## Features
- **Local AI:** Uses Llama 3 (or other models) via Ollama.
- **Privacy:** Data stays on your machine.
- **Email:** Read summaries of your latest emails and send new ones.
- **Memory:** Local SQLite database for persistence.

## Prerequisites
1.  **Ollama:** Install from [ollama.com](https://ollama.com).
2.  **Pull Model:** Run `ollama pull llama3` (or your preferred model).

## Setup
1.  **Install Dependencies:**
    ```bash
    pip install -r requirements.txt
    ```
2.  **Configuration:**
    - Rename `.env.example` to `.env`.
    - Open `.env` and add your email credentials.
    - **Gmail Users:** You MUST use an [App Password](https://myaccount.google.com/apppasswords), not your regular login password.

## Running
Run the assistant script:
```bash
python assistant.py
```

## Commands
- **Chat:** Just type anything to chat with the LLM.
- **Read Emails:** Type "read email" or "check email".
- **Send Emails:** Type "send email" and follow the prompts.
