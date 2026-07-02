from db import get_db_connection
from werkzeug.security import generate_password_hash

def diversify_reviews():
    names = [
        "Liam Wilson", "Olivia Brown", "Noah Davis", "Emma Miller", 
        "Lucas Garcia", "Mia Martinez", "Ethan Rodriguez", "Sophia Hernandez",
        "Mason Lopez", "Isabella Gonzalez", "Logan Perez", "Amelia Taylor",
        "Jacob Anderson", "Charlotte Thomas", "Jackson Moore", "Harper Jackson",
        "William Martin", "Evelyn Lee", "Michael Perez", "Abigail Thompson"
    ]
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    hashed_pw = generate_password_hash("password123")
    
    print("Adding diverse sample users...")
    user_ids = []
    for name in names:
        email = f"{name.lower().replace(' ', '.')}@example.com"
        # Check if exists
        cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
        existing = cursor.fetchone()
        if existing:
            user_ids.append(existing[0])
        else:
            cursor.execute("INSERT INTO users (name, email, password, role) VALUES (%s, %s, %s, 'user')",
                           (name, email, hashed_pw))
            user_ids.append(cursor.lastrowid)
            
    # Get all sample reviews
    cursor.execute("SELECT id FROM reviews")
    review_ids = [r[0] for r in cursor.fetchall()]
    
    print(f"Re-assigning {len(review_ids)} reviews to new users...")
    for i, rid in enumerate(review_ids):
        uid = user_ids[i % len(user_ids)]
        cursor.execute("UPDATE reviews SET user_id = %s WHERE id = %s", (uid, rid))
        
    conn.commit()
    conn.close()
    print("Done! Guest names are now diversified.")

if __name__ == "__main__":
    diversify_reviews()
