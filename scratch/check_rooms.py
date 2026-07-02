from db import get_db_connection

def check_rooms():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    print("--- ROOMS ---")
    cursor.execute("SELECT id, resort_id, room_type FROM rooms LIMIT 10")
    for row in cursor.fetchall():
        print(row)
        
    conn.close()

if __name__ == "__main__":
    check_rooms()
