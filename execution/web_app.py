from flask import Flask, render_template, request, jsonify
try:
    from execution.finance_manager import FinanceManager
    from execution.assistant_engine import AssistantEngine
except ImportError:
    from finance_manager import FinanceManager
    from assistant_engine import AssistantEngine

app = Flask(__name__)
fm = FinanceManager()
try:
    assistant = AssistantEngine()
except Exception as e:
    print(f"Failed to init Assistant Engine: {e}")
    assistant = None

WEB_HISTORY = []

@app.route("/")
def index():
    fm.import_csvs()
    all_txs = fm.get_spending_data()
    category_summary = fm.get_category_summary()
    
    return render_template(
        "index.html", 
        recent_txs=all_txs[:10],
        all_txs=all_txs,
        total_transactions=len(all_txs),
        category_data=category_summary
    )

@app.route("/api/chat", methods=['POST'])
def chat_api():
    if not assistant:
        web_history_context = []
    else:
        # Pass minimal context or manage history here if needed
        # For now, we rely on the assistant engine's internal state or just one-off queries
        pass
    
    data = request.json
    user_input = data.get('message', '')
    
    if not assistant:
         return jsonify({"response": "Assistant Engine not initialized."})

    response, _ = assistant.chat(user_input, WEB_HISTORY)
    
    # Update simple history for context in this session
    WEB_HISTORY.append({"role": "user", "parts": [user_input]})
    WEB_HISTORY.append({"role": "model", "parts": [response]})
    
    return jsonify({"response": response})

if __name__ == "__main__":
    # Host='0.0.0.0' allows access from other devices on the network
    app.run(host='0.0.0.0', port=5000, debug=True)
