"""Quick test of AI categorization speed with llama3.2:1b"""
import time
from execution.finance_manager import FinanceManager

fm = FinanceManager()

test_transactions = [
    "NETFLIX.COM PURCHASE",
    "SPOTIFY USA MONTHLY",
    "TARGET DEBIT CARD PURCHASE",
    "CHIPOTLE MEXICAN GRILL",
    "AMZN MKTP US*2A8BK1234",
]

print("Testing AI Categorization Speed with llama3.2:1b")
print("=" * 60)

total_time = 0
for desc in test_transactions:
    start = time.time()
    category = fm._ai_categorize(desc, use_ai=True)
    elapsed = time.time() - start
    total_time += elapsed
    print(f"{desc[:40]:40} -> {category:25} ({elapsed:.2f}s)")

avg_time = total_time / len(test_transactions)
print("=" * 60)
print(f"Average: {avg_time:.2f}s per transaction")
print(f"For 1650 txs: ~{(avg_time * 1650 / 60):.1f} minutes")
