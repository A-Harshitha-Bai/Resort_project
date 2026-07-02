from db import get_db_connection

def expand_all_locations():
    data = [
        # Agra
        ('Agra Heritage Homestay', 'Agra', 950, 'Budget', 'Traditional home near the Taj Mahal with authentic home-cooked meals.'),
        ('The Mughal Imperial Palace', 'Agra', 22000, 'Ultra Luxury', 'Unparalleled luxury with direct balcony views of the Taj Mahal.'),
        
        # Andaman & Nicobar
        ('Havelock Island Backpackers', 'Andaman & Nicobar', 1400, 'Budget', 'Eco-friendly bamboo huts near the world-famous Radhanagar beach.'),
        ('Azure Private Island Resort', 'Andaman & Nicobar', 28000, 'Ultra Luxury', 'Exclusive private island experience with personalized snorkeling and yacht tours.'),
        
        # Mumbai
        ('Gateway Budget Rooms', 'Mumbai', 1800, 'Budget', 'Clean and compact rooms in the heart of South Mumbai.'),
        ('The Oceanic Grand Heritage', 'Mumbai', 25000, 'Ultra Luxury', 'Iconic luxury overlooking the Arabian Sea with world-renowned service.'),
        
        # Srinagar
        ('Dal Lake Budget Houseboat', 'Srinagar', 1200, 'Budget', 'Experience the classic houseboat stay at an affordable price.'),
        ('Pari Mahal Luxury Estate', 'Srinagar', 16000, 'Ultra Luxury', 'Breathtaking mountain estate with sprawling gardens and royal suites.'),
        
        # Jim Corbett
        ('Jungle Trails Tented Camp', 'Jim Corbett', 1050, 'Adventure-Budget', 'Raw jungle experience in secure, comfortable safari tents.'),
        ('The Golden Tusk Luxury Lodge', 'Jim Corbett', 14000, 'Luxury', 'Opulent wilderness lodge with private safaris and fine dining.'),
        
        # Karnataka
        ('Hampi Heritage Budget Stay', 'Karnataka', 1150, 'Budget', 'Cozy rooms near the ruins of the Vijayanagara Empire.'),
        ('Evolve Wilderness Reserve', 'Karnataka', 32000, 'Ultra Luxury', 'Stunning luxury reserve set amidst a working coffee and spice plantation.'),
        
        # Greece
        ('Athens Central Budget Hostel', 'Greece', 3200, 'Budget', 'Social hub for travelers in the heart of historic Athens.'),
        ('Oia Infinity Cliff Villa', 'Greece', 55000, 'Ultra Luxury', 'Private cliffside villa in Santorini with the world\'s most famous sunset views.'),
        
        # Dubai UAE
        ('Deira Heritage Budget Hotel', 'Dubai, UAE', 2800, 'Budget', 'Experience the historic side of Dubai at an accessible price.'),
        ('Royal Atlantis Underwater Suite', 'Dubai, UAE', 110000, 'Ultra Luxury', 'Sleep among the fish in this world-famous underwater luxury suite.'),
        
        # Switzerland
        ('Interlaken Youth Hostel', 'Switzerland', 4200, 'Budget', 'Clean, modern, and perfectly located for Alpine adventures.'),
        ('The Alpine Palace Zermatt', 'Switzerland', 75000, 'Ultra Luxury', 'Breathtaking luxury chalet with direct views of the Matterhorn.'),
        
        # Bali Indonesia
        ('Ubud Bamboo Backpackers', 'Bali, Indonesia', 1100, 'Budget', 'Ecological bamboo stay surrounded by lush rice terraces.'),
        ('Seminyak Royal Beach Villa', 'Bali, Indonesia', 38000, 'Ultra Luxury', 'Massive beachfront villa with private infinity pool and personal chef.'),
        
        # Maldives
        ('Maafushi Local Guest House', 'Maldives', 5200, 'Budget', 'Explore the Maldives without the private island price tag.'),
        ('Landaa Giraavaru Private Estate', 'Maldives', 145000, 'Ultra Luxury', 'Exclusive overwater estate with a private beach and stargazing deck.'),
        
        # Himachal Pradesh
        ('Manali Riverside Cottages', 'Himachal Pradesh', 1400, 'Budget', 'Peaceful stay by the Beas River with stunning mountain views.'),
        ('The Solang Valley Grand', 'Himachal Pradesh', 13500, 'Luxury', 'Premium ski-in/ski-out resort with five-star Alpine amenities.'),
        
        # Gujarat
        ('Ahmedabad Heritage Stay', 'Gujarat', 1250, 'Budget', 'Beautifully restored traditional home in the old city.'),
        ('Gir Forest Royal Safari Lodge', 'Gujarat', 16500, 'Luxury', 'Live in the heart of the Asiatic Lion\'s territory in ultimate comfort.'),
        
        # Alleppey
        ('Backwater Budget Houseboat', 'Alleppey', 2800, 'Budget', 'Classic Kerala backwater cruise experience for budget travelers.'),
        ('The Vembanad Luxury Palace', 'Alleppey', 19000, 'Ultra Luxury', 'Live like royalty on the water in this massive luxury houseboat.'),
        
        # Darjeeling
        ('Kanchenjunga View Budget', 'Darjeeling', 1150, 'Budget', 'Cozy rooms with direct views of the third-highest peak in the world.'),
        ('The Himalayan Heritage Grand', 'Darjeeling', 16000, 'Heritage-Premium', 'Colonial-era luxury with world-famous tea service and mountain views.'),
        
        # Jaipur
        ('Pink City Backpackers', 'Jaipur', 850, 'Budget', 'Vibrant and social hostel in the heart of the old city.'),
        ('The Rambagh Heritage Palace', 'Jaipur', 45000, 'Ultra Luxury', 'The jewel of Jaipur - experience the true lifestyle of Indian royalty.')
    ]
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    print(f"Expanding 16 locations with {len(data)} new resorts...")
    for r in data:
        # Check if exists
        cursor.execute("SELECT id FROM resorts WHERE name = %s", (r[0],))
        if not cursor.fetchone():
            cursor.execute("INSERT INTO resorts (name, location, price, category, description) VALUES (%s, %s, %s, %s, %s)", r)
            resort_id = cursor.lastrowid
            
            # Add rooms
            cursor.execute("INSERT INTO rooms (resort_id, room_type, price, available) VALUES (%s, %s, %s, %s)",
                           (resort_id, 'Standard Experience', r[2], 10))
            cursor.execute("INSERT INTO rooms (resort_id, room_type, price, available) VALUES (%s, %s, %s, %s)",
                           (resort_id, 'Premium Experience', r[2] * 1.5, 5))
            
    conn.commit()
    conn.close()
    print("Done! All requested locations now have Budget and Premium options.")

if __name__ == "__main__":
    expand_all_locations()
