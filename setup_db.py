#!/usr/bin/env python3
"""
Database Setup Script for Resort Booking System
Run this script to initialize the database with schema and sample data.
"""

import mysql.connector
from db import get_db_connection

def setup_database():
    try:
        # Connect to the database (assumes resort_db exists)
        conn = get_db_connection()
        cursor = conn.cursor()

        # Drop existing tables if they exist (for clean setup)
        # Order matters because of foreign key constraints
        tables = [
            'notifications', 'order_items', 'food_orders', 'inventory', 
            'room_service_requests', 'messages', 'reviews', 'payments', 
            'bookings', 'rooms', 'packages', 'resorts', 'users', 'coupons', 'chat'
        ]
        for table in tables:
            try:
                cursor.execute(f"DROP TABLE IF EXISTS {table}")
            except Exception as e:
                print(f"Error dropping table {table}: {e}")
        
        print("Dropped existing tables (if any)")

        # Read and execute schema
        with open('database/schema.sql', 'r') as f:
            schema_sql = f.read()

        # Split by semicolon and execute each statement
        statements = [stmt.strip() for stmt in schema_sql.split(';') if stmt.strip()]
        for statement in statements:
            if statement and not statement.startswith('USE') and not statement.startswith('CREATE DATABASE'):
                try:
                    cursor.execute(statement)
                except Exception as e:
                    print(f"Warning executing schema statement: {e}")

        # Read and execute sample data
        with open('database/sample_data.sql', 'r') as f:
            sample_sql = f.read()

        statements = [stmt.strip() for stmt in sample_sql.split(';') if stmt.strip()]
        for statement in statements:
            if statement:
                try:
                    cursor.execute(statement)
                except Exception as e:
                    print(f"Warning executing sample data: {e}")

        conn.commit()
        print("Database setup completed successfully!")
        print("Sample data has been inserted.")
        print("Available resorts have been refreshed with price-diverse options (Budget to Luxury).")
        print("Test users: john@example.com / password123, sam@gmail.com / password123")
        print("Admin: admin@example.com / admin123")

    except mysql.connector.Error as e:
        print(f"Database error: {e}")
        print("Make sure MySQL is running and the resort_db database exists.")
        print("   You can create it manually: CREATE DATABASE resort_db;")
        return False
    except FileNotFoundError as e:
        print(f"File not found: {e}")
        return False
    except Exception as e:
        print(f"Unexpected error: {e}")
        return False
    finally:
        if 'conn' in locals():
            conn.close()

    return True

if __name__ == "__main__":
    print("Setting up Resort Booking Database...")
    success = setup_database()
    if success:
        print("\nSetup complete! You can now run the application with: python app.py")
    else:
        print("\nSetup failed. Please check your database configuration and try again.")