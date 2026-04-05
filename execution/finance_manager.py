import os
import sqlite3
import csv
import shutil
import datetime
from pathlib import Path
from dotenv import load_dotenv
from dateutil import parser as date_parser

load_dotenv()

# Try importing ollama for AI categorization
try:
    import ollama
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False

DB_PATH = Path("data/finance.db")
MONEY_DIR = Path(r"C:\Users\themo\OneDrive\Documents\money")
PROCESSED_DIR = MONEY_DIR / "processed"

class FinanceManager:
    def __init__(self):
        self._init_db()
        # Ensure directories exist
        MONEY_DIR.mkdir(parents=True, exist_ok=True)
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    def _init_db(self):
        """Initialize the SQLite database."""
        DB_PATH.parent.mkdir(exist_ok=True, parents=True)
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                amount REAL,
                description TEXT,
                category TEXT,
                source_file TEXT,
                raw_hash TEXT UNIQUE
            )
        ''')
        # Category cache for AI results
        c.execute('''
            CREATE TABLE IF NOT EXISTS category_cache (
                merchant_key TEXT PRIMARY KEY,
                category TEXT,
                is_subscription INTEGER,
                last_updated TEXT
            )
        ''')
        conn.commit()
        conn.close()

    def import_csvs(self):
        """Scans MONEY_DIR for CSVs and imports them."""
        csv_files = list(MONEY_DIR.glob("*.csv"))
        if not csv_files:
            return "No CSV files found in 'money' folder."
        
        count = 0
        for file_path in csv_files:
            try:
                count += self._process_single_csv(file_path)
                # Move to processed
                shutil.move(str(file_path), str(PROCESSED_DIR / file_path.name))
            except Exception as e:
                print(f"Failed to process {file_path.name}: {e}")
        
        return f"Imported {count} new transactions."

    def _process_single_csv(self, file_path):
        """Read a CSV and insert rows."""
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        rows_added = 0
        
        with open(file_path, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            # Normalize headers (strip spaces, lowercase)
            reader.fieldnames = [name.strip().lower() for name in reader.fieldnames]
            
            for row in reader:
                # Attempt to map common columns
                date_raw = row.get('date') or row.get('posting date') or row.get('effective date')
                desc = row.get('description') or row.get('memo') or row.get('payee') or "Unknown"
                amount_str = row.get('amount') or row.get('transaction amount') or "0"
                
                if not date_raw:
                    continue
                
                # Normalize date to ISO format (YYYY-MM-DD)
                date = self._normalize_date(date_raw)
                
                # AI-Powered Categorization (fast with llama3.2:1b)
                category = self._ai_categorize(desc, use_ai=True)
                # Fallback to CSV category if AI returns Uncategorized
                if category == "Uncategorized":
                    csv_cat = row.get('category')
                    if csv_cat and csv_cat.lower() != 'uncategorized':
                        category = csv_cat

                try:
                    amount = float(amount_str.replace('$', '').replace(',', ''))
                except:
                    amount = 0.0

                # Create a simple hash to dedupe: Date + Amount + Desc
                raw_hash = f"{date}|{amount}|{desc}"
                
                try:
                    c.execute('''
                        INSERT INTO transactions (date, amount, description, category, source_file, raw_hash)
                        VALUES (?, ?, ?, ?, ?, ?)
                    ''', (date, amount, desc, category, file_path.name, raw_hash))
                    rows_added += 1
                except sqlite3.IntegrityError:
                    # Duplicate found
                    pass
        
        conn.commit()
        conn.close()
        print(f"Processed {file_path.name}: {rows_added} new entries.")
        return rows_added

    def _normalize_date(self, date_str):
        """Normalize date to ISO format YYYY-MM-DD."""
        try:
            dt = date_parser.parse(date_str)
            return dt.strftime('%Y-%m-%d')
        except:
            return date_str
    
    def _ai_categorize(self, description, use_ai=False):
        """Use Ollama AI to categorize transactions intelligently.
        
        Args:
            use_ai: If False, skip AI and use keywords (much faster for bulk imports)
        """
        # Skip AI if disabled (for speed)
        if not use_ai:
            return self._categorize_transaction_keywords(description)
        
        # Check cache first
        merchant_key = description.lower().strip()[:50]  # Use first 50 chars as key
        
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('SELECT category FROM category_cache WHERE merchant_key = ?', (merchant_key,))
        cached = c.fetchone()
        conn.close()
        
        if cached:
            return cached[0]
        
        # If Ollama unavailable, fall back to keyword rules
        if not OLLAMA_AVAILABLE:
            return self._categorize_transaction_keywords(description)
        
        # Ask AI
        try:
            prompt = f"""Categorize this transaction in ONE word or short phrase:

Transaction: "{description}"

Valid categories:
- Food & Drink
- Groceries
- Transportation
- Shopping
- Utilities
- Rent/Mortgage
- Entertainment
- Health
- Transfer
- Income
- Subscription: [category] (if recurring service)
- Uncategorized

Return ONLY the category name, nothing else."""
            
            response = ollama.chat(
                model=os.getenv('OLLAMA_MODEL', 'deepseek-r1'),
                messages=[{'role': 'user', 'content': prompt}]
            )
            
            category = response['message']['content'].strip()
            
            # Show AI decision (avoid Unicode for Windows console)
            print(f"[AI] '{description[:40]}...' -> {category}")
            
            # Cache the result
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            is_sub = 1 if 'subscription' in category.lower() else 0
            c.execute('''
                INSERT OR REPLACE INTO category_cache (merchant_key, category, is_subscription, last_updated)
                VALUES (?, ?, ?, ?)
            ''', (merchant_key, category, is_sub, datetime.datetime.now().isoformat()))
            conn.commit()
            conn.close()
            
            return category
            
        except Exception as e:
            print(f"AI categorization failed: {e}")
            return self._categorize_transaction_keywords(description)
    
    def _categorize_transaction_keywords(self, description):
        """Fallback keyword matching for categories."""
        description = description.lower()
        
        rules = {
            'Food & Drink': ['coffee', 'starbucks', 'mcdonalds', 'burger', 'subway', 'restaurant', 'cafe', 'bar', 'diner', 'pizza', 'taco', 'chipotle', 'uber eats', 'doordash', 'grubhub'],
            'Groceries': ['grocery', 'market', 'whole foods', 'trader joe', 'safeway', 'kroger', 'walmart', 'target', 'costco', 'wegmans'],
            'Transportation': ['uber', 'lyft', 'taxi', 'gas', 'shell', 'bp', 'chevron', 'exxon', 'mobil', 'parking', 'metro', 'train', 'bus', 'subway'],
            'Shopping': ['amazon', 'ebay', 'best buy', 'apple', 'clothing', 'shoes', 'mall', 'store', 'shop'],
            'Utilities': ['electric', 'water', 'gas', 'internet', 'comcast', 'verizon', 'att', 't-mobile', 'phone', 'bill'],
            'Rent/Mortgage': ['rent', 'mortgage', 'lease', 'apartment', 'housing'],
            'Entertainment': ['netflix', 'hulu', 'disney', 'spotify', 'movie', 'cinema', 'theater', 'ticket', 'game', 'steam', 'xbox', 'playstation'],
            'Health': ['doctor', 'dental', 'pharmacy', 'cvs', 'walgreens', 'hospital', 'gym', 'fitness', 'yoga'],
            'Transfer': ['transfer', 'payment', 'credit card', 'deposit', 'withdrawal', 'zelle', 'venmo'],
            'Income': ['payroll', 'salary', 'deposit', 'refund', 'interest'],
        }
        
        for category, keywords in rules.items():
            if any(keyword in description for keyword in keywords):
                return category
        
        return "Uncategorized"
                


    def get_spending_data(self):
        """Return raw data for the dashboard."""
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute('SELECT * FROM transactions ORDER BY date DESC')
        rows = [dict(row) for row in c.fetchall()]
        conn.close()
        return rows

    def get_category_summary(self):
        """Return category totals."""
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('''
            SELECT category, SUM(amount) as total 
            FROM transactions 
            GROUP BY category 
            ORDER BY total ASC
        ''')
        # Note: If amount is negative (expenses), ASC puts big spenders at top
        rows = c.fetchall()
        # Convert to list of dicts
        # Usually expenses are negative in bank CSVs. Let's flip for visualization if needed.
        # Logic: If most numbers are negative, flip them. If mixed, keep as is.
        
        data = {}
        for cat, total in rows:
            data[cat] = total
        conn.close()
        return data

    def get_spending_summary(self, days=30):
        """Text summary for CLI/Bot."""
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        start_date = (datetime.date.today() - datetime.timedelta(days=days)).isoformat()
        c.execute('''
            SELECT category, SUM(amount) 
            FROM transactions 
            WHERE date >= ? 
            GROUP BY category
            ORDER BY SUM(amount) DESC
        ''', (start_date,))
        rows = c.fetchall()
        conn.close()
        
        if not rows:
            return "No transactions found in the last {} days.".format(days)
            
        summary = "Spending (Last {} days):\n".format(days)
        for cat, total in rows:
            summary += f"- {cat}: ${total:.2f}\n"
        return summary

    def get_recent_transactions(self, limit=5):
        """Text list for CLI/Bot."""
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('SELECT date, description, amount FROM transactions ORDER BY date DESC LIMIT ?', (limit,))
        rows = c.fetchall()
        conn.close()
        
        if not rows:
            return "No transactions found."
            
        return "\n".join([f"{r[0]}: {r[1]} (${r[2]:.2f})" for r in rows])

if __name__ == "__main__":
    fm = FinanceManager()
    print(fm.import_csvs())
