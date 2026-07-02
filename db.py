import mysql.connector

def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="harshitha",
        password="har21",
        database="resort_db"
    )