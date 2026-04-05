
import os
import sqlite3
import datetime
import logging
from pathlib import Path
from typing import List, Dict, Any

# --- Embedded Constants ---
PROJECT_ROOT = r"c:\Users\themo\OneDrive\Documents\anti_projects"
DB_PATH = os.path.join(PROJECT_ROOT, "data", "finance.db")
MONEY_DIR = r"C:\Users\themo\OneDrive\Documents\money"

class Tools:
    def __init__(self):
        pass

    def _get_db_connection(self):
        try:
            conn = sqlite3.connect(DB_PATH)
            conn.row_factory = sqlite3.Row
            return conn
        except sqlite3.Error as e:
            logging.error(f"Database error: {e}")
            return None

    def get_spending_summary(self, days: int = 30) -> str:
        """
        Get a text summary of spending for the last N days.
        """
        conn = self._get_db_connection()
        if not conn:
            return "Error: Could not connect to finance database."
            
        try:
            start_date = (datetime.date.today() - datetime.timedelta(days=days)).isoformat()
            cursor = conn.cursor()
            cursor.execute('''
                SELECT category, SUM(amount) as total
                FROM transactions 
                WHERE date >= ? 
                GROUP BY category
                ORDER BY SUM(amount) DESC
            ''', (start_date,))
            rows = cursor.fetchall()
            
            if not rows:
                return f"No transactions found in the last {days} days."
                
            summary = f"**Spending (Last {days} days):**\n"
            for row in rows:
                category = row['category']
                total = row['total']
                summary += f"- {category}: ${total:.2f}\n"
            return summary
        except Exception as e:
            return f"Error querying database: {e}"
        finally:
            conn.close()

    def get_recent_transactions(self, limit: int = 5) -> str:
        """
        Get a list of the most recent transactions.
        """
        conn = self._get_db_connection()
        if not conn:
            return "Error: Could not connect to finance database."
            
        try:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT date, description, amount, category 
                FROM transactions 
                ORDER BY date DESC 
                LIMIT ?
            ''', (limit,))
            rows = cursor.fetchall()
            
            if not rows:
                return "No recent transactions found."
            
            output = "**Recent Transactions:**\n"
            for row in rows:
                # Detect if expense (usually positive in this DB schema based on usage)
                # Adjust sign logic if needed. Assuming stored as simple numbers.
                output += f"- **{row['date']}**: {row['description']} (${row['amount']:.2f}) [{row['category']}]\n"
            return output
        except Exception as e:
            return f"Error querying recent transactions: {e}"
        finally:
            conn.close()

    def import_csvs(self) -> str:
        """
        Trigger an import of new CSV files.
        (Note: Since this is purely standalone, we can't easily reuse the full complex logic 
        of the original finance_manager without copying 300+ lines. 
        For now, we'll return a message guiding the user to run the batch script or python script directly.)
        """
        return "To import new CSVs, please run the full `finance_manager.py` script from your terminal. This tool currently only supports reading data."
