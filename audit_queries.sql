-- Audit Queries for Logistics Peterborough Database

-- 1. Check Table Counts
SELECT 'dim_warehouses' as table_name, COUNT(*) as record_count FROM dim_warehouses
UNION ALL
SELECT 'dim_products', COUNT(*) FROM dim_products
UNION ALL
SELECT 'dim_suppliers', COUNT(*) FROM dim_suppliers
UNION ALL
SELECT 'fact_inventory', COUNT(*) FROM fact_inventory
UNION ALL
SELECT 'warehouse_monitoring', COUNT(*) FROM warehouse_monitoring;

-- 2. Identify Anomalies: Negative Quantities
SELECT COUNT(*) as negative_qty_count 
FROM fact_inventory 
WHERE quantity < 0;

-- 3. Identify Anomalies: Invalid Dates (Out of expected range 2024-2025)
SELECT date, COUNT(*) as count
FROM fact_inventory
WHERE date < '2024-01-01' OR date > '2025-06-01'
GROUP BY date;

-- 4. Identify Anomalies: Orphaned Records (Products not in dim_products)
SELECT COUNT(*) as orphan_product_count
FROM fact_inventory f
LEFT JOIN dim_products p ON f.product_id = p.product_id
WHERE p.product_id IS NULL;

-- 5. Seasonality Check: Monthly Transaction Volume
SELECT 
    strftime('%Y-%m', date) as month, 
    COUNT(*) as transaction_count
FROM fact_inventory
WHERE date >= '2024-01-01' AND date <= '2025-06-01'
GROUP BY 1
ORDER BY 1;

-- 6. Trend/Anomaly: Warehouse Capacity Overloads (>100% utilization)
SELECT m.date, w.warehouse_name, m.utilized_pallets, w.capacity_pallets,
       ROUND(CAST(m.utilized_pallets AS REAL) / w.capacity_pallets * 100, 2) as util_pct
FROM warehouse_monitoring m
JOIN dim_warehouses w ON m.warehouse_id = w.warehouse_id
WHERE util_pct > 100
ORDER BY util_pct DESC;
