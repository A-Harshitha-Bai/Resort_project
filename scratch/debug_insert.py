import mysql.connector
from db import get_db_connection

def test_insert():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        with open('database/sample_data.sql', 'r') as f:
            content = f.read()
            statements = content.split(';')
            for i, stmt in enumerate(statements):
                stmt = stmt.strip()
                if not stmt:
                    continue
                try:
                    cursor.execute(stmt)
                    print(f"Statement {i+1} success")
                except Exception as e:
                    print(f"Statement {i+1} FAILED: {e}")
                    print(f"Content: {stmt[:100]}...")
        
        conn.commit()
        cursor.execute("SELECT count(*) FROM resorts")
        print(f"Final resort count: {cursor.fetchone()[0]}")
        conn.close()
    except Exception as e:
        print(f"Global error: {e}")

if __name__ == "__main__":
    test_insert()
