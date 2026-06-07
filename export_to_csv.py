import sqlite3
import pandas as pd
import os

def export_all_to_csv(db_path, output_dir):
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Отримуємо список усіх таблиць
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
    tables = cursor.fetchall()
    
    print(f"Початок експорту {len(tables)} таблиць у папку '{output_dir}'...")
    
    for table_name in tables:
        name = table_name[0]
        print(f"Експорт таблиці: {name}...")
        df = pd.read_sql_query(f"SELECT * FROM {name}", conn)
        df.to_csv(os.path.join(output_dir, f"{name}.csv"), index=False, encoding='utf-8')
    
    conn.close()
    print("Експорт завершено успішно.")

if __name__ == "__main__":
    export_all_to_csv("logistics_peterborough.db", "Final_Export")
