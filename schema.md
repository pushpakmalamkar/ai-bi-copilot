
# Database schema (SQLite)

## orders  (one row per customer order)

- order_id (INTEGER): unique order id
- order_date (TEXT): date as 'YYYY-MM-DD'. Use substr(order_date,1,7) to get month 'YYYY-MM'
- region (TEXT): one of North, South, East, West
- channel (TEXT): marketing channel. One of Organic, Paid Search, Email, Social
- product_id (TEXT): joins to products.product_id
- customer_type (TEXT): New or Returning
- units (INTEGER): units in the order
- revenue_inr (INTEGER): revenue in Indian rupees. 1 lakh = 100000
- NOTE: orders has NO category column. Join products to get category.

## products  (one row per product)

- product_id (TEXT): primary key
- product_name (TEXT)
- category (TEXT): Electronics, Fashion or Home
- unit_price_inr (INTEGER)

## marketing_spend  (monthly spend per channel)

- month (TEXT): 'YYYY-MM'
- channel (TEXT): Paid Search, Social or Email (Organic has no spend)
- spend_inr (INTEGER)

## stock_status  (daily stock per region and category)

- date (TEXT): 'YYYY-MM-DD'
- region (TEXT): North, South, East, West
- category (TEXT): Electronics, Fashion, Home
- stock_units (INTEGER)
- stockout_flag (INTEGER): 1 means out of stock that day, 0 means in stock

## Join hints

- orders.product_id = products.product_id
- marketing_spend.month = substr(orders.order_date,1,7) AND marketing_spend.channel = orders.channel
- stock_status joins on date, region, category (category comes from products)

## Data range

- Orders from 2024-10-01 to 2026-09-30. "Latest month" = 2026-09.
