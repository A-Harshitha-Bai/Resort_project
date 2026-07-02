from db import get_db_connection

def check_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    print("--- USERS ---")
    cursor.execute("SELECT id, name, email FROM users")
    for row in cursor.fetchall():
        print(row)
        
    print("\n--- BOOKINGS ---")
    cursor.execute("SELECT id, user_id, resort_id, status FROM bookings")
    for row in cursor.fetchall():
        print(row)
        
    conn.close()

if __name__ == "__main__":
    check_db()
