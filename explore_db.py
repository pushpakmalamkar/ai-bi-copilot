import sqlite3
import pandas as pd

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 20)

con = sqlite3.connect("file:p5_bi_copilot.db?mode=ro", uri=True)

def q(sql):
    return pd.read_sql(sql, con)

# 1. Tables ani columns
for t in ["orders", "products", "marketing_spend", "stock_status"]:
    print(f"\n===== {t} =====")
    print(q(f"PRAGMA table_info({t})")[["name", "type"]].to_string(index=False))
    print(q(f"SELECT COUNT(*) AS rows FROM {t}").to_string(index=False))
    print(q(f"SELECT * FROM {t} LIMIT 3").to_string(index=False))

# 2. Distinct values (LLM la he mahit pahije)
print("\n===== Distinct values =====")
print("Regions :", q("SELECT DISTINCT region FROM orders")["region"].tolist())
print("Channels:", q("SELECT DISTINCT channel FROM orders")["channel"].tolist())
print("Customer:", q("SELECT DISTINCT customer_type FROM orders")["customer_type"].tolist())
print("Category:", q("SELECT DISTINCT category FROM products")["category"].tolist())

# 3. Date range
print("\n===== Date range =====")
print(q("SELECT MIN(order_date) AS first, MAX(order_date) AS last FROM orders").to_string(index=False))

# 4. Monthly revenue (guide che Step 1 query)
print("\n===== Monthly revenue (last 6 months) =====")
print(q("""
    SELECT substr(order_date,1,7) AS month,
           ROUND(SUM(revenue_inr)/100000.0,1) AS revenue_lakh,
           COUNT(*) AS orders
    FROM orders
    WHERE order_date >= '2026-04-01'
    GROUP BY month ORDER BY month
""").to_string(index=False))