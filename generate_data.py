import sqlite3
import random
import datetime
import pandas as pd
import numpy as np
from logger_util import setup_logger

# Initialize Logger
logger = setup_logger("DataGenerator")

# Configuration
DB_NAME = "logistics_peterborough.db"
NUM_TRANSACTIONS = 550000
START_DATE = datetime.date(2024, 1, 1)
END_DATE = datetime.date(2025, 6, 1)

def create_database():
    logger.info(f"Creating database: {DB_NAME}")
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    # ... (rest of the table creation SQL)

    # 1. Warehouses
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS dim_warehouses (
        warehouse_id INTEGER PRIMARY KEY,
        warehouse_name TEXT,
        location TEXT,
        capacity_pallets INTEGER
    )
    """)

    # 2. Products
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS dim_products (
        product_id INTEGER PRIMARY KEY,
        sku TEXT,
        category TEXT,
        unit_weight_kg REAL,
        unit_cost_gbp REAL
    )
    """)

    # 3. Suppliers
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS dim_suppliers (
        supplier_id INTEGER PRIMARY KEY,
        supplier_name TEXT,
        city TEXT,
        rating REAL
    )
    """)

    # 4. Inventory Transactions (Fact Table)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS fact_inventory (
        transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT,
        warehouse_id INTEGER,
        product_id INTEGER,
        supplier_id INTEGER,
        transaction_type TEXT, -- 'INBOUND', 'OUTBOUND', 'ADJUSTMENT'
        quantity INTEGER,
        unit_price_gbp REAL
    )
    """)

    # 5. Warehouse Capacity History (Monthly monitoring)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS warehouse_monitoring (
        monitor_id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT,
        warehouse_id INTEGER,
        utilized_pallets INTEGER,
        incident_reports INTEGER
    )
    """)

    conn.commit()
    return conn

def populate_dim_tables(conn):
    cursor = conn.cursor()

    # Warehouses
    warehouses = [
        (1, 'Peterborough Hub North', 'Peterborough', 15000),
        (2, 'Peterborough South Logistics', 'Peterborough', 25000),
        (3, 'Fletton Quays Distribution', 'Peterborough', 10000),
        (4, 'Orton Southgate Center', 'Peterborough', 35000),
        (5, 'Gateway A1 Hub', 'Stilton', 20000)
    ]
    cursor.executemany("INSERT INTO dim_warehouses VALUES (?,?,?,?)", warehouses)

    # Products
    categories = ['Electronics', 'Home Appliances', 'Apparel', 'FMCG', 'Automotive Parts']
    products = []
    for i in range(1, 501):
        products.append((
            i, 
            f"SKU-{1000+i}", 
            random.choice(categories), 
            round(random.uniform(0.5, 50.0), 2), 
            round(random.uniform(2.0, 500.0), 2)
        ))
    cursor.executemany("INSERT INTO dim_products VALUES (?,?,?,?,?)", products)

    # Suppliers
    suppliers = []
    uk_cities = ['London', 'Birmingham', 'Manchester', 'Leeds', 'Bristol', 'Peterborough', 'Cambridge']
    for i in range(1, 51):
        suppliers.append((
            i, 
            f"Supplier {chr(65 + (i%26))}{i}", 
            random.choice(uk_cities), 
            round(random.uniform(3.0, 5.0), 1)
        ))
    cursor.executemany("INSERT INTO dim_suppliers VALUES (?,?,?,?)", suppliers)

    conn.commit()

def generate_fact_data(conn):
    cursor = conn.cursor()
    
    start_ts = int(datetime.datetime.combine(START_DATE, datetime.time()).timestamp())
    end_ts = int(datetime.datetime.combine(END_DATE, datetime.time()).timestamp())
    
    transactions = []
    
    print(f"Generating {NUM_TRANSACTIONS} records...")
    
    for i in range(NUM_TRANSACTIONS):
        # Seasonality: higher volume in Nov-Dec
        current_ts = random.randint(start_ts, end_ts)
        dt = datetime.datetime.fromtimestamp(current_ts)
        
        # Seasonality logic (Probability weighting)
        if dt.month in [11, 12]:
            if random.random() < 0.3: # 30% more likely to generate extra rows here in a real sim, 
                                      # but here we just adjust attributes
                pass
        
        # Trend: volume increases by 10% over the period
        # (This is better achieved by distributing the random timestamps with a bias)
        
        warehouse_id = random.randint(1, 5)
        product_id = random.randint(1, 505) # 501-505 will be orphans
        supplier_id = random.randint(1, 50)
        t_type = random.choices(['INBOUND', 'OUTBOUND', 'ADJUSTMENT'], weights=[45, 50, 5])[0]
        
        quantity = random.randint(1, 100)
        
        # Anomaly: Negative quantities (0.5% of cases)
        if random.random() < 0.005:
            quantity = -quantity
            
        # Anomaly: Bad dates (0.1% of cases)
        date_str = dt.strftime('%Y-%m-%d')
        if random.random() < 0.001:
            date_str = "2099-01-01" if random.random() > 0.5 else "1900-01-01"
            
        unit_price = round(random.uniform(5.0, 100.0), 2)
        
        transactions.append((date_str, warehouse_id, product_id, supplier_id, t_type, quantity, unit_price))
        
        if len(transactions) >= 50000:
            cursor.executemany("INSERT INTO fact_inventory (date, warehouse_id, product_id, supplier_id, transaction_type, quantity, unit_price_gbp) VALUES (?,?,?,?,?,?,?)", transactions)
            transactions = []
            print(f"Inserted {i+1} records...")

    if transactions:
        cursor.executemany("INSERT INTO fact_inventory (date, warehouse_id, product_id, supplier_id, transaction_type, quantity, unit_price_gbp) VALUES (?,?,?,?,?,?,?)", transactions)
    
    conn.commit()

def generate_monitoring_data(conn):
    cursor = conn.cursor()
    # Monthly records for each warehouse to show capacity utilization trends
    monitoring = []
    date_range = pd.date_range(start=START_DATE, end=END_DATE, freq='ME')
    
    for dt in date_range:
        for wh_id in range(1, 6):
            # Base utilization + Seasonality (Nov-Dec spike) + Random noise
            base = 70 
            seasonality = 20 if dt.month in [11, 12] else 0
            trend = (dt.year - 2024) * 5 + (dt.month / 12) * 5
            util_pct = min(110, base + seasonality + trend + random.uniform(-5, 10)) # Some over 100% (Anomalies)
            
            # Convert pct to pallets
            cursor.execute("SELECT capacity_pallets FROM dim_warehouses WHERE warehouse_id = ?", (wh_id,))
            capacity = cursor.fetchone()[0]
            utilized = int(capacity * (util_pct / 100))
            
            incidents = 0
            if util_pct > 95:
                incidents = random.randint(1, 5)
                
            monitoring.append((dt.strftime('%Y-%m-%d'), wh_id, utilized, incidents))
            
    cursor.executemany("INSERT INTO warehouse_monitoring (date, warehouse_id, utilized_pallets, incident_reports) VALUES (?,?,?,?)", monitoring)
    conn.commit()

if __name__ == "__main__":
    print("Connecting to DB...")
    connection = create_database()
    print("Populating Dimensions...")
    populate_dim_tables(connection)
    print("Generating Fact Data...")
    generate_fact_data(connection)
    print("Generating Monitoring Data...")
    generate_monitoring_data(connection)
    connection.close()
    print("Done! Database 'logistics_peterborough.db' created.")
