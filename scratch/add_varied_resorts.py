from db import get_db_connection

def add_varied_resorts():
    new_resorts = [
        # Goa
        ('Goa Backpackers Hostel', 'Goa', 1200, 'Budget', 'Perfect for solo travelers and budget backpackers near the beach.'),
        ('Royal Goa Palace & Spa', 'Goa', 12000, 'Ultra Luxury', 'A massive estate with private pools, personal butlers, and world-class dining.'),
        
        # Shimla
        ('Shimla Budget Inn', 'Shimla', 1500, 'Budget', 'Affordable and cozy stay near the Mall Road with basic amenities.'),
        ('Shimla Peak Grand Resort', 'Shimla', 9500, 'Luxury', 'Premium mountain-top resort with heated pools and 360-degree Himalayan views.'),
        
        # Kerala
        ('Backwater Budget Homestay', 'Kerala', 1800, 'Eco-Budget', 'Authentic Kerala experience in a traditional home by the water.'),
        ('Veda Luxury Wellness Villa', 'Kerala', 15500, 'Ultra Luxury', 'Award-winning luxury spa resort specializing in personalized Ayurvedic treatments.'),
        
        # Rajasthan
        ('Pink City Guest House', 'Rajasthan', 1100, 'Budget', 'Traditional Rajasthani hospitality at an affordable price in Jaipur.'),
        ('Maharaja Palace Heritage', 'Rajasthan', 18000, 'Heritage-Premium', 'Live like a king in this restored 18th-century palace with royal suites.')
    ]
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    print("Adding budget and premium options for existing locations...")
    for r in new_resorts:
        # Check if exists
        cursor.execute("SELECT id FROM resorts WHERE name = %s", (r[0],))
        if not cursor.fetchone():
            cursor.execute("INSERT INTO resorts (name, location, price, category, description) VALUES (%s, %s, %s, %s, %s)", r)
            resort_id = cursor.lastrowid
            
            # Add rooms for this resort
            room_price = r[2] + 200
            cursor.execute("INSERT INTO rooms (resort_id, room_type, price, available) VALUES (%s, %s, %s, %s)",
                           (resort_id, 'Standard Room', r[2], 10))
            cursor.execute("INSERT INTO rooms (resort_id, room_type, price, available) VALUES (%s, %s, %s, %s)",
                           (resort_id, 'Premium Room', room_price, 5))
            
    conn.commit()
    conn.close()
    print("Done! Multiple options added for Goa, Shimla, Kerala, and Rajasthan.")

if __name__ == "__main__":
    add_varied_resorts()
