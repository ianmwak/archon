import os
import google.generativeai as genai
from dotenv import load_dotenv
from execution.finance_manager import FinanceManager

load_dotenv()

class AIHandler:
    def __init__(self):
        self.api_key = os.getenv('GEMINI_API_KEY')
        if not self.api_key:
            print("Warning: GEMINI_API_KEY not found. AI features will not work.")
            self.model = None
        else:
            genai.configure(api_key=self.api_key)
            self.model = genai.GenerativeModel('gemini-1.5-flash')
        
        self.finance_manager = FinanceManager()

    def handle_query(self, user_query):
        """
        Process a user query and determine if it needs financial data.
        For now, we use a simple prompt engineering approach.
        """
        if not self.model:
            return "AI is not configured (missing API Key)."

        # 1. Ask AI to classify intent and generate a SQL-like summary request
        # We give it the schema of our simple wrapper functions
        system_prompt = """
        You are a helpful financial assistant. You have access to the user's spending data.
        
        The user asks: "{query}"

        Tools available:
        - get_spending_summary(days=30): Returns text summary of spending by category.
        - get_recent_transactions(limit=5): Returns recent transactions.
        
        If the user asks about spending summaries, budgets, or categories, output exactly: CALL: get_spending_summary(days=X)
        If the user asks about recent activity, lists, or specific transactions, output exactly: CALL: get_recent_transactions(limit=X)
        If the user is just chatting or the query is unrelated to finance, just answer normally.
        """.format(query=user_query)

        try:
            response = self.model.generate_content(system_prompt)
            text = response.text.strip()
            
            # 2. Execute tool if called
            if text.startswith("CALL: get_spending_summary"):
                # Extract days (naive parsing for now)
                days = 30
                if "days=" in text:
                    try:
                        days = int(text.split("days=")[1].split(")")[0])
                    except:
                        pass
                data = self.finance_manager.get_spending_summary(days=days)
                
                # 3. Final Answer
                final_prompt = f"User asked: {user_query}\nData:\n{data}\n\nProvide a natural answer."
                final_resp = self.model.generate_content(final_prompt)
                return final_resp.text

            elif text.startswith("CALL: get_recent_transactions"):
                limit = 5
                if "limit=" in text:
                    try:
                        limit = int(text.split("limit=")[1].split(")")[0])
                    except:
                        pass
                data = self.finance_manager.get_recent_transactions(limit=limit)
                
                final_prompt = f"User asked: {user_query}\nData:\n{data}\n\nProvide a natural answer."
                final_resp = self.model.generate_content(final_prompt)
                return final_resp.text
            
            else:
                return text

        except Exception as e:
            return f"Error processing with AI: {e}"

if __name__ == "__main__":
    # Test
    ai = AIHandler()
    print(ai.handle_query("How much did I spend recently?"))
