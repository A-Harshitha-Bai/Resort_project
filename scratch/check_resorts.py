from db import get_db_connection

def check_resorts():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    print("--- RESORTS ---")
    cursor.execute("SELECT id, name FROM resorts LIMIT 5")
    for row in cursor.fetchall():
        print(row)
        
    conn.close()

if __name__ == "__main__":
    check_resorts()
