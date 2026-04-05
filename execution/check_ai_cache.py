import sqlite3

conn = sqlite3.connect('data/finance.db')
c = conn.cursor()

print("=" * 90)
print("AI CATEGORIZATION CACHE - Showing AI's Decisions")
print("=" * 90)

c.execute('SELECT merchant_key, category, is_subscription, last_updated FROM category_cache ORDER BY last_updated DESC LIMIT 15')
rows = c.fetchall()

if rows:
    print(f"{'Transaction Description':<50} | {'Category':<25} | {'Sub':<5} | {'Last Updated'}")
    print("-" * 90)
    for row in rows:
        merchant = row[0][:47] + "..." if len(row[0]) > 50 else row[0]
        is_sub = "Yes" if row[2] else "No"
        timestamp = row[3][:19] if row[3] else "N/A"
        print(f"{merchant:<50} | {row[1]:<25} | {is_sub:<5} | {timestamp}")
else:
    print("\n[!] No AI categorizations found yet!")
    print("    The cache will populate when you import new CSV files.")

print("\n")
print("RECENT TRANSACTIONS - Checking if AI categories are applied")
print("=" * 90)

c.execute('SELECT date, description, category FROM transactions ORDER BY date DESC LIMIT 10')
txs = c.fetchall()

if txs:
    print(f"{'Date':<12} | {'Description':<45} | {'Category'}")
    print("-" * 90)
    for tx in txs:
        desc = tx[1][:42] + "..." if len(tx[1]) > 45 else tx[1]
        print(f"{tx[0]:<12} | {desc:<45} | {tx[2]}")
else:
    print("\n[!] No transactions found!")

conn.close()

print("\n" + "=" * 90)
print("[TIP] If cache is empty, import new CSVs to see AI in action!")
print("      Place CSV files in: C:\\Users\\themo\\OneDrive\\Documents\\money\\")
print("      Then refresh the dashboard or run: python execution/finance_manager.py")
print("=" * 90)
