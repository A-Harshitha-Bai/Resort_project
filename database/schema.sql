CREATE DATABASE resort_db;
USE resort_db;

CREATE TABLE users(
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    email VARCHAR(100),
    password VARCHAR(255),
    role VARCHAR(20),
    login_count INT DEFAULT 0
);

CREATE TABLE resorts(
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    location VARCHAR(100),
    price INT,
    category VARCHAR(50),
    description TEXT,
    image VARCHAR(255)
);

CREATE TABLE rooms(
    id INT AUTO_INCREMENT PRIMARY KEY,
    resort_id INT,
    room_type VARCHAR(50),
    price INT,
    available INT,
    capacity INT DEFAULT 4
);

CREATE TABLE packages(
    id INT AUTO_INCREMENT PRIMARY KEY,
    resort_id INT,
    name VARCHAR(100),
    description TEXT,
    additional_price DECIMAL(10,2),
    meals_info VARCHAR(255),
    image VARCHAR(255),
    FOREIGN KEY (resort_id) REFERENCES resorts(id) ON DELETE CASCADE
);

CREATE TABLE bookings(
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    resort_id INT,
    room_id INT,
    package_id INT,
    check_in DATE,
    check_out DATE,
    status VARCHAR(50),
    additional_services TEXT,
    additional_services_cost DECIMAL(10,2) DEFAULT 0,
    purpose_of_stay VARCHAR(100),
    guest_details TEXT,
    purpose_details TEXT,
    special_requests TEXT,
    FOREIGN KEY (package_id) REFERENCES packages(id) ON DELETE SET NULL
);

CREATE TABLE payments(
    id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id INT,
    amount DECIMAL(10,2),
    status VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE reviews(
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    resort_id INT,
    rating INT,
    comment TEXT
);

CREATE TABLE messages(
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    message TEXT,
    sender VARCHAR(50),
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE room_service_requests(
    id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id INT,
    service_type VARCHAR(50),
    instructions TEXT,
    status VARCHAR(50) DEFAULT 'Pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE inventory(
    id INT AUTO_INCREMENT PRIMARY KEY,
    item_name VARCHAR(100),
    category VARCHAR(50),
    quantity INT,
    price DECIMAL(10,2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);



CREATE TABLE food_orders(
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    booking_id INT,
    total_amount DECIMAL(10,2),
    status VARCHAR(50) DEFAULT 'Pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE order_items(
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT,
    inventory_id INT,
    quantity INT,
    price_at_time DECIMAL(10,2)
);

CREATE TABLE notifications(
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    message TEXT,
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE coupons(
    id INT AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(20) UNIQUE,
    discount_percent INT,
    valid_until DATE
);

CREATE TABLE chat(
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    message TEXT
);