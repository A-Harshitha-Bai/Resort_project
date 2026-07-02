# Resort Booking System

A modern, fully functional web application for booking resorts built with Flask and MySQL.

## ✨ Features

- 🏖️ **Complete Resort Booking System**: Browse, book, and manage resort reservations
- 👤 **User Authentication**: Secure registration and login system
- 💳 **Payment Processing**: Integrated payment system with booking confirmation
- 📅 **Availability Management**: Real-time availability checking
- 👨‍💼 **Admin Dashboard**: Complete admin panel for managing resorts and users
- 💬 **Customer Support Chat**: Real-time messaging system
- 🛎️ **Room Service Requests**: In-room service ordering
- 📦 **Inventory Management**: Track and manage resort inventory
- ⭐ **Review System**: Rate and review resorts
- 📱 **Responsive Design**: Mobile-friendly Bootstrap interface

## 🛠️ Tech Stack

- **Backend**: Flask (Python)
- **Database**: MySQL
- **Frontend**: Bootstrap 5, HTML5, CSS3, JavaScript
- **Styling**: Custom CSS with gradients and animations

## 🚀 Quick Start

### 1. Database Setup
```bash
# Run the database setup script
python setup_db.py
```

This will:
- Create the `resort_db` database
- Set up all tables (users, resorts, bookings, payments, reviews, messages, room_service_requests, inventory)
- Insert sample data (resorts, users, reviews, inventory items)

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the Application
```bash
python app.py
```

### 4. Access the Application
- **URL**: `http://localhost:5000`
- **Admin Login**: `admin@example.com` / `admin123`
- **Test Users**: `john@example.com` / `password123`, `jane@example.com` / `password123`

## 📊 Database Schema

### Core Tables
- **users**: User accounts and authentication
- **resorts**: Resort information and pricing
- **rooms**: Room availability and types
- **bookings**: User reservations with status tracking
- **payments**: Payment records and transaction history

### Feature Tables
- **reviews**: User reviews and ratings
- **messages**: Customer support chat messages
- **room_service_requests**: In-room service orders
- **inventory**: Resort inventory management

## 🎯 User Workflow

1. **Register/Login**: Create account or sign in
2. **Browse Resorts**: View available resorts with details
3. **Make Booking**: Select dates and book resort
4. **Payment**: Complete secure payment process
5. **Manage Bookings**: View booking history, cancel if needed
6. **Additional Services**: Request room service, chat with support, leave reviews

## 👨‍💼 Admin Features

- **Dashboard**: Overview of users, resorts, and bookings
- **Resort Management**: Add new resorts with details
- **User Management**: View all registered users
- **Booking Oversight**: Monitor all bookings and statuses
- **Inventory Control**: Manage resort inventory items

## 🔧 Configuration

Update `db.py` with your MySQL credentials:
```python
def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="your_username",
        password="your_password",
        database="resort_db"
    )
```

## 📱 Screenshots

The application features:
- Modern gradient backgrounds
- Card-based layouts
- Responsive Bootstrap components
- Smooth animations and transitions
- Professional color schemes
- Mobile-optimized interface

## 🐛 Troubleshooting

### Database Connection Issues
- Ensure MySQL is running
- Check credentials in `db.py`
- Run `python setup_db.py` to initialize database

### Import Errors
- Install requirements: `pip install -r requirements.txt`
- Ensure Python 3.7+ is installed

### Permission Errors
- Check MySQL user permissions
- Ensure database user can create databases and tables

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## 📄 License

This project is licensed under the MIT License.

---

**Happy Booking! 🏖️✨**