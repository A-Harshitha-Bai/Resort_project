from flask import Flask, render_template, request, redirect, session, flash, g, url_for
from db import get_db_connection
import re
import json
from datetime import datetime, date, timedelta
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "your-secret-key-change-this-in-production-123456789"

ADVANCE_BOOKING_DAYS = 2
ADVANCE_BOOKING_MSG = "Bookings must be made at least 2 days before the check-in date."

FOOD_STAY_PACKAGES = {
    'standard': ('Standard Stay', 'Room Only', 0),
    'breakfast': ('Breakfast Included', 'Daily breakfast buffet', 300),
    'half_board': ('Half Board', 'Breakfast & dinner included', 800),
    'full_board': ('Full Board', 'All meals included', 1200),
    'premium_family': ('Premium Family Package', 'All meals + family activities', 1500),
}

ADDITIONAL_SERVICES = {
    'spa': ('Spa Access', 1000),
    'airport': ('Airport Pickup', 800),
    'event_hall': ('Event Hall Booking', 1500),
    'extra_bed': ('Extra Bed', 500),
}

# Decorators
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash("Please login to access this page.", "warning")
            return redirect('/login')
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin' not in session:
            flash("Admin access required.", "danger")
            return redirect('/admin_login')
        return f(*args, **kwargs)
    return decorated_function

# Helpers
def is_valid_email(email):
    return re.match(r'^[^\s@]+@[^\s@]+\.[^\s@]+$', email) is not None

def is_advance_booking_valid(check_in_date):
    """Check-in must be at least ADVANCE_BOOKING_DAYS after today."""
    today = date.today()
    if isinstance(check_in_date, datetime):
        check_in_date = check_in_date.date()
    return (check_in_date - today).days >= ADVANCE_BOOKING_DAYS

def get_room_availability_stats(cursor, room_id, available_count):
    cursor.execute(
        "SELECT COUNT(*) FROM bookings WHERE room_id=%s AND status='Approved'",
        (room_id,)
    )
    booked = cursor.fetchone()[0]
    available = int(available_count or 0)
    total = available + booked
    return {'total': total, 'available': available, 'booked': booked}

def get_resort_availability_stats(cursor, resort_id):
    cursor.execute(
        "SELECT id, available FROM rooms WHERE resort_id=%s",
        (resort_id,)
    )
    rooms = cursor.fetchall()
    total = 0
    available = 0
    booked = 0
    for room_id, avail in rooms:
        stats = get_room_availability_stats(cursor, room_id, avail)
        total += stats['total']
        available += stats['available']
        booked += stats['booked']
    return {'total': total, 'available': available, 'booked': booked}

def enrich_resorts_for_search(cursor, resorts):
    """Attach room type, price, availability, and rating to resort rows for display."""
    enriched = []
    for r in resorts:
        resort_id = r[0]
        cursor.execute(
            """SELECT room_type, price, available FROM rooms
               WHERE resort_id=%s ORDER BY price ASC LIMIT 1""",
            (resort_id,)
        )
        room = cursor.fetchone()
        room_type = room[0] if room else 'Standard'
        room_price = room[1] if room else r[3]
        avail_stats = get_resort_availability_stats(cursor, resort_id)
        if avail_stats['available'] <= 0:
            avail_status = 'Fully Booked'
        elif avail_stats['available'] <= 3:
            avail_status = 'Limited Availability'
        else:
            avail_status = 'Available'
        cursor.execute(
            "SELECT ROUND(AVG(rating), 1) FROM reviews WHERE resort_id=%s",
            (resort_id,)
        )
        rating_row = cursor.fetchone()
        rating = float(rating_row[0]) if rating_row and rating_row[0] is not None else None
        enriched.append({
            'id': r[0],
            'name': r[1],
            'location': r[2],
            'price': r[3],
            'category': r[4],
            'description': r[5],
            'image': r[6],
            'room_type': room_type,
            'room_price': room_price,
            'avail_status': avail_status,
            'avail_available': avail_stats['available'],
            'avail_total': avail_stats['total'],
            'rating': rating,
        })
    return enriched

def ensure_booking_columns():
    """Add optional booking columns to existing bookings table if missing."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        columns_to_add = [
            ('additional_services', 'ALTER TABLE bookings ADD COLUMN additional_services TEXT'),
            ('additional_services_cost',
             'ALTER TABLE bookings ADD COLUMN additional_services_cost DECIMAL(10,2) DEFAULT 0'),
            ('purpose_of_stay', 'ALTER TABLE bookings ADD COLUMN purpose_of_stay VARCHAR(100)'),
            ('guest_details', 'ALTER TABLE bookings ADD COLUMN guest_details TEXT'),
            ('purpose_details', 'ALTER TABLE bookings ADD COLUMN purpose_details TEXT'),
            ('special_requests', 'ALTER TABLE bookings ADD COLUMN special_requests TEXT'),
        ]
        room_columns = [
            ('capacity', 'ALTER TABLE rooms ADD COLUMN capacity INT DEFAULT 4'),
        ]
        for col_name, alter_sql in room_columns:
            cursor.execute("""
                SELECT COUNT(*) FROM information_schema.COLUMNS
                WHERE TABLE_SCHEMA = DATABASE()
                AND TABLE_NAME = 'rooms' AND COLUMN_NAME = %s
            """, (col_name,))
            if cursor.fetchone()[0] == 0:
                cursor.execute(alter_sql)
                cursor.execute("UPDATE rooms SET capacity = 4 WHERE capacity IS NULL")
        for col_name, alter_sql in columns_to_add:
            cursor.execute("""
                SELECT COUNT(*) FROM information_schema.COLUMNS
                WHERE TABLE_SCHEMA = DATABASE()
                AND TABLE_NAME = 'bookings' AND COLUMN_NAME = %s
            """, (col_name,))
            if cursor.fetchone()[0] == 0:
                cursor.execute(alter_sql)
        conn.commit()
        conn.close()
    except Exception:
        pass

PURPOSE_OF_STAY_OPTIONS = [
    'Personal',
    'Family Vacation',
    'Friends Trip',
    'Business Trip',
    'Honeymoon',
    'Event / Function',
    'Other',
]

ROOM_CAPACITY_MSG = (
    "Selected room cannot accommodate the entered number of guests. "
    "Please choose a larger room."
)

def is_valid_phone(phone):
    """Require at least 10 digits for phone number."""
    if not phone or not str(phone).strip():
        return False
    digits = re.sub(r'\D', '', str(phone))
    return 10 <= len(digits) <= 15

def resolve_room_capacity(room_type, capacity_value):
    """Return max guests allowed for a room."""
    if capacity_value is not None and int(capacity_value) > 0:
        return int(capacity_value)
    rt = (room_type or '').lower()
    if any(k in rt for k in ('presidential', 'palace', 'suite', 'villa')):
        return 6
    if any(k in rt for k in ('family', 'cottage', 'triple')):
        return 4
    if any(k in rt for k in ('double', 'deluxe', 'premium', 'club')):
        return 3
    return 2

def validate_guest_count_against_room(guest_count, room_capacity):
    return guest_count <= room_capacity

def validate_and_build_pending_booking(cursor, resort_id, user_id, form):
    """
    Validate booking form data and build pending booking dict for summary.
    Returns (error_message, pending_dict). error_message is None on success.
    """
    check_in = form.get('check_in', '').strip()
    check_out = form.get('check_out', '').strip()
    room_id = form.get('room_id')
    package_id = form.get('package_id')
    purpose_of_stay = form.get('purpose_of_stay', '').strip()
    guest_name = form.get('guest_name', '').strip()
    guest_email = form.get('guest_email', '').strip()
    guest_phone = form.get('guest_phone', '').strip()
    num_guests = form.get('num_guests', '').strip()
    special_requests = form.get('special_requests', '').strip()

    if not room_id:
        return "Please select a room.", None
    if package_id is None or str(package_id).strip() == '':
        return "Please select a food & stay package.", None
    if not purpose_of_stay or purpose_of_stay not in PURPOSE_OF_STAY_OPTIONS:
        return "Please select a valid purpose of stay.", None
    if not guest_name or not guest_email:
        return "Please provide guest name and email.", None
    if not is_valid_email(guest_email):
        return "Please provide a valid guest email.", None
    if not is_valid_phone(guest_phone):
        return "Please provide a valid phone number (at least 10 digits).", None
    if not num_guests or not num_guests.isdigit() or int(num_guests) < 1:
        return "Total guests must be greater than 0.", None

    total_guests = int(num_guests)
    purpose_details = {}

    if purpose_of_stay == 'Family Vacation':
        num_adults = form.get('num_adults', '').strip()
        num_children = form.get('num_children', '').strip()
        if not num_adults.isdigit() or not num_children.isdigit():
            return "Please enter valid numbers for adults and children.", None
        adults = int(num_adults)
        children = int(num_children)
        if adults < 1:
            return "Family vacation requires at least 1 adult.", None
        if children < 0:
            return "Number of children cannot be negative.", None
        if adults + children != total_guests:
            return "Adults + Children must equal Total Guests.", None
        purpose_details = {'num_adults': adults, 'num_children': children}

    elif purpose_of_stay == 'Friends Trip':
        friends_guests = form.get('friends_num_guests', '').strip()
        if not friends_guests.isdigit() or int(friends_guests) < 1:
            return "Please enter the number of guests for your friends trip.", None
        friends_count = int(friends_guests)
        if friends_count != total_guests:
            return "Friends trip guest count must match Total Guests.", None
        purpose_details = {'friends_num_guests': friends_count}

    elif purpose_of_stay == 'Business Trip':
        purpose_details = {
            'company_name': form.get('company_name', '').strip(),
            'business_purpose': form.get('business_purpose', '').strip(),
        }

    elif purpose_of_stay == 'Honeymoon':
        purpose_details = {
            'special_arrangement': form.get('special_arrangement', '').strip(),
        }

    elif purpose_of_stay == 'Event / Function':
        event_type = form.get('event_type', '').strip()
        event_attendees = form.get('event_attendees', '').strip()
        if not event_type:
            return "Please specify the event type.", None
        if not event_attendees.isdigit() or int(event_attendees) < 1:
            return "Please enter a valid number of attendees.", None
        attendees = int(event_attendees)
        if attendees != total_guests:
            return "Number of attendees must equal Total Guests.", None
        purpose_details = {'event_type': event_type, 'num_attendees': attendees}

    services_json, services_cost = parse_additional_services_from_form(form)
    selected_service_items = []
    for key in form.getlist('additional_services'):
        if key in ADDITIONAL_SERVICES:
            label, price = ADDITIONAL_SERVICES[key]
            selected_service_items.append({'key': key, 'label': label, 'price': price})

    try:
        check_in_date = datetime.strptime(check_in, '%Y-%m-%d').date()
        check_out_date = datetime.strptime(check_out, '%Y-%m-%d').date()
        if not is_advance_booking_valid(check_in_date):
            return ADVANCE_BOOKING_MSG, None
        if check_out_date <= check_in_date:
            return "Check-out date must be after check-in date", None
        nights = (check_out_date - check_in_date).days
    except (ValueError, TypeError):
        return "Invalid date format", None

    cursor.execute("SELECT * FROM resorts WHERE id=%s", (resort_id,))
    resort = cursor.fetchone()
    if not resort:
        return "Resort not found", None

    cursor.execute(
        "SELECT available, room_type, price, capacity FROM rooms WHERE id=%s AND resort_id=%s",
        (room_id, resort_id)
    )
    room_row = cursor.fetchone()
    if not room_row or int(room_row[0]) <= 0:
        return "This room is fully booked. Please choose another room or resort.", None

    room_capacity = resolve_room_capacity(room_row[1], room_row[3] if len(room_row) > 3 else None)
    guests_to_validate = total_guests
    if purpose_of_stay == 'Event / Function':
        guests_to_validate = purpose_details.get('num_attendees', total_guests)
    elif purpose_of_stay == 'Friends Trip':
        guests_to_validate = purpose_details.get('friends_num_guests', total_guests)

    if not validate_guest_count_against_room(guests_to_validate, room_capacity):
        return ROOM_CAPACITY_MSG, None

    cursor.execute("""
        SELECT COUNT(*) FROM bookings 
        WHERE room_id=%s AND status != 'Cancelled' AND status != 'Rejected'
        AND ((check_in <= %s AND check_out > %s) OR (check_in < %s AND check_out >= %s))
    """, (room_id, check_out, check_in, check_out, check_in))
    if cursor.fetchone()[0] > 0:
        return "Room not available for selected dates", None

    package_key = str(package_id).strip()
    if package_key not in FOOD_STAY_PACKAGES:
        return "Please select a valid food & stay package.", None
    pkg_info = FOOD_STAY_PACKAGES[package_key]
    package_name = pkg_info[0]
    package_price = float(pkg_info[2])
    package_id = None

    room_price = float(room_row[2])
    base_cost = room_price * nights
    package_charges = package_price * nights
    grand_total = base_cost + package_charges + services_cost

    guest_details = {
        'name': guest_name,
        'email': guest_email,
        'phone': guest_phone,
        'num_guests': total_guests,
    }

    pending = {
        'resort_id': resort_id,
        'resort_name': resort[1],
        'location': resort[2],
        'check_in': check_in,
        'check_out': check_out,
        'nights': nights,
        'room_id': int(room_id),
        'room_type': room_row[1],
        'room_capacity': room_capacity,
        'room_price': room_price,
        'package_id': None,
        'package_key': package_key,
        'package_name': package_name,
        'package_desc': pkg_info[1],
        'package_price': package_price,
        'purpose_of_stay': purpose_of_stay,
        'purpose_details': purpose_details,
        'guest_details': guest_details,
        'special_requests': special_requests or None,
        'additional_services': form.getlist('additional_services'),
        'services_json': services_json,
        'services_cost': services_cost,
        'selected_service_items': selected_service_items,
        'base_cost': base_cost,
        'package_charges': package_charges,
        'grand_total': grand_total,
        'user_id': user_id,
    }
    return None, pending

def parse_additional_services_from_form(form):
    """Parse additional services from a form-like dict (request.form or pending replay)."""
    selected = form.getlist('additional_services') if hasattr(form, 'getlist') else []
    if not selected and isinstance(form, dict):
        selected = form.get('additional_services', [])
        if isinstance(selected, str):
            selected = [selected]
    labels = []
    total = 0
    for key in selected:
        if key in ADDITIONAL_SERVICES:
            labels.append(ADDITIONAL_SERVICES[key][0])
            total += ADDITIONAL_SERVICES[key][1]
    return (json.dumps(labels) if labels else None, float(total))

def parse_additional_services(form):
    """Parse selected additional services from request.form."""
    return parse_additional_services_from_form(request.form)

def save_confirmed_booking(cursor, pending):
    """Insert booking from validated pending data. Returns resort name."""
    guest_json = json.dumps(pending['guest_details'])
    purpose_json = json.dumps(pending.get('purpose_details') or {})
    cursor.execute("""
        INSERT INTO bookings(user_id, resort_id, room_id, package_id, check_in, check_out, status,
            additional_services, additional_services_cost, purpose_of_stay, guest_details,
            purpose_details, special_requests)
        VALUES(%s, %s, %s, %s, %s, %s, 'Pending', %s, %s, %s, %s, %s, %s)
    """, (
        pending['user_id'], pending['resort_id'], pending['room_id'], pending['package_id'],
        pending['check_in'], pending['check_out'], pending['services_json'],
        pending['services_cost'], pending['purpose_of_stay'], guest_json,
        purpose_json, pending.get('special_requests'),
    ))
    cursor.execute("INSERT INTO notifications (user_id, message) VALUES (%s, %s)",
                   (pending['user_id'],
                    f"Your booking request for {pending['resort_name']} has been submitted and is pending approval."))
    return pending['resort_name']

# Global before_request to check booking status
@app.before_request
def load_user_status():
    g.has_active_booking = False
    if 'user_id' in session:
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM bookings WHERE user_id = %s AND status = 'Approved'", (session['user_id'],))
            if cursor.fetchone()[0] > 0:
                g.has_active_booking = True
            conn.close()
        except Exception:
            pass

# Home
@app.route('/')
def index():
    conn = get_db_connection()
    cursor = conn.cursor()
    # Fetch top 3 resorts (simulating AI smart picks)
    cursor.execute("SELECT id, name, location, price, image FROM resorts ORDER BY price DESC LIMIT 3")
    featured_resorts = cursor.fetchall()
    conn.close()
    return render_template('index.html', featured_resorts=featured_resorts)

# Register
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()

        # Basic Validation
        if not name or not email or not password:
            flash("All fields are required.", "danger")
            return render_template('register.html')
        
        if not is_valid_email(email):
            flash("Invalid email format.", "danger")
            return render_template('register.html')

        hashed_password = generate_password_hash(password)

        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            # Check if email exists
            cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
            if cursor.fetchone():
                conn.close()
                flash("Email already registered.", "danger")
                return render_template('register.html')
                
            cursor.execute("INSERT INTO users(name,email,password,role) VALUES(%s,%s,%s,'user')",
                           (name,email,hashed_password))
            conn.commit()
            conn.close()
            flash("Registration successful! Please login.", "success")
            return redirect('/login')
        except Exception as e:
            flash(f"Database error: {str(e)}", "danger")
            return render_template('register.html')

    return render_template('register.html')

# Login
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()

        if not email or not password:
            flash("Please fill in all fields", "danger")
        elif not is_valid_email(email):
            flash("Invalid email format.", "danger")
        else:
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                # Get user record including hashed password and login count
                cursor.execute("SELECT id, name, email, password, login_count FROM users WHERE email=%s", (email,))
                user = cursor.fetchone()

                if user and check_password_hash(user[3], password):
                    session['user_id'] = int(user[0])
                    session.permanent = True
                    
                    if user[4] == 0:
                        flash(f"Welcome to Resort Booking, {user[1]}!", "success")
                    else:
                        flash(f"Welcome back, {user[1]}!", "success")
                    
                    # Update login count
                    cursor.execute("UPDATE users SET login_count = login_count + 1 WHERE id = %s", (user[0],))
                    conn.commit()
                    conn.close()
                    return redirect('/dashboard')
                else:
                    conn.close()
                    flash("Invalid email or password", "danger")
            except Exception as e:
                flash(f"Database error: {str(e)}", "danger")

    return render_template('login.html')

@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        
        if not email:
            flash("Please enter your email.", "danger")
        else:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM users WHERE email=%s", (email,))
            user = cursor.fetchone()
            conn.close()
            
            if user:
                session['reset_email'] = email
                session['allow_reset'] = True
                return redirect('/reset_password')
            else:
                flash("No account found with that email.", "danger")
                
    return render_template('forgot_password.html')

@app.route('/reset_password', methods=['GET', 'POST'])
def reset_password():
    if not session.get('allow_reset') or not session.get('reset_email'):
        flash("Unauthorized access. Please start the password reset process.", "danger")
        return redirect('/forgot_password')
        
    email = session.get('reset_email')
    
    if request.method == 'POST':
        password = request.form.get('password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()
        
        if not password or len(password) < 6:
            flash("Password must be at least 6 characters.", "danger")
        elif password != confirm_password:
            flash("Passwords do not match.", "danger")
        else:
            try:
                hashed_password = generate_password_hash(password)
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("UPDATE users SET password=%s WHERE email=%s", (hashed_password, email))
                conn.commit()
                conn.close()
                
                session.pop('allow_reset', None)
                session.pop('reset_email', None)
                
                flash("Password updated successfully! Please login.", "success")
                return redirect('/login')
            except Exception as e:
                flash(f"Error updating password: {str(e)}", "danger")
                
    return render_template('reset_password.html', email=email)

# Dashboard
@app.route('/dashboard')
@login_required
def dashboard():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT b.id, r.name, rm.room_type, b.check_in, b.check_out, b.status, rm.price, p.name, p.additional_price
        FROM bookings b 
        JOIN resorts r ON b.resort_id = r.id 
        JOIN rooms rm ON b.room_id = rm.id 
        LEFT JOIN packages p ON b.package_id = p.id
        WHERE b.user_id=%s
        ORDER BY b.id DESC
    """, (session['user_id'],))
    raw_bookings = cursor.fetchall()
    
    bookings = []
    for b in raw_bookings:
        b_id = b[0]
        # Calculate totals
        nights = (b[4] - b[3]).days
        room_price = float(b[6])
        package_price = float(b[8]) if b[8] else 0.0
        cursor.execute(
            "SELECT COALESCE(additional_services_cost, 0) FROM bookings WHERE id=%s", (b_id,)
        )
        services_cost = float(cursor.fetchone()[0] or 0)
        
        room_package_total = (room_price + package_price) * nights + services_cost
        
        cursor.execute("SELECT SUM(total_amount) FROM food_orders WHERE booking_id = %s AND status != 'Cancelled'", (b_id,))
        food_total = cursor.fetchone()[0] or 0.0
        
        cursor.execute("SELECT SUM(amount) FROM payments WHERE booking_id = %s AND status = 'Paid'", (b_id,))
        paid_amount = cursor.fetchone()[0] or 0.0
        
        has_balance = (room_package_total + float(food_total)) > float(paid_amount)
        
        # Append: 0:id, 1:resort, 2:room_type, 3:checkin, 4:checkout, 5:status, 6:room_price, 7:pkg_name, 8:pkg_price, 9:payment_status
        bookings.append(list(b) + ['Pending' if has_balance else 'Paid'])
    
    conn.close()

    return render_template('dashboard.html', bookings=bookings)

# Search resorts
@app.route('/search')
def search():
    raw_query = request.args.get('location', '').strip()
    
    # Extract price constraint if available
    max_price = None
    import re
    
    # Pattern 1: Look for "under X", "within X", "range X", "cost X", "below X"
    match = re.search(r'\b(?:under|below|within|range|cost(?: of)?|max)\s*(\d+)\b', raw_query.lower())
    if match:
        max_price = int(match.group(1))
    else:
        # Pattern 2: Just find any number >= 500
        match = re.search(r'\b(\d{3,})\b', raw_query)
        if match:
            max_price = int(match.group(1))
            
    # Clean up the location string
    clean_location = raw_query.lower()
    clean_location = re.sub(r'\b(?:under|below|within|range|cost(?: of)?|max)\s*\d+\b', '', clean_location)
    clean_location = re.sub(r'\b\d+\b', '', clean_location)
    
    # Remove noise words
    noise_words = [r'\bresorts?\b', r'\bin\b', r'\bthe\b', r'\bof\b', r'\bcost\b', r'\bwith\b', r'\band\b']
    for word in noise_words:
        clean_location = re.sub(word, '', clean_location)
        
    search_location = clean_location.strip()
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Base query for all resorts
    query_base = "SELECT id, name, location, price, category, description, image FROM resorts WHERE 1=1"
    params = []
    
    if search_location:
        query_base += " AND location LIKE %s"
        params.append(f"%{search_location}%")
        
    if max_price:
        query_base += " AND price <= %s"
        params.append(max_price)
    
    # Get filtered all resorts
    cursor.execute(query_base, tuple(params))
    resorts_to_show = cursor.fetchall()
    
    # Get recommendations for that location (if any filter is applied)
    cheapest_in_location = []
    premium_in_location = []
    
    if search_location or max_price:
        cursor.execute(query_base + " ORDER BY price ASC", tuple(params))
        location_resorts = cursor.fetchall()
        
        if location_resorts:
            num_resorts = len(location_resorts)
            if num_resorts == 1:
                cheapest_in_location = [location_resorts[0]]
            elif num_resorts == 2:
                cheapest_in_location = [location_resorts[0]]
                premium_in_location = [location_resorts[1]]
            elif num_resorts == 3:
                cheapest_in_location = location_resorts[:2]
                premium_in_location = [location_resorts[2]]
            else:
                cheapest_in_location = location_resorts[:2]
                premium_in_location = sorted(location_resorts[2:], key=lambda x: x[3], reverse=True)[:2]
    
    resorts_enriched = enrich_resorts_for_search(cursor, resorts_to_show)
    cheapest_enriched = enrich_resorts_for_search(cursor, cheapest_in_location) if cheapest_in_location else []
    premium_enriched = enrich_resorts_for_search(cursor, premium_in_location) if premium_in_location else []
    
    conn.close()
    
    # Pass raw_query back to template so the user sees what they typed
    return render_template('search.html', resorts=resorts_enriched, search_location=raw_query, 
                          cheapest_in_location=cheapest_enriched, premium_in_location=premium_enriched)

# Book room
@app.route('/book/<int:id>', methods=['GET','POST'])
def book_room(id):
    if 'user_id' not in session:
        flash("Please login to continue booking")
        return redirect('/login')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get resort details
    cursor.execute("SELECT * FROM resorts WHERE id=%s", (id,))
    resort = cursor.fetchone()
    
    if not resort:
        conn.close()
        return "Resort not found", 404
    
    # Get room types for this resort
    cursor.execute("SELECT id, room_type, price, available, capacity FROM rooms WHERE resort_id=%s", (id,))
    rooms_raw = cursor.fetchall()
    rooms = []
    for room in rooms_raw:
        stats = get_room_availability_stats(cursor, room[0], room[3])
        cap = resolve_room_capacity(room[1], room[4] if len(room) > 4 else None)
        rooms.append((room[0], room[1], room[2], room[3], stats['total'], stats['booked'], cap))
    
    resort_availability = get_resort_availability_stats(cursor, id)
    resort_fully_booked = resort_availability['available'] <= 0
    
    min_check_in = (date.today() + timedelta(days=ADVANCE_BOOKING_DAYS)).isoformat()
    
    cursor.execute("SELECT name, email FROM users WHERE id=%s", (session['user_id'],))
    user_row = cursor.fetchone()
    user_name = user_row[0] if user_row else ''
    user_email = user_row[1] if user_row else ''
    
    if request.method == 'POST':
        error, pending = validate_and_build_pending_booking(
            cursor, id, session['user_id'], request.form
        )
        if error:
            conn.close()
            return render_template('book_room.html', resort=resort, rooms=rooms,
                food_packages=FOOD_STAY_PACKAGES,
                resort_availability=resort_availability, resort_fully_booked=resort_fully_booked,
                additional_services=ADDITIONAL_SERVICES, min_check_in=min_check_in,
                purpose_options=PURPOSE_OF_STAY_OPTIONS, user_name=user_name, user_email=user_email,
                error=error)
        
        session['pending_booking'] = pending
        conn.close()
        return redirect(f'/book/{id}/summary')
    
    conn.close()
    return render_template('book_room.html', resort=resort, rooms=rooms,
        food_packages=FOOD_STAY_PACKAGES,
        resort_availability=resort_availability, resort_fully_booked=resort_fully_booked,
        additional_services=ADDITIONAL_SERVICES, min_check_in=min_check_in,
        purpose_options=PURPOSE_OF_STAY_OPTIONS, user_name=user_name, user_email=user_email)

# Booking summary (review before confirm)
@app.route('/book/<int:id>/summary', methods=['GET', 'POST'])
@login_required
def booking_summary(id):
    pending = session.get('pending_booking')
    if not pending or pending.get('resort_id') != id:
        flash("No booking in progress. Please complete the booking form first.", "warning")
        return redirect(f'/book/{id}')
    
    if request.method == 'POST':
        conn = get_db_connection()
        cursor = conn.cursor()
        error, validated = validate_and_build_pending_booking(
            cursor, id, session['user_id'], _pending_as_form(pending)
        )
        if error:
            conn.close()
            flash(error, "danger")
            return redirect(f'/book/{id}')
        
        resort_name = save_confirmed_booking(cursor, validated)
        conn.commit()
        conn.close()
        session.pop('pending_booking', None)
        flash(f"Your booking request for {resort_name} has been successfully confirmed!", "success")
        return redirect('/booking_history')
    
    return render_template('booking_summary.html', pending=pending, resort_id=id)

def _pending_as_form(pending):
    """Replay pending booking as a form-like object for re-validation on confirm."""
    pd = pending.get('purpose_details') or {}

    class PendingForm:
        def get(self, key, default=''):
            mapping = {
                'check_in': pending['check_in'],
                'check_out': pending['check_out'],
                'room_id': str(pending['room_id']),
                'package_id': pending.get('package_key', 'standard'),
                'purpose_of_stay': pending['purpose_of_stay'],
                'guest_name': pending['guest_details']['name'],
                'guest_email': pending['guest_details']['email'],
                'guest_phone': pending['guest_details'].get('phone', ''),
                'num_guests': str(pending['guest_details']['num_guests']),
                'special_requests': pending.get('special_requests') or '',
                'num_adults': str(pd.get('num_adults', '')),
                'num_children': str(pd.get('num_children', '')),
                'friends_num_guests': str(pd.get('friends_num_guests', '')),
                'company_name': pd.get('company_name', ''),
                'business_purpose': pd.get('business_purpose', ''),
                'special_arrangement': pd.get('special_arrangement', ''),
                'event_type': pd.get('event_type', ''),
                'event_attendees': str(pd.get('num_attendees', '')),
            }
            return mapping.get(key, default)

        def getlist(self, key):
            if key == 'additional_services':
                return pending.get('additional_services', [])
            return []

    return PendingForm()

@app.route('/book/<int:id>/summary/cancel')
@login_required
def cancel_booking_summary(id):
    session.pop('pending_booking', None)
    flash("Booking cancelled. No reservation was created.", "info")
    return redirect(f'/book/{id}')

# Booking history
@app.route('/booking_history')
@login_required
def booking_history():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT b.id, r.name, rm.room_type, b.check_in, b.check_out, b.status, rm.price, p.name, p.additional_price
        FROM bookings b 
        JOIN resorts r ON b.resort_id = r.id 
        JOIN rooms rm ON b.room_id = rm.id 
        LEFT JOIN packages p ON b.package_id = p.id
        WHERE b.user_id=%s
        ORDER BY b.id DESC
    """, (session['user_id'],))
    raw_data = cursor.fetchall()
    
    data = []
    for b in raw_data:
        b_id = b[0]
        # Calculate totals
        from datetime import date, datetime
        d_in = b[3] if isinstance(b[3], (date, datetime)) else datetime.strptime(str(b[3]), '%Y-%m-%d')
        d_out = b[4] if isinstance(b[4], (date, datetime)) else datetime.strptime(str(b[4]), '%Y-%m-%d')
        nights = (d_out - d_in).days
        room_price = float(b[6])
        package_price = float(b[8]) if b[8] else 0.0
        cursor.execute(
            "SELECT COALESCE(additional_services_cost, 0) FROM bookings WHERE id=%s", (b_id,)
        )
        services_cost = float(cursor.fetchone()[0] or 0)
        
        room_package_total = (room_price + package_price) * nights + services_cost
        
        cursor.execute("SELECT SUM(total_amount) FROM food_orders WHERE booking_id = %s AND status != 'Cancelled'", (b_id,))
        food_total = cursor.fetchone()[0] or 0.0
        
        cursor.execute("SELECT SUM(amount) FROM payments WHERE booking_id = %s AND status = 'Paid'", (b_id,))
        paid_amount = cursor.fetchone()[0] or 0.0
        
        has_balance = (room_package_total + float(food_total)) > float(paid_amount)
        
        # Append with payment status
        data.append(list(b) + ['Pending' if has_balance else 'Paid'])
        
    conn.close()

    return render_template('booking_history.html', bookings=data)

# Logout
@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('admin', None)
    session.pop('admin_id', None)
    session.clear()
    return redirect('/')

def ensure_default_admin():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM users WHERE email=%s AND role='admin'", ('admin@example.com',))
    default_admin = cursor.fetchone()
    if not default_admin:
        hashed_pw = generate_password_hash('admin123')
        cursor.execute(
            "INSERT INTO users(name,email,password,role) VALUES(%s,%s,%s,'admin')",
            ('Admin', 'admin@example.com', hashed_pw)
        )
        conn.commit()
    conn.close()

# Admin login
@app.route('/admin_login', methods=['GET','POST'])
def admin_login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()

        if not email or not password:
            flash("Please fill in all fields", "danger")
        elif not is_valid_email(email):
            flash("Invalid email format.", "danger")
        else:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, password FROM users WHERE email=%s AND role='admin'",
                (email,)
            )
            admin_user = cursor.fetchone()
            conn.close()

            if admin_user and check_password_hash(admin_user[1], password):
                session['admin'] = True
                session['admin_id'] = admin_user[0]
                session.permanent = True
                flash("Admin login successful!", "success")
                return redirect('/admin_dashboard')
            else:
                flash("Invalid admin credentials.", "danger")

    return render_template('admin_login.html')

# Admin dashboard
@app.route('/admin_dashboard')
@admin_required
def admin_dashboard():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get only customer users (exclude admin)
    cursor.execute("SELECT id, name, email FROM users WHERE role='user'")
    customers = cursor.fetchall()
    
    # Get all resorts
    cursor.execute("SELECT id, name, location, price FROM resorts")
    resorts = cursor.fetchall()
    
    # Get all bookings with details
    cursor.execute("""
        SELECT b.id, u.name, r.name, b.check_in, b.check_out, b.status 
        FROM bookings b 
        JOIN users u ON b.user_id = u.id 
        JOIN resorts r ON b.resort_id = r.id
    """)
    bookings = cursor.fetchall()
    
    # Calculate booking statistics
    cursor.execute("SELECT COUNT(*) FROM bookings")
    total_bookings = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM bookings WHERE status='Pending'")
    pending_bookings = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM bookings WHERE status='Approved'")
    approved_bookings = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM bookings WHERE status='Cancelled'")
    cancelled_bookings = cursor.fetchone()[0]
    
    # Calculate pending requests (pending bookings)
    pending_requests = pending_bookings
    
    # Fetch low stock items for alerts
    cursor.execute("SELECT id, item_name, quantity FROM inventory WHERE quantity < 10 ORDER BY quantity ASC")
    low_stock = cursor.fetchall()
    
    conn.close()
    
    booking_stats = {
        'total': total_bookings,
        'pending': pending_bookings,
        'approved': approved_bookings,
        'cancelled': cancelled_bookings
    }
    
    return render_template('admin_dashboard.html', users=customers, resorts=resorts, bookings=bookings, 
                          low_stock=low_stock, booking_stats=booking_stats, pending_requests=pending_requests)

# View pending requests
@app.route('/admin/requests')
@admin_required
def admin_requests():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT b.id, u.name, r.name, rm.room_type, b.check_in, b.check_out, b.status 
        FROM bookings b 
        JOIN users u ON b.user_id = u.id 
        JOIN resorts r ON b.resort_id = r.id
        JOIN rooms rm ON b.room_id = rm.id
        WHERE b.status = 'Pending'
    """)
    requests_data = cursor.fetchall()
    conn.close()
    return render_template('requests.html', requests=requests_data)

# Approve booking
@app.route('/admin/approve_booking/<int:id>')
@admin_required
def approve_booking(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Update booking status
    cursor.execute("UPDATE bookings SET status='Approved' WHERE id=%s", (id,))
    
    # Update room availability
    # Update room availability and notify user with specific resort name
    cursor.execute("""
        SELECT b.room_id, b.user_id, r.name 
        FROM bookings b 
        JOIN resorts r ON b.resort_id = r.id 
        WHERE b.id = %s
    """, (id,))
    booking_info = cursor.fetchone()
    
    if booking_info:
        room_id = booking_info[0]
        user_id = booking_info[1]
        resort_name = booking_info[2]
        
        # Decrement room availability
        cursor.execute("UPDATE rooms SET available = available - 1 WHERE id=%s AND available > 0", (room_id,))
        
        # Create personalized notification
        cursor.execute("INSERT INTO notifications (user_id, message) VALUES (%s, %s)", 
                       (user_id, f"Congratulations! Your booking for {resort_name} (ID: #{id}) has been approved."))
    
    conn.commit()
    conn.close()
    return redirect('/admin/requests')

# Reject booking
@app.route('/admin/reject_booking/<int:id>')
@admin_required
def reject_booking(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE bookings SET status='Rejected' WHERE id=%s", (id,))
    
    # Notify user with specific resort name
    cursor.execute("""
        SELECT r.name, b.user_id 
        FROM bookings b 
        JOIN resorts r ON b.resort_id = r.id 
        WHERE b.id = %s
    """, (id,))
    resort_info = cursor.fetchone()
    if resort_info:
        resort_name = resort_info[0]
        user_id = resort_info[1]
        cursor.execute("INSERT INTO notifications (user_id, message) VALUES (%s, %s)", 
                       (user_id, f"We regret to inform you that your booking for {resort_name} (ID: #{id}) has been rejected."))
    
    conn.commit()
    conn.close()
    return redirect('/admin/requests')

# Admin view booking details
@app.route('/admin/view_booking/<int:booking_id>')
@admin_required
def admin_view_booking(booking_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get detailed booking info
    cursor.execute("""
        SELECT b.id, u.name, u.email, r.name, r.location, rm.price, b.check_in, b.check_out, b.status, r.id,
               p.name, p.additional_price, rm.room_type
        FROM bookings b 
        JOIN users u ON b.user_id = u.id 
        JOIN resorts r ON b.resort_id = r.id
        JOIN rooms rm ON b.room_id = rm.id
        LEFT JOIN packages p ON b.package_id = p.id
        WHERE b.id = %s
    """, (booking_id,))
    booking = cursor.fetchone()
    
    if not booking:
        conn.close()
        return "Booking not found", 404
        
    # Get payment info
    cursor.execute("SELECT amount, status, id FROM payments WHERE booking_id = %s", (booking_id,))
    payment = cursor.fetchone()
    
    conn.close()
    
    # Calculate nights
    from datetime import datetime
    check_in = booking[6]
    check_out = booking[7]
    
    if isinstance(check_in, str):
        check_in_date = datetime.strptime(check_in, '%Y-%m-%d')
        check_out_date = datetime.strptime(check_out, '%Y-%m-%d')
    else:
        check_in_date = check_in
        check_out_date = check_out
    
    nights = (check_out_date - check_in_date).days
    
    return render_template('admin_view_booking.html', booking=booking, payment=payment, nights=nights)

# Add resort
@app.route('/add_resort', methods=['GET','POST'])
@admin_required
def add_resort():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        location = request.form.get('location', '').strip()
        price = request.form.get('price', '').strip()
        category = request.form.get('category', '').strip()
        description = request.form.get('description', '').strip()
        image = request.form.get('image', '').strip()
        
        if not name or not location or not price or not category:
            flash("Please fill in all required fields.", "danger")
            return render_template('add_resort.html')
            
        try:
            price_val = float(price)
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("INSERT INTO resorts(name,location,price,category,description,image) VALUES(%s,%s,%s,%s,%s,%s)",
                           (name,location,price_val,category,description,image))
            conn.commit()
            conn.close()
            flash("Resort added successfully!", "success")
            return redirect(url_for('manage_resorts'))
        except ValueError:
            flash("Price must be a valid number.", "danger")
        except Exception as e:
            flash(f"Error: {str(e)}", "danger")
    
    return render_template('add_resort.html')

# Manage resorts
@app.route('/manage_resorts', methods=['GET'])
@admin_required
def manage_resorts():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, location, price, category, description, image FROM resorts ORDER BY id DESC")
    resorts = cursor.fetchall()
    conn.close()
    return render_template('manage_resorts.html', resorts=resorts)

# Edit resort
@app.route('/edit_resort/<int:resort_id>', methods=['GET','POST'])
@admin_required
def edit_resort(resort_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        location = request.form.get('location', '').strip()
        price = request.form.get('price', '').strip()
        category = request.form.get('category', '').strip()
        description = request.form.get('description', '').strip()
        image = request.form.get('image', '').strip()
        
        if not name or not location or not price or not category:
            flash("Please fill in all required fields.", "danger")
            cursor.execute("SELECT id, name, location, price, category, description, image FROM resorts WHERE id=%s", (resort_id,))
            resort = cursor.fetchone()
            conn.close()
            return render_template('edit_resort.html', resort=resort)
            
        try:
            price_val = float(price)
            cursor.execute("UPDATE resorts SET name=%s, location=%s, price=%s, category=%s, description=%s, image=%s WHERE id=%s",
                           (name, location, price_val, category, description, image, resort_id))
            conn.commit()
            conn.close()
            flash("Resort updated successfully!", "success")
            return redirect(url_for('manage_resorts'))
        except ValueError:
            flash("Price must be a valid number.", "danger")
        except Exception as e:
            flash(f"Error: {str(e)}", "danger")
    
    cursor.execute("SELECT id, name, location, price, category, description, image FROM resorts WHERE id=%s", (resort_id,))
    resort = cursor.fetchone()
    conn.close()
    
    if not resort:
        flash("Resort not found.", "danger")
        return redirect(url_for('manage_resorts'))
    
    return render_template('edit_resort.html', resort=resort)

# Delete resort
@app.route('/delete_resort/<int:resort_id>', methods=['POST'])
@admin_required
def delete_resort(resort_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM resorts WHERE id=%s", (resort_id,))
        conn.commit()
        conn.close()
        flash("Resort deleted successfully!", "success")
    except Exception as e:
        flash(f"Error deleting resort: {str(e)}", "danger")
    
    return redirect(url_for('manage_resorts'))

# Manage rooms
@app.route('/admin/manage_rooms', methods=['GET','POST'])
@admin_required
def manage_rooms():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if request.method == 'POST':
        resort_id = request.form.get('resort_id')
        room_type = request.form.get('room_type', '').strip()
        price = request.form.get('price', '').strip()
        available = request.form.get('available', '').strip()
        capacity = request.form.get('capacity', '4').strip()
        
        if not resort_id or not room_type or not price or not available:
            flash("All room details are required.", "danger")
        else:
            try:
                cap_val = int(capacity) if capacity else 4
                cursor.execute(
                    "INSERT INTO rooms(resort_id, room_type, price, available, capacity) VALUES(%s, %s, %s, %s, %s)",
                    (resort_id, room_type, float(price), int(available), cap_val)
                )
                conn.commit()
                flash("Room type added successfully!", "success")
            except ValueError:
                flash("Price and availability must be valid numbers.", "danger")
            except Exception as e:
                flash(f"Database error: {str(e)}", "danger")
    
    # Get all rooms with resort names
    cursor.execute("""
        SELECT r.id, res.name, r.room_type, r.price, r.available 
        FROM rooms r 
        JOIN resorts res ON r.resort_id = res.id
    """)
    rooms_data = cursor.fetchall()
    
    # Get resorts for dropdown
    cursor.execute("SELECT id, name FROM resorts")
    resorts = cursor.fetchall()
    
    conn.close()
    return render_template('manage_rooms.html', rooms=rooms_data, resorts=resorts)

# Profile
@app.route('/profile', methods=['GET','POST'])
@login_required
def profile():
    conn = get_db_connection()
    cursor = conn.cursor()
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        
        if not name or not email:
            flash("All fields are required.", "danger")
        elif not is_valid_email(email):
            flash("Invalid email format.", "danger")
        else:
            cursor.execute("UPDATE users SET name=%s, email=%s WHERE id=%s",
                           (name, email, session['user_id']))
            conn.commit()
            flash("Profile updated successfully!", "success")
    
    cursor.execute("SELECT id, name, email, role FROM users WHERE id=%s", (session['user_id'],))
    user = cursor.fetchone()
    conn.close()
    
    return render_template('profile.html', user=user)

# Admin chat
@app.route('/admin_chat', methods=['GET','POST'])
@admin_required
def admin_chat():
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if request.method == 'POST':
        user_id = request.form['user_id']
        message = request.form['message']
        cursor.execute("INSERT INTO messages(user_id, message, sender) VALUES(%s, %s, 'admin')",
                       (user_id, message))
        conn.commit()
    
    # Get all users who have sent messages
    cursor.execute("""
        SELECT DISTINCT u.id, u.name, u.email 
        FROM users u 
        JOIN messages m ON u.id = m.user_id 
        ORDER BY u.name
    """)
    users_with_messages = cursor.fetchall()
    
    # Get selected user's messages
    selected_user_id = request.args.get('user_id')
    messages = []
    if selected_user_id:
        cursor.execute("""
            SELECT message, sender, timestamp 
            FROM messages 
            WHERE user_id=%s 
            ORDER BY timestamp ASC
        """, (selected_user_id,))
        messages = cursor.fetchall()
    
    conn.close()
    
    return render_template('admin_chat.html', users=users_with_messages, messages=messages, selected_user_id=selected_user_id)

# Payment
@app.route('/payment/<int:booking_id>', methods=['GET','POST'])
@login_required
def payment(booking_id):
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get booking details with resort and package info
    cursor.execute("""
        SELECT b.id, b.user_id, b.resort_id, b.check_in, b.check_out, b.status, 
               r.name, rm.price, p.additional_price, p.name,
               COALESCE(b.additional_services_cost, 0)
        FROM bookings b 
        JOIN resorts r ON b.resort_id = r.id 
        JOIN rooms rm ON b.room_id = rm.id
        LEFT JOIN packages p ON b.package_id = p.id
        WHERE b.id=%s AND b.user_id=%s
    """, (booking_id, session['user_id']))
    
    booking = cursor.fetchone()
    
    if not booking:
        conn.close()
        return "Booking not found", 404
    
    if request.method == 'POST':
        amount = request.form['amount']
        # In real app, process payment

        cursor.execute("INSERT INTO payments(booking_id,amount,status) VALUES(%s,%s,'Paid')",
                       (booking_id, amount))
        conn.commit()
        conn.close()
        flash("Payment successful!", "success")
        return redirect('/booking_history')

    from datetime import datetime
    check_in = booking[3]
    check_out = booking[4]
    
    if isinstance(check_in, str):
        check_in_date = datetime.strptime(check_in, '%Y-%m-%d')
        check_out_date = datetime.strptime(check_out, '%Y-%m-%d')
    else:
        check_in_date = check_in
        check_out_date = check_out
        
    nights = (check_out_date - check_in_date).days
    room_price = float(booking[7])
    package_price = float(booking[8]) if booking[8] else 0.0
    package_name = booking[9] or "None"
    
    room_total = room_price * nights
    package_total = package_price * nights
    services_total = float(booking[10]) if len(booking) > 10 else 0.0
    
    # Calculate food total (extra items)
    cursor.execute("SELECT SUM(total_amount) FROM food_orders WHERE booking_id = %s AND status != 'Cancelled'", (booking_id,))
    food_total_res = cursor.fetchone()[0]
    food_total = float(food_total_res) if food_total_res else 0.0
    
    grand_total = room_total + package_total + food_total + services_total
    
    # Check already paid
    cursor.execute("SELECT SUM(amount) FROM payments WHERE booking_id = %s AND status = 'Paid'", (booking_id,))
    already_paid_res = cursor.fetchone()[0]
    already_paid = float(already_paid_res) if already_paid_res else 0.0
    
    total_amount = grand_total - already_paid
    
    conn.close()
    
    # If already fully paid, redirect
    if total_amount <= 0:
        flash("This booking is already fully paid.", "info")
        return redirect('/booking_history')
    
    return render_template('payment.html', booking=booking, total_amount=total_amount, 
                           room_total=room_total, food_total=food_total, 
                           package_total=package_total, package_name=package_name, nights=nights,
                           services_total=services_total)

# Apply Coupon
@app.route('/apply_coupon', methods=['POST'])
@login_required
def apply_coupon():
    
    code = request.form.get('code')
    booking_id = request.form.get('booking_id')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT discount_percent FROM coupons WHERE code = %s AND valid_until >= CURDATE()", (code,))
    coupon = cursor.fetchone()
    conn.close()
    
    if coupon:
        return {"success": True, "discount": coupon[0]}
    else:
        return {"success": False, "message": "Invalid or expired coupon code"}

# View Invoice
@app.route('/invoice/<int:booking_id>')
@login_required
def view_invoice(booking_id):
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get booking details with room and package info
    cursor.execute("""
        SELECT b.id, u.name, u.email, r.name, r.location, rm.price, b.check_in, b.check_out, b.status, u.id,
               p.name, p.additional_price, rm.room_type,
               COALESCE(b.additional_services_cost, 0), b.additional_services
        FROM bookings b 
        JOIN users u ON b.user_id = u.id 
        JOIN resorts r ON b.resort_id = r.id
        JOIN rooms rm ON b.room_id = rm.id
        LEFT JOIN packages p ON b.package_id = p.id
        WHERE b.id = %s
    """, (booking_id,))
    booking = cursor.fetchone()
    
    if not booking:
        conn.close()
        return "Booking not found", 404
    
    # Check permission
    if 'user_id' in session and session['user_id'] != booking[9] and not session.get('admin'):
        conn.close()
        return "Permission denied", 403
        
    # Get payments
    cursor.execute("SELECT amount, status, created_at FROM payments WHERE booking_id = %s", (booking_id,))
    payments = cursor.fetchall()
    
    # Get food orders for this booking
    cursor.execute("SELECT id, total_amount, status, created_at FROM food_orders WHERE booking_id = %s", (booking_id,))
    food_orders = cursor.fetchall()
    
    conn.close()
    
    # Calculate nights
    check_in = booking[6]
    check_out = booking[7]
    nights = (check_out - check_in).days
    
    room_price = float(booking[5])
    package_price = float(booking[11]) if booking[11] else 0.0
    package_name = booking[10] or "Basic"
    services_total = float(booking[13]) if len(booking) > 13 else 0.0
    
    room_total = room_price * nights
    package_total = package_price * nights
    food_total = sum(float(fo[1]) for fo in food_orders if fo[2] != 'Cancelled')
    
    grand_total = room_total + package_total + food_total + services_total
    
    paid_amount = sum(float(p[0]) for p in payments if p[1] == 'Paid')
    
    # Force balance to zero and paid_amount to match grand_total if payment is confirmed
    if paid_amount >= grand_total:
        paid_amount = grand_total
        balance = 0.0
    else:
        balance = grand_total - paid_amount
    
    return render_template('invoice.html', booking=booking, nights=nights, 
                           room_total=room_total, package_total=package_total, package_name=package_name,
                           food_orders=food_orders, food_total=food_total, grand_total=grand_total,
                           paid_amount=paid_amount, balance=balance, payments=payments,
                           services_total=services_total)

# Review
@app.route('/review', methods=['GET','POST'])
@login_required
def review():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if request.method == 'POST':
        resort_id = request.form['resort_id']
        rating = request.form['rating']
        comment = request.form['comment']
        cursor.execute("INSERT INTO reviews(user_id, resort_id, rating, comment) VALUES(%s, %s, %s, %s)",
                       (session['user_id'], resort_id, rating, comment))
        conn.commit()
        flash("Thank you for your feedback! Your review has been posted.", "success")
        conn.close()
        return redirect('/review')
    
    # Fetch all reviews with user and resort info
    cursor.execute("""
        SELECT r.rating, r.comment, res.name as resort_name, u.name as user_name 
        FROM reviews r 
        JOIN resorts res ON r.resort_id = res.id 
        JOIN users u ON r.user_id = u.id 
        ORDER BY r.id DESC
    """)
    reviews = cursor.fetchall()
    
    # Fetch resorts for the dropdown
    cursor.execute("SELECT id, name FROM resorts")
    resorts_list = cursor.fetchall()
    
    conn.close()
    return render_template('review.html', reviews=reviews, resorts=resorts_list)

# Resort details
@app.route('/resort_details')
def resort_details():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM resorts")
    resorts_raw = cursor.fetchall()
    resorts = []
    for resort in resorts_raw:
        avail = get_resort_availability_stats(cursor, resort[0])
        cursor.execute(
            "SELECT ROUND(AVG(rating), 1) FROM reviews WHERE resort_id=%s",
            (resort[0],)
        )
        rating_row = cursor.fetchone()
        rating = float(rating_row[0]) if rating_row and rating_row[0] is not None else None
        resorts.append({
            'id': resort[0],
            'name': resort[1],
            'location': resort[2],
            'price': resort[3],
            'category': resort[4],
            'description': resort[5],
            'image': resort[6] if len(resort) > 6 else None,
            'availability': avail,
            'fully_booked': avail['available'] <= 0,
            'rating': rating,
        })
    conn.close()

    return render_template('resort_details.html', resorts=resorts)

# User guide (public & logged-in users only — not admins)
@app.route('/user_guide')
def user_guide():
    if session.get('admin'):
        return redirect('/admin_dashboard')
    return render_template('user_guide.html')

# Chat
@app.route('/chat', methods=['GET','POST'])
@login_required
def chat():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Validate session user_id
        if 'user_id' not in session:
            print("ERROR: No user_id in session")
            conn.close()
            return redirect('/login')
        
        user_id = session['user_id']
        print(f"DEBUG: Chat accessed by user_id={user_id}")
        
        if request.method == 'POST':
            message = request.form.get('message', '').strip()
            
            if not message:
                print("WARNING: Empty message received")
                conn.close()
                return redirect(url_for('chat'))
            
            print(f"DEBUG: User message received: {message[:50]}...")
            
            # Insert user message
            try:
                cursor.execute("INSERT INTO messages(user_id, message, sender) VALUES(%s, %s, 'user')",
                               (user_id, message))
                print("DEBUG: User message inserted successfully")
            except Exception as e:
                print(f"ERROR: Failed to insert user message: {e}")
                conn.close()
                return redirect(url_for('chat'))
            
            # Automatic response logic with improved intent detection
            msg_lower = message.lower()
            auto_reply = "I'm sorry, I couldn't understand your request. Please contact support or rephrase your question."
            
            # Priority order: Check specific intents before generic keywords
            # Cancellation
            if any(word in msg_lower for word in ['cancel', 'cancellation']):
                auto_reply = "To cancel a booking, please go to your 'Bookings' history. Cancellations are subject to our refund policy. For immediate assistance, please contact support."
            # Refund
            elif any(word in msg_lower for word in ['refund']):
                auto_reply = "Refunds are processed within 7-10 business days after cancellation. You can check your refund status in your 'Bookings' history or contact support for assistance."
            # Booking Status
            elif any(word in msg_lower for word in ['status', 'my booking', 'check booking', 'booking details']):
                auto_reply = "You can check your booking status by visiting the 'Bookings' section in your dashboard. It shows all your current and past bookings with their status."
            # Room Availability
            elif any(word in msg_lower for word in ['availability', 'available', 'check availability']):
                auto_reply = "To check room availability, use the 'Search Resorts' feature. Select your location and dates to see available rooms and their prices."
            # Food Packages
            elif any(word in msg_lower for word in ['food', 'menu', 'order', 'eat', 'dinner', 'breakfast', 'meal']):
                auto_reply = "You can order food directly to your room! Just navigate to the '🍴 Food Menu' link in the top navigation bar. Note: You must have an active booking to view the menu."
            # Room Service
            elif any(word in msg_lower for word in ['room service', 'in-room dining']):
                auto_reply = "Room service is available 24/7. You can order food directly to your room by navigating to the '🍴 Food Menu' link in the top navigation bar. Note: You must have an active booking to view the menu."
            # Spa Services
            elif any(word in msg_lower for word in ['spa', 'massage', 'wellness']):
                auto_reply = "Spa services are available at select premium resorts. You can book spa access as an additional service during checkout or contact the resort directly for availability and pricing."
            # Check-in
            elif any(word in msg_lower for word in ['check in', 'check-in']):
                auto_reply = "Standard check-in time is 2:00 PM. Early check-in is subject to availability and may incur additional charges. Please contact the resort in advance for early check-in requests."
            # Check-out
            elif any(word in msg_lower for word in ['check out', 'check-out']):
                auto_reply = "Standard check-out time is 11:00 AM. Late check-out is subject to availability and may incur additional charges. Please contact the resort reception for late check-out requests."
            # Contact Support
            elif any(word in msg_lower for word in ['support', 'help', 'customer service']):
                auto_reply = "For immediate assistance, please call +1-800-RESORT or email support@resortbooking.com. Our support team is available 24/7 to help you."
            # Booking Instructions
            elif any(word in msg_lower for word in ['book', 'reserve', 'reservation', 'how to book']):
                auto_reply = "To book a room, please navigate to the 'Search Resorts' section, select your desired location, choose your dates, and click 'Check Availability'. Select a room and complete the booking process."
            # Greetings
            elif any(word in msg_lower for word in ['hello', 'hi', 'hey', 'good morning', 'good afternoon', 'good evening']):
                auto_reply = "Hello there! Welcome to Resort Booking Support. How can we help make your stay better?"
            # Price Information
            elif any(word in msg_lower for word in ['price', 'cost', 'rate', 'pricing']):
                auto_reply = "You can view the exact prices for each resort and room type by searching for your desired location and dates. Prices vary based on room type, season, and availability."
            # Location Information
            elif any(word in msg_lower for word in ['location', 'where', 'address']):
                auto_reply = "You can find resort locations by using the 'Search Resorts' feature. Each resort listing includes its location and address details."
            
            print(f"DEBUG: Auto-reply generated: {auto_reply[:50]}...")
            
            # Insert auto-reply
            try:
                cursor.execute("INSERT INTO messages(user_id, message, sender) VALUES(%s, %s, 'admin')",
                               (user_id, auto_reply))
                print("DEBUG: Auto-reply inserted successfully")
            except Exception as e:
                print(f"ERROR: Failed to insert auto-reply: {e}")
                conn.close()
                return redirect(url_for('chat'))
            
            conn.commit()
            print("DEBUG: Transaction committed successfully")
            conn.close()
            
            # POST-Redirect-GET pattern to prevent stale data
            return redirect(url_for('chat'))
        
        # GET request - fetch messages
        cursor.execute(
            """
            SELECT message, sender, timestamp
            FROM messages
            WHERE user_id=%s
            ORDER BY id ASC
            """,
            (user_id,)
        )
        messages = cursor.fetchall()
        
        print(f"DEBUG: Retrieved {len(messages)} messages")
        if messages:
            print("DEBUG: Latest message:", messages[-1])
        
        conn.close()
        
        return render_template('chat.html', messages=messages)
        
    except Exception as e:
        print("CHAT ERROR:", e)
        raise

# Room service
@app.route('/room_service', methods=['GET','POST'])
@login_required
def room_service():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if request.method == 'POST':
        booking_id = request.form['booking_id']
        service_type = request.form['service_type']
        instructions = request.form['instructions']
        cursor.execute("INSERT INTO room_service_requests(booking_id, service_type, instructions) VALUES(%s, %s, %s)",
                       (booking_id, service_type, instructions))
        conn.commit()
    
    # Get user's bookings for the dropdown
    cursor.execute("SELECT id FROM bookings WHERE user_id=%s", (session['user_id'],))
    user_bookings = cursor.fetchall()
    
    # Get user's service requests
    cursor.execute("""
        SELECT rsr.id, rsr.booking_id, rsr.service_type, rsr.instructions, rsr.status 
        FROM room_service_requests rsr 
        JOIN bookings b ON rsr.booking_id = b.id 
        WHERE b.user_id=%s 
        ORDER BY rsr.created_at DESC
    """, (session['user_id'],))
    requests = cursor.fetchall()
    conn.close()
    
    return render_template('room_service.html', requests=requests, user_bookings=user_bookings)

# Inventory
@app.route('/inventory', methods=['GET','POST'])
@admin_required
def inventory():
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if request.method == 'POST':
        item_name = request.form['item_name']
        category = request.form['category']
        quantity = request.form['quantity']
        price = request.form['price']
        cursor.execute("INSERT INTO inventory(item_name, category, quantity, price) VALUES(%s, %s, %s, %s)",
                       (item_name, category, quantity, price))
        conn.commit()
    
    cursor.execute("SELECT id, item_name, category, quantity, price FROM inventory ORDER BY item_name")
    inventory_items = cursor.fetchall()
    conn.close()
    
    return render_template('inventory.html', inventory=inventory_items)

@app.route('/edit_inventory/<int:id>', methods=['POST'])
@admin_required
def edit_inventory(id):
    item_name = request.form.get('item_name', '').strip()
    category = request.form.get('category', '').strip()
    quantity = request.form.get('quantity', '').strip()
    price = request.form.get('price', '').strip()
    
    if not item_name or not category or not quantity or not price:
        flash("All inventory fields are required.", "danger")
        return redirect('/inventory')
        
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE inventory SET item_name=%s, category=%s, quantity=%s, price=%s WHERE id=%s",
                       (item_name, category, int(quantity), float(price), id))
        conn.commit()
        conn.close()
        flash("Inventory item updated.", "success")
    except ValueError:
        flash("Quantity and Price must be valid numbers.", "danger")
    except Exception as e:
        flash(f"Error: {str(e)}", "danger")
        
    return redirect('/inventory')

@app.route('/delete_inventory/<int:id>')
@admin_required
def delete_inventory(id):
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM inventory WHERE id=%s", (id,))
    conn.commit()
    conn.close()
    return redirect('/inventory')

# Analytics Dashboard (Admin)
@app.route('/admin/analytics')
@admin_required
def admin_analytics():
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Revenue by Month
    cursor.execute("""
        SELECT DATE_FORMAT(created_at, '%b %Y') as month, SUM(amount) as revenue 
        FROM payments 
        WHERE status = 'Paid' 
        GROUP BY month 
        ORDER BY MIN(created_at) ASC
    """)
    res = cursor.fetchall()
    revenue_data = [{'month': r[0], 'revenue': float(r[1])} for r in res]
    
    # Most popular resorts
    cursor.execute("""
        SELECT r.name, COUNT(b.id) as bookings 
        FROM resorts r 
        LEFT JOIN bookings b ON r.id = b.resort_id 
        GROUP BY r.name 
        ORDER BY bookings DESC 
        LIMIT 5
    """)
    popular_resorts = cursor.fetchall()
    
    # Booking status breakdown
    cursor.execute("SELECT status, COUNT(*) FROM bookings GROUP BY status")
    res_status = cursor.fetchall()
    status_breakdown = [{'status': s[0], 'count': s[1]} for s in res_status]
    
    # Inventory status
    cursor.execute("""
        SELECT item_name, quantity 
        FROM inventory 
        WHERE quantity < 10 
        ORDER BY quantity ASC 
        LIMIT 5
    """)
    low_stock = cursor.fetchall()

    conn.close()
    return render_template('analytics.html', 
                           revenue_data=revenue_data, 
                           popular_resorts=popular_resorts,
                           status_breakdown=status_breakdown,
                           low_stock=low_stock)

# View all food orders (Admin)
@app.route('/admin/orders')
@admin_required
def admin_orders():
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT fo.id, u.name, fo.booking_id, fo.total_amount, fo.status, fo.created_at 
        FROM food_orders fo
        JOIN users u ON fo.user_id = u.id
        ORDER BY fo.created_at DESC
    """)
    orders = cursor.fetchall()
    conn.close()
    return render_template('admin_orders.html', orders=orders)

# Update order status
@app.route('/admin/update_order_status/<int:order_id>/<string:status>')
@admin_required
def update_order_status(order_id, status):
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE food_orders SET status = %s WHERE id = %s", (status, order_id))
    
    # Notify user about order status change
    cursor.execute("SELECT user_id FROM food_orders WHERE id = %s", (order_id,))
    user_id = cursor.fetchone()[0]
    cursor.execute("INSERT INTO notifications (user_id, message) VALUES (%s, %s)", 
                   (user_id, f"Your food order #{order_id} is now {status}."))
    
    conn.commit()
    conn.close()
    return redirect('/admin/orders')


# Food Menu
@app.route('/menu')
@login_required
def menu():
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check if user has an approved booking
    cursor.execute("SELECT COUNT(*) FROM bookings WHERE user_id = %s AND status = 'Approved'", (session['user_id'],))
    has_booking = cursor.fetchone()[0] > 0
    
    if not has_booking:
        conn.close()
        flash("The food menu is only available to guests with an approved booking. Please book a room first.")
        return redirect('/dashboard')
        
    cursor.execute("SELECT id, item_name, category, quantity, price FROM inventory WHERE category IN ('Food', 'Beverage') AND quantity > 0")
    menu_items = cursor.fetchall()
    conn.close()
    
    return render_template('menu.html', menu_items=menu_items)

# Add to Cart
@app.route('/add_to_cart/<int:item_id>')
@login_required
def add_to_cart(item_id):
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM bookings WHERE user_id = %s AND status = 'Approved'", (session['user_id'],))
    has_booking = cursor.fetchone()[0] > 0
    conn.close()
    
    if not has_booking:
        flash("You must have an approved booking to add items to the cart.")
        return redirect('/dashboard')
    
    if 'cart' not in session:
        session['cart'] = {}
    
    cart = session.get('cart', {})
    item_id_str = str(item_id)
    
    if item_id_str in cart:
        cart[item_id_str] += 1
    else:
        cart[item_id_str] = 1
    
    session['cart'] = cart
    return redirect('/menu')

# View Cart
@app.route('/cart')
@login_required
def view_cart():
    
    cart = session.get('cart', {})
    if not cart:
        return render_template('cart.html', cart_items=[], total_amount=0)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cart_items = []
    total_amount = 0
    
    for item_id, quantity in cart.items():
        cursor.execute("SELECT id, item_name, price FROM inventory WHERE id = %s", (item_id,))
        item = cursor.fetchone()
        if item:
            item_total = float(item[2]) * quantity
            total_amount += item_total
            cart_items.append({
                'id': item[0],
                'name': item[1],
                'price': float(item[2]),
                'quantity': quantity,
                'total': item_total
            })
    
    # Get user bookings for selection
    cursor.execute("SELECT id FROM bookings WHERE user_id = %s AND status = 'Approved'", (session['user_id'],))
    bookings = cursor.fetchall()
    
    conn.close()
    return render_template('cart.html', cart_items=cart_items, total_amount=total_amount, bookings=bookings)

# Place Order
@app.route('/place_food_order', methods=['POST'])
@login_required
def place_food_order():
    
    booking_id = request.form.get('booking_id')
    cart = session.get('cart', {})
    
    if not cart:
        return redirect('/menu')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Calculate total
    total_amount = 0
    order_data = []
    
    for item_id, quantity in cart.items():
        cursor.execute("SELECT id, item_name, price, quantity FROM inventory WHERE id = %s", (item_id,))
        item = cursor.fetchone()
        if item:
            if item[3] < int(quantity):
                conn.close()
                flash(f"Error: Not enough stock for {item[1]}. Only {item[3]} left.", "danger")
                return redirect('/cart')
            total_amount += float(item[2]) * int(quantity)
            order_data.append((item[0], int(quantity), float(item[2]), item[1]))
            
    # Create order
    cursor.execute("INSERT INTO food_orders (user_id, booking_id, total_amount) VALUES (%s, %s, %s)",
                   (session['user_id'], booking_id, total_amount))
    order_id = cursor.lastrowid
    
    # Create order items and update inventory
    for item_id, qty, price, item_name in order_data:
        cursor.execute("INSERT INTO order_items (order_id, inventory_id, quantity, price_at_time) VALUES (%s, %s, %s, %s)",
                       (order_id, item_id, qty, price))
        cursor.execute("UPDATE inventory SET quantity = quantity - %s WHERE id = %s", (qty, item_id))
    
    # Notify user about the successful order
    cursor.execute("INSERT INTO notifications (user_id, message) VALUES (%s, %s)", 
                   (session['user_id'], f"Your food order has been placed successfully. Total: ₹{total_amount:.2f}"))

    conn.commit()
    conn.close()
    
    session.pop('cart', None)
    flash(f"Success! Your order for {len(order_data)} items has been placed. Inventory has been updated.", "success")
    return redirect('/dashboard')

# Cancel booking
@app.route('/cancel_booking/<int:booking_id>')
@login_required
def cancel_booking(booking_id):
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE bookings SET status='Cancelled' WHERE id=%s AND user_id=%s",
                   (booking_id, session['user_id']))
    conn.commit()
    conn.close()
    
    return redirect('/booking_history')

# Get Notifications
@app.route('/notifications')
@login_required
def get_notifications():
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, message, is_read, created_at FROM notifications WHERE user_id = %s ORDER BY created_at DESC LIMIT 5", (session['user_id'],))
    notes = cursor.fetchall()
    
    # Count unread
    cursor.execute("SELECT COUNT(*) FROM notifications WHERE user_id = %s AND is_read = FALSE", (session['user_id'],))
    unread_count = cursor.fetchone()[0]
    
    conn.close()
    
    formatted_notes = []
    for n in notes:
        formatted_notes.append({
            'id': n[0],
            'message': n[1],
            'is_read': bool(n[2]),
            'time': n[3].strftime('%d %b, %H:%M') if n[3] else ''
        })
    
    return {"success": True, "notifications": formatted_notes, "unread_count": unread_count}

# Mark Notifications as Read
@app.route('/mark_notifications_read', methods=['POST'])
@login_required
def mark_notifications_read():
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE notifications SET is_read = TRUE WHERE user_id = %s", (session['user_id'],))
    conn.commit()
    conn.close()
    return {"success": True}

# Run
if __name__ == '__main__':
    ensure_default_admin()
    ensure_booking_columns()
    app.run(debug=True)