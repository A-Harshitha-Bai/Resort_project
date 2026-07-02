-- Sample Resorts
INSERT INTO resorts (name, location, price, category, description, image) VALUES
-- BANGALORE
('Treebo Trend Edge', 'Bangalore', 2000, 'Budget', 'Comfortable budget stay with excellent city connectivity.', '/static/images/resorts/treebo_trend_edge.jpg'),
('Holiday Village Budget Stay', 'Bangalore', 1800, 'Budget', 'Economical village-themed stay for a quiet weekend.', '/static/images/resorts/holiday_village.jpg'),
('Royal Orchid Resort', 'Bangalore', 4000, 'Standard', 'Comfortable resort offering standard amenities and convention facilities.', '/static/images/resorts/royal_orchid_resort.jpg'),
('Wonderla Resort', 'Bangalore', 4500, 'Standard', 'Fun-filled family resort located right next to the amusement park.', '/static/images/resorts/wonderla_resort.jpg'),
('Guhantara Resort', 'Bangalore', 6000, 'Premium', 'India''s first underground cave resort offering a unique experience.', '/static/images/resorts/guhantara_resort.jpg'),
('Eagleton Golf Resort', 'Bangalore', 8000, 'Premium', 'Premium golf resort with vast green courses and spa.', '/static/images/resorts/eagleton_golf_resort.jpg'),
('Taj West End', 'Bangalore', 18000, 'Premium', 'Heritage luxury hotel set in 20 acres of landscaped gardens.', '/static/images/resorts/taj_west_end.jpg'),
('The Leela Palace Bengaluru', 'Bangalore', 25000, 'Premium', 'Inspired by the Royal Palace of Mysore, an iconic luxury hotel with grand architecture.', '/static/images/resorts/leela_palace_bangalore.jpg'),

-- MYSORE
('Roopa Elite', 'Mysore', 1800, 'Budget', 'Clean and simple budget rooms close to the Mysore Palace.', '/static/images/resorts/roopa_elite.jpg'),
('Mysore Budget Inn', 'Mysore', 2000, 'Budget', 'Convenient and highly affordable stay for backpackers.', '/static/images/resorts/mysore_budget_inn.jpg'),
('Sandesh The Prince', 'Mysore', 4500, 'Standard', 'A mid-range hotel offering comfortable stays and local cuisine.', '/static/images/resorts/sandesh_the_prince.jpg'),
('The Quorum Hotel', 'Mysore', 3500, 'Standard', 'A boutique hotel offering modern amenities at a fair price.', '/static/images/resorts/the_quorum_hotel.jpg'),
('Silent Shores Resort & Spa', 'Mysore', 8000, 'Premium', 'Peaceful resort set around a large lake offering spa services.', '/static/images/resorts/silent_shores.jpg'),
('Radisson Blu Plaza', 'Mysore', 9000, 'Premium', 'Premium stay with stunning views of the Chamundi hills.', '/static/images/resorts/radisson_blu_mysore.jpg'),
('Lalitha Mahal Palace Hotel', 'Mysore', 15000, 'Premium', 'Heritage palace hotel built by the Maharaja of Mysore.', '/static/images/resorts/lalitha_mahal.jpg'),
('Grand Mercure Mysore', 'Mysore', 12000, 'Premium', 'Luxurious stay with excellent hospitality and dining options.', '/static/images/resorts/grand_mercure_mysore.jpg'),

-- DHARWAD / HUBLI
('Mayur Aaditya Resort', 'Dharwad', 2200, 'Budget', 'Comfortable family-friendly resort in Dharwad.', '/static/images/resorts/mayur_aaditya.jpg'),
('Hubli Budget Stay', 'Dharwad', 1500, 'Budget', 'Clean, efficient, and pocket-friendly stay in Hubli.', '/static/images/resorts/hubli_budget_stay.jpg'),
('Naveen Hotel', 'Dharwad', 4000, 'Standard', 'Lakeside hotel offering serene views of the Unkal Lake.', '/static/images/resorts/naveen_hotel.jpg'),
('Kyriad Hotel Hubli', 'Dharwad', 3000, 'Standard', 'Modern and vibrant mid-range stay option.', '/static/images/resorts/kyriad_hotel_hubli.jpg'),
('The Ocean Pearl Resort', 'Dharwad', 6500, 'Premium', 'A premium resort in Hubli-Dharwad offering luxury stays and banquets.', '/static/images/resorts/ocean_pearl_dharwad.jpg'),
('Clarks Inn Hubli', 'Dharwad', 7000, 'Premium', 'Highly rated premium hotel with top-notch amenities.', '/static/images/resorts/clarks_inn_hubli.jpg'),
('Denissons Hotel', 'Dharwad', 11000, 'Premium', 'A high-end luxury business and leisure hotel in Hubli.', '/static/images/resorts/denissons_hotel.jpg'),
('Fortune Park Airport Road', 'Dharwad', 13000, 'Premium', 'Luxury and convenience perfectly blended near the Hubli airport.', '/static/images/resorts/fortune_park_hubli.jpg'),

-- MANGALURU
('Phalguni River Lodge', 'Mangaluru', 1500, 'Budget', 'A jungle lodge property located inside the Pilikula Nisargadhama.', '/static/images/resorts/phalguni_river_lodge.jpg'),
('Mangalore Beach Stay', 'Mangaluru', 2000, 'Budget', 'A simple and breezy beach-side stay for budget travelers.', '/static/images/resorts/mangalore_beach_stay.jpg'),
('Summer Sands Beach Resort', 'Mangaluru', 3500, 'Standard', 'A palm-fringed beach resort located on Ullal Beach.', '/static/images/resorts/summer_sands_beach.jpg'),
('Ginger Mangalore', 'Mangaluru', 3000, 'Standard', 'Lean, modern, and highly efficient mid-range hotel.', '/static/images/resorts/ginger_mangalore.jpg'),
('Goldfinch Hotel', 'Mangaluru', 6000, 'Standard', 'A chic boutique hotel located in the heart of the city.', '/static/images/resorts/goldfinch_hotel.jpg'),
('The Ocean Pearl Mangaluru', 'Mangaluru', 7000, 'Premium', 'A top-rated hotel known for its hospitality and dining.', '/static/images/resorts/ocean_pearl_mangaluru.jpg'),
('Taj Mangaluru', 'Mangaluru', 12000, 'Premium', 'A premier luxury hotel offering views of the Gurupura River.', '/static/images/resorts/taj_mangaluru.jpg'),
('Vivanta Mangalore', 'Mangaluru', 14000, 'Premium', 'Modern luxury and sophisticated design from the Taj group.', '/static/images/resorts/vivanta_mangalore.jpg'),
('President Hotel', 'Dharwad', 5000, 'Standard', 'A beautiful modern hotel situated centrally in Hubli-Dharwad.', '/static/images/resorts/president_hotel_dharwad.jpg');

-- Sample Rooms
INSERT INTO rooms (resort_id, room_type, price, available) VALUES
(1, 'Standard', 2000, 10), (2, 'Basic Room', 1800, 15),
(3, 'Classic Room', 4000, 20), (4, 'Family Room', 4500, 15),
(5, 'Cave Room', 6000, 20), (6, 'Golf Suite', 8000, 10),
(7, 'Luxury Room', 18000, 15), (8, 'Palace Suite', 25000, 5),

(9, 'Budget Double', 1800, 12), (10, 'Standard Single', 2000, 20),
(11, 'Deluxe Room', 4500, 18), (12, 'Superior Room', 3500, 15),
(13, 'Lake View Cottage', 8000, 12), (14, 'Premium Room', 9000, 10),
(15, 'Heritage Double', 15000, 8), (16, 'Luxury Suite', 12000, 5),

(17, 'Budget Room', 2200, 20), (18, 'Basic Room', 1500, 15),
(19, 'Lake View Room', 4000, 15), (20, 'Standard Room', 3000, 20),
(21, 'Premium Room', 6500, 20), (22, 'Club Room', 7000, 12),
(23, 'Luxury Suite', 11000, 15), (24, 'Fortune Club', 13000, 8),

(25, 'River View Cottage', 1500, 12), (26, 'Beach Hut', 2000, 15),
(27, 'AC Beach Cottage', 3500, 10), (28, 'Smart Room', 3000, 25),
(29, 'Standard Room', 6000, 20), (30, 'Premium AC', 7000, 25),
(31, 'Superior Room', 12000, 15), (32, 'Vivanta Suite', 14000, 5),
(33, 'Executive Room', 5000, 15), (33, 'Presidential Suite', 8000, 5);

-- Sample Users
INSERT INTO users (name, email, password, role) VALUES
('John Doe', 'john@example.com', 'scrypt:32768:8:1$JvumxaOyxd2acepX$e7ab528d813b60d9428ea67b3390ac84f8aadb997b57b125a7415bebbdccd4af399e18edc09fcc357f3306ac7f8715f2adbec5e9c60898c1b9011f1fbce8b3f9', 'user'),
('Jane Smith', 'jane@example.com', 'scrypt:32768:8:1$JvumxaOyxd2acepX$e7ab528d813b60d9428ea67b3390ac84f8aadb997b57b125a7415bebbdccd4af399e18edc09fcc357f3306ac7f8715f2adbec5e9c60898c1b9011f1fbce8b3f9', 'user'),
('Sam', 'sam@gmail.com', 'scrypt:32768:8:1$JvumxaOyxd2acepX$e7ab528d813b60d9428ea67b3390ac84f8aadb997b57b125a7415bebbdccd4af399e18edc09fcc357f3306ac7f8715f2adbec5e9c60898c1b9011f1fbce8b3f9', 'user'),
('Admin User', 'admin@example.com', 'scrypt:32768:8:1$XL7LVYTqoZuAooWv$5039976fbfd472f55042a2d38fa6b4fbc0a791bc6d9fddde5ba9e6d4c10ee99f1e73f8e72fd78e52c0d2eff1389ee7c14965d6c0539949e43daefcb2620771b0', 'admin');

-- Sample Packages
INSERT INTO packages (resort_id, name, description, additional_price, meals_info, image) VALUES
(8, 'Palatial Retreat', 'Stay with daily breakfast and high tea.', 5000, 'Breakfast & High Tea', 'https://images.unsplash.com/photo-1604928189694-814e5b9854d9?w=800'),
(5, 'Cave Adventure', 'Full access to all underground activities.', 1500, 'All Meals Included', 'https://images.unsplash.com/photo-1501785888041-af3ef285b470?w=800'),
(15, 'Royal Getaway', 'Experience royal dining and palace tour.', 4000, 'Breakfast & Dinner', 'https://images.unsplash.com/photo-1455587734955-081b22074eee?w=800'),
(23, 'Corporate Package', 'Includes meeting room access and buffet meals.', 3000, 'All Meals Included', 'https://images.unsplash.com/photo-1549294413-26f195200c16?w=800');

-- Sample Inventory
INSERT INTO inventory (item_name, category, quantity, price) VALUES
('Club Sandwich', 'Food', 50, 250.00),
('Margherita Pizza', 'Food', 40, 450.00),
('Iced Coffee', 'Beverage', 60, 120.00),
('Mineral Water', 'Beverage', 200, 40.00);

-- Sample Bookings
INSERT INTO bookings (user_id, resort_id, room_id, package_id, check_in, check_out, status) VALUES
(3, 5, 5, 2, '2026-05-15', '2026-05-21', 'Approved');