import sqlite3
import pandas as pd
from logger_util import setup_logger

logger = setup_logger("AuditTool")

def run_audit(db_name, sql_file):
    logger.info(f"Starting audit for {db_name} using {sql_file}")
    conn = sqlite3.connect(db_name)
    with open(sql_file, 'r') as f:
        queries = f.read().split(';')
    
    for query in queries:
        query = query.strip()
        if not query:
            continue
        
        # Extract comment as title if exists
        lines = query.split('\n')
        comment = ""
        for line in lines:
            if line.startswith('--'):
                comment = line.strip('-- ').strip()
                break
        
        logger.info(f"Executing: {comment if comment else query[:50]}...")
        
        try:
            df = pd.read_sql_query(query, conn)
            # Log results to file via logger
            logger.info("\n" + df.to_string(index=False))
        except Exception as e:
            try:
                conn.execute(query)
                conn.commit()
                logger.info("Command executed successfully.")
            except Exception as e2:
                logger.error(f"Error: {e2}")
    
    conn.close()
    logger.info("Audit complete.")

if __name__ == "__main__":
    run_audit("logistics_peterborough.db", "audit_queries.sql")
