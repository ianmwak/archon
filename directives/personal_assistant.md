# Personal Assistant Directive

**Goal**: Automate daily personal admin tasks: retrieve work schedule, sync multiple calendars, and organize inboxes for multiple accounts.

**Inputs**:
- Target MyTime Credentials (store in `.env` as `TARGET_USER`, `TARGET_PASS`)
- Google OAuth Credentials (`credentials.json`)
- Account Configuration (`execution/config.json`) defining accounts (e.g., "personal", "work")

**Tools**:
1.  `execution/mytime_scraper.py`: Fetches schedule.
2.  `execution/gmail_calendar_manager.py`: Handles Google APIs for multiple accounts.

**Workflow**:

1.  **Fetch Schedule**
    - Run `python execution/mytime_scraper.py`
    - Output: JSON list of shifts in `.tmp/schedule.json`

2.  **Update Calendars (MyTime)**
    - For each account configured to receive work schedule:
        - Run `python execution/gmail_calendar_manager.py --action update_schedule --account [NAME] --source .tmp/schedule.json`

3.  **Sync Calendars (Inter-Account)**
    - Run `python execution/gmail_calendar_manager.py --action sync_calendars`
    - Logic:
        - Read config to see which accounts sync to which.
        - Copy "Busy" blocks or full events based on privacy settings.

4.  **Organize Inboxes**
    - For each account:
        - Run `python execution/gmail_calendar_manager.py --action organize_inbox --account [NAME]`
        - Logic: Apply rules specific to that account (e.g., Work receipts vs Personal receipts).

**Outputs**:
- Log of actions taken (`.tmp/assistant_log.txt`)
- Synced Calendars.
- Organized Inboxes.

**Edge Cases**:
- Auth: If `token_[NAME].json` is missing/invalid, prompt user to auth specifically for that account.
