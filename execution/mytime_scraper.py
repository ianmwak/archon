
import os
import json
import logging
import time
import datetime
import re
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

OUTPUT_FILE = ".tmp/schedule.json"
MYTIME_URL = "https://mytime.target.com/"  # Verify this is the correct entry point

def parse_schedule_from_page(page):
    """
    Attempts to parse schedule from the rendered page.
    This logic depends heavily on the actual DOM structure.
    For now, we'll look for common patterns or dump text.
    """
    logger.info("Parsing page content...")
    
    # Example heuristic: Look for elements with date-like text
    # This is a placeholder. You (the user) may need to inspect the page
    # and update these selectors.
    
    # extracting all text to find patterns like "Mon 1/23 9:00 AM - 5:00 PM"
    body_text = page.inner_text("body")
    
    # Regex for shifts: e.g., "Mon 01/23 09:00 AM - 05:00 PM" or similar
    # Adjust regex based on actual MyTime format
    shift_pattern = re.compile(r'(\w{3}\s+\d{1,2}/\d{1,2})\s+(\d{1,2}:\d{2}\s?[AP]M)\s*-\s*(\d{1,2}:\d{2}\s?[AP]M)', re.IGNORECASE)
    
    shifts = []
    
    # Simple line-by-line scan (primitive but generic)
    for line in body_text.split('\n'):
        match = shift_pattern.search(line)
        if match:
            date_str, start_time, end_time = match.groups()
            shifts.append({
                "raw_date": date_str,
                "start_time": start_time,
                "end_time": end_time,
                "summary": "Target Work Shift",
                "location": "Target"
            })
            
    # If generic parsing fails, try to return mock data if enabled for testing
    if not shifts and os.getenv("USE_MOCK_IF_EMPTY", "false").lower() == "true":
        logger.warning("No shifts found using regex. Returning mock data.")
        return [
            {"start": "2026-01-23T09:00:00", "end": "2026-01-23T17:00:00", "summary": "Target Work Shift", "location": "Mock Store"},
            {"start": "2026-01-24T14:00:00", "end": "2026-01-24T22:00:00", "summary": "Target Work Shift", "location": "Mock Store"}
        ]

    # Convert to standard format
    # Assuming current year for date parsing
    current_year = datetime.datetime.now().year
    formatted_shifts = []
    
    for s in shifts:
        try:
            # Parse date: "Mon 1/23" -> datetime
            # Note: This is fragile without knowing exact format
            dt_str = f"{s['raw_date']} {current_year} {s['start_time']}"
            start_dt = datetime.datetime.strptime(dt_str, "%a %m/%d %Y %I:%M %p")
            
            end_dt_str = f"{s['raw_date']} {current_year} {s['end_time']}"
            end_dt = datetime.datetime.strptime(end_dt_str, "%a %m/%d %Y %I:%M %p")
            
            # Handle overnight shifts (end time < start time)
            if end_dt < start_dt:
                end_dt += datetime.timedelta(days=1)
                
            formatted_shifts.append({
                "start": start_dt.isoformat(),
                "end": end_dt.isoformat(),
                "summary": s["summary"],
                "location": s["location"]
            })
        except Exception as e:
            logger.warning(f"Failed to parse date string '{dt_str}': {e}")
            
    return formatted_shifts

def fetch_schedule_playwright():
    username = os.getenv("TARGET_USER")
    password = os.getenv("TARGET_PASS")
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False) # Headless=False so user can see/interact
        context = browser.new_context()
        page = context.new_page()
        
        logger.info(f"Navigating to {MYTIME_URL}...")
        page.goto(MYTIME_URL)
        
        # Try to handle login automatically
        try:
            # Specific Target selectors identified from HTML
            if page.is_visible("#loginID"):
                logger.info("Target Login page detected. Filling credentials...")
                if username:
                    page.fill("#loginID", username)
                if password:
                    page.fill("#password", password)
                
                # Click login if filled
                if username and password:
                    logger.info("Clicking Login button...")
                    page.click("#submit-button")
            
            # Check for generic login if specific failed (fallback)
            elif page.is_visible("input[type='text']") or page.is_visible("input[type='email']"):
                logger.info("Generic login page detected. Attempting to fill...")
                if username:
                    page.fill("input[name*='user'], input[name*='id'], input[type='text'], input[type='email']", username)
                if password:
                    page.fill("input[type='password']", password)
                
        except Exception as e:
            logger.warning(f"Auto-login attempt failed: {e}")

        logger.info("Please manually log in (MFA) and NAVIGATE TO THE 'SCHEDULE' OR 'CALENDAR' PAGE.")
        logger.info("Once the schedule is visible on screen, press Enter in this terminal.")
        
        # Taking a screenshot for debug
        page.screenshot(path=".tmp/debug_schedule_page.png")
        logger.info("Screenshot saved to .tmp/debug_schedule_page.png")
        
        # Save HTML for analysis
        with open(".tmp/latest_scrape.html", "w", encoding="utf-8") as f:
            f.write(page.content())
        logger.info("HTML content saved to .tmp/latest_scrape.html")

        schedule = parse_schedule_from_page(page)
        
        input("Press Enter to close the browser...")
        browser.close()
        return schedule

def main():
    try:
        schedule = fetch_schedule_playwright()
        
        # Ensure output dir exists
        os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
        
        with open(OUTPUT_FILE, "w") as f:
            json.dump(schedule, f, indent=2)
            
        logger.info(f"Schedule successfully saved to {OUTPUT_FILE}")
        print(f"Schedule content: {json.dumps(schedule, indent=2)}")
        
    except Exception as e:
        logger.error(f"Failed to fetch schedule: {e}")
        raise

if __name__ == "__main__":
    main()
