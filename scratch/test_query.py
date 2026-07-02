from db import get_db_connection

def test_query():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    user_id = 3
    cursor.execute("""
        SELECT b.id, r.name, rm.room_type, b.check_in, b.check_out, b.status,
               (SELECT status FROM payments WHERE booking_id = b.id AND status = 'Paid' LIMIT 1) as payment_status
        FROM bookings b 
        JOIN resorts r ON b.resort_id = r.id 
        JOIN rooms rm ON b.room_id = rm.id 
        WHERE b.user_id=%s
        ORDER BY b.id DESC
    """, (user_id,))
    
    rows = cursor.fetchall()
    print(f"Rows for user {user_id}: {len(rows)}")
    for row in rows:
        print(row)
        
    conn.close()

if __name__ == "__main__":
    test_query()
