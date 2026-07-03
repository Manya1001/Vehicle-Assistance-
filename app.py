from flask import Flask, render_template, request, redirect, session, jsonify, flash
import mysql.connector
from geopy.geocoders import Nominatim
import datetime

geolocator = Nominatim(user_agent="vehicle_app")
app = Flask(__name__)
app.secret_key = "secret123"

# ---------------- DB CONNECTION ----------------
def get_db_connection():
    try:
        return mysql.connector.connect(
            host="localhost",
            user="root",
            password="",
            database="vehicle_rescue_system",
            autocommit=True,
            connection_timeout=30
        )
    except mysql.connector.Error as err:
        print(f"Database connection error: {err}")
        return None

# ---------------- HOME ----------------
@app.route('/')
def home():
    return redirect('/login')


# ---------------- REGISTER ----------------
@app.route('/register', methods=['GET','POST'])
def register():
    msg = ""
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role')

        db = get_db_connection()
        if db:
            cursor = db.cursor(buffered=True)
            try:
                cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
                if cursor.fetchone():
                    msg = "Email already exists!"
                else:
                    cursor.execute(
                        "INSERT INTO users (username,email,password,role) VALUES (%s,%s,%s,%s)",
                        (username,email,password,role)
                    )
                    db.commit()
                    return redirect('/login')
            finally:
                cursor.close()
                db.close()

    return render_template('register.html', msg=msg)


# ---------------- LOGIN ----------------
@app.route('/login', methods=['GET','POST'])
def login():
    msg = ""

    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        role = request.form.get('role')

        # Debug: Print values for debugging
        print(f"DEBUG: Login attempt - Username: '{username}', Password: '{password}', Role: '{role}'")

        db = get_db_connection()
        if db:
            cursor = db.cursor(buffered=True)
            try:
                # Check table structure first
                cursor.execute("DESCRIBE users")
                table_structure = cursor.fetchall()
                print(f"DEBUG: Users table structure: {table_structure}")

                # Check if service provider exists
                cursor.execute("SELECT * FROM users WHERE role='service_provider'")
                providers = cursor.fetchall()
                print(f"DEBUG: Service providers in database: {providers}")

                # Execute login query
                cursor.execute(
                    "SELECT * FROM users WHERE username=%s AND password=%s AND role=%s",
                    (username,password,role)
                )
                user = cursor.fetchone()
                print(f"DEBUG: Login query result: {user}")

                if user:
                    session['id'] = user[0]
                    session['name'] = user[1]
                    session['role'] = user[4]
                    print(f"DEBUG: Login successful - User ID: {user[0]}, Name: {user[1]}, Role: {user[4]}")

                    if role == "admin":
                        return redirect('/admin_dashboard')
                    elif role == "service_provider":
                        return redirect('/provider_dashboard')
                    else:
                        return redirect('/user_dashboard')
                else:
                    msg = "Invalid username, password, or role"
                    print(f"DEBUG: Login failed - No matching user found")
            except mysql.connector.Error as e:
                msg = f"Database error: {str(e)}"
                print(f"DEBUG: Database error: {e}")
            finally:
                cursor.close()
                db.close()
        else:
            msg = "Database connection failed"
            print("DEBUG: Could not connect to database")

    return render_template('login.html', msg=msg)


# ---------------- SERVICE PROVIDER REGISTRATION ----------------
@app.route('/register_provider', methods=['GET','POST'])
def register_provider():
    msg = ""
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        phone = request.form.get('phone', '')
        
        print(f"DEBUG: Provider registration - Username: '{username}', Email: '{email}', Phone: '{phone}'")
        
        db = get_db_connection()
        if db:
            cursor = db.cursor(buffered=True)
            try:
                # Check if username already exists
                cursor.execute("SELECT * FROM users WHERE username=%s", (username,))
                if cursor.fetchone():
                    msg = "Username already exists!"
                    print(f"DEBUG: Username '{username}' already exists")
                else:
                    # Check if email already exists
                    cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
                    if cursor.fetchone():
                        msg = "Email already exists!"
                        print(f"DEBUG: Email '{email}' already exists")
                    else:
                        # Insert new service provider
                        cursor.execute("""
                            INSERT INTO users (username, email, password, role, phone) 
                            VALUES (%s, %s, %s, %s, %s)
                        """, (username, email, password, 'service_provider', phone))
                        db.commit()
                        print(f"DEBUG: Service provider '{username}' registered successfully")
                        flash("Service provider registration successful! Please login.")
                        return redirect('/login')
            except mysql.connector.Error as e:
                msg = f"Registration error: {str(e)}"
                print(f"DEBUG: Registration error: {e}")
            finally:
                cursor.close()
                db.close()
        else:
            msg = "Database connection failed"
            print("DEBUG: Could not connect to database for registration")
    
    return render_template('register_provider.html', msg=msg)


# ---------------- SERVICE PROVIDER DASHBOARD ----------------
@app.route('/provider_dashboard')
def provider_dashboard():
    if 'role' not in session or session['role'] != 'service_provider':
        return redirect('/login')

    db = get_db_connection()
    rows = []
    if db:
        cursor = db.cursor(buffered=True)
        try:
            # Try with phone column first
            try:
                cursor.execute("""
                    SELECT requests.id, users.username, users.phone, requests.problem,
                           requests.location, requests.cost, requests.status, requests.created_at
                    FROM requests
                    JOIN users ON users.id = requests.user_id
                    WHERE requests.status IN ('Pending', 'In Progress')
                    ORDER BY requests.created_at DESC
                """)
                rows = cursor.fetchall()
            except mysql.connector.Error as e:
                # If phone column doesn't exist, use alternative query
                cursor.execute("""
                    SELECT requests.id, users.username, '' as phone, requests.problem,
                           requests.location, requests.cost, requests.status, requests.created_at
                    FROM requests
                    JOIN users ON users.id = requests.user_id
                    WHERE requests.status IN ('Pending', 'In Progress')
                    ORDER BY requests.created_at DESC
                """)
                rows = cursor.fetchall()
        finally:
            cursor.close()
            db.close()
    data = []

    for row in rows:
        coordinates = row[4]
        try:
            lat, lon = coordinates.split(",")
            full_location = get_address(lat, lon)
        except:
            full_location = "Location Not Found"

        data.append({
            "id": row[0],
            "username": row[1],
            "phone": row[2],
            "problem": row[3],
            "location": full_location,
            "coordinates": coordinates,
            "cost": row[5],
            "status": row[6],
            "created_at": row[7]
        })

    return render_template('provider_dashboard.html', data=data)

# ---------------- USER DASHBOARD ----------------
@app.route('/user_dashboard')
def user_dashboard():
    if 'id' not in session:
        return redirect('/login')

    return render_template('user_dashboard.html')


# ---------------- SEND REQUEST ----------------
@app.route('/request', methods=['POST'])
def request_help():
    if 'id' not in session:
        return redirect('/login')

    problem = request.form.get('problem')
    problem_description = request.form.get('problem_description', '')
    vehicle_type = request.form.get('vehicle_type')
    vehicle_number = request.form.get('vehicle_number')
    location = request.form.get('location')

    if not location:
        return "❌ Please allow location!"

    # PRICE LIST
    price_list = {
        "🚨 Engine Stopped": 3000,
        "🛞 Tyre Burst": 800,
        "❌ Brake Failure": 2500,
        "🔥 Overheating": 1800,
        "🔋 Battery Dead": 2000,
        "⚙️ Gear Issue": 3500,
        "🛢️ Oil Leakage": 1200,
        "⛽ Fuel Suddenly Empty": 300,
        "🔌 Electrical Failure": 1500,
        "🛞 Steering Problem": 2000
    }

    cost = price_list.get(problem, 1000)

    db = get_db_connection()
    if db:
        cursor = db.cursor(buffered=True)
        try:
            cursor.execute(
                """INSERT INTO requests 
                (user_id, vehicle_type, vehicle_number, problem, problem_description, location, status, cost) 
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                (session['id'], vehicle_type, vehicle_number, problem, problem_description, location, "Pending", cost)
            )
            db.commit()
        finally:
            cursor.close()
            db.close()

    return redirect('/status')


# ---------------- ADMIN DASHBOARD ----------------
# ---------------- ADMIN DASHBOARD ----------------
@app.route('/admin_dashboard')
def admin_dashboard():

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login')

    db = get_db_connection()
    if db:
        cursor = db.cursor(buffered=True)
        try:
            cursor.execute("""
                SELECT requests.id, users.username, requests.vehicle_number, requests.problem,
                       requests.location, requests.cost, requests.status
                FROM requests
                JOIN users ON users.id = requests.user_id
            """)
            rows = cursor.fetchall()
        finally:
            cursor.close()
            db.close()

    data = []

    for row in rows:

        coordinates = row[3]

        try:
            lat, lon = coordinates.split(",")

            full_location = get_address(lat, lon)

        except:
            full_location = "Location Not Found"

        data.append({
            "id": row[0],
            "username": row[1],
            "problem": row[2],
            "location": full_location,
            "coordinates": coordinates,
            "cost": row[4],
            "status": row[5]
        })

    return render_template('admin_dashboard.html', data=data)

# ---------------- COMPLETE REQUEST ----------------
@app.route('/finish', methods=['POST'])
def finish():
    req_id = request.form.get('id')

    db = get_db_connection()
    if db:
        cursor = db.cursor(buffered=True)
        try:
            cursor.execute(
                "UPDATE requests SET status='Completed' WHERE id=%s",
                (req_id,)
            )
            db.commit()
        finally:
            cursor.close()
            db.close()

    return redirect('/admin_dashboard')


# ---------------- USER STATUS ----------------
@app.route('/status')
def status():

    if 'id' not in session:
        return redirect('/login')

    db = get_db_connection()
    if db:
        cursor = db.cursor(buffered=True)
        try:
            cursor.execute("""
                SELECT problem, status, cost
                FROM requests
                WHERE user_id=%s
                ORDER BY id DESC
            """, (session['id'],))
            data = cursor.fetchall()
        finally:
            cursor.close()
            db.close()

    return render_template('status.html', data=data)


@app.route('/start_work', methods=['POST'])
def start_work():
    req_id = request.form.get('id')
    
    db = get_db_connection()
    if db:
        cursor = db.cursor(buffered=True)
        try:
            cursor.execute(
                "UPDATE requests SET status='In Progress', started_at=%s WHERE id=%s",
                (datetime.datetime.now(), req_id)
            )
            db.commit()
        finally:
            cursor.close()
            db.close()

    return redirect('/provider_dashboard')

@app.route('/complete_request', methods=['POST'])
def complete_request():
    req_id = request.form.get('id')
    
    db = get_db_connection()
    if db:
        cursor = db.cursor(buffered=True)
        try:
            cursor.execute(
                "UPDATE requests SET status='Completed', completed_at=%s WHERE id=%s",
                (datetime.datetime.now(), req_id)
            )
            db.commit()
        finally:
            cursor.close()
            db.close()

    return redirect('/provider_dashboard')

# ---------------- PAYMENT ROUTES ----------------
@app.route('/payment_methods')
def payment_methods():
    if 'id' not in session:
        return redirect('/login')
    
    # Get the latest completed request for this user
    db = get_db_connection()
    request_data = None
    if db:
        cursor = db.cursor(buffered=True)
        try:
            try:
                cursor.execute("""
                    SELECT id, cost, problem FROM requests 
                    WHERE user_id=%s AND status='Completed' AND payment_status='Pending'
                    ORDER BY id DESC LIMIT 1
                """, (session['id'],))
                request_data = cursor.fetchone()
            except mysql.connector.Error as e:
                # If payment_status column doesn't exist, use alternative query
                cursor.execute("""
                    SELECT id, cost, problem FROM requests 
                    WHERE user_id=%s AND status='Completed'
                    ORDER BY id DESC LIMIT 1
                """, (session['id'],))
                request_data = cursor.fetchone()
        finally:
            cursor.close()
            db.close()
    
    if not request_data:
        return redirect('/user_dashboard')
    
    return render_template('payment_methods.html', request=request_data)

@app.route('/payment_detail/<method>')
def payment_detail(method):
    if 'id' not in session:
        return redirect('/login')
    
    db = get_db_connection()
    request_data = None
    if db:
        cursor = db.cursor(buffered=True)
        try:
            cursor.execute("""
                SELECT id, cost, problem FROM requests 
                WHERE user_id=%s AND status='Completed' AND payment_status='Pending'
                ORDER BY id DESC LIMIT 1
            """, (session['id'],))
            request_data = cursor.fetchone()
        finally:
            cursor.close()
            db.close()
    
    if not request_data:
        return redirect('/user_dashboard')
    
    return render_template('payment_detail.html', method=method, request=request_data)

@app.route('/process_payment', methods=['POST'])
def process_payment():
    if 'id' not in session:
        return redirect('/login')
    
    payment_method = request.form.get('payment_method')
    req_id = request.form.get('request_id')
    
    # Update payment status
    db = get_db_connection()
    if db:
        cursor = db.cursor(buffered=True)
        try:
            cursor.execute("""
                UPDATE requests SET payment_status='Paid', payment_method=%s, paid_at=%s
                WHERE id=%s AND user_id=%s
            """, (payment_method, datetime.datetime.now(), req_id, session['id']))
            db.commit()
        finally:
            cursor.close()
            db.close()
    
    return redirect('/thank_you')

@app.route('/thank_you')
def thank_you():
    if 'id' not in session:
        return redirect('/login')
    
    return render_template('thank_you.html')

@app.route('/submit_feedback', methods=['POST'])
def submit_feedback():
    if 'id' not in session:
        return redirect('/login')
    
    rating = request.form.get('rating')
    feedback_text = request.form.get('feedback')
    
    db = get_db_connection()
    if db:
        cursor = db.cursor(buffered=True)
        try:
            cursor.execute("""
                INSERT INTO feedback (user_id, rating, feedback_text, created_at)
                VALUES (%s, %s, %s, %s)
            """, (session['id'], rating, feedback_text, datetime.datetime.now()))
            db.commit()
        finally:
            cursor.close()
            db.close()
    
    return jsonify({"success": True})

@app.route('/check_payment_status')
def check_payment_status():
    if 'id' not in session:
        return jsonify({"show": False})
    
    db = get_db_connection()
    result = None
    if db:
        cursor = db.cursor(buffered=True)
        try:
            try:
                cursor.execute("""
                    SELECT id, cost FROM requests 
                    WHERE user_id=%s AND status='Completed' AND payment_status='Pending'
                    ORDER BY id DESC LIMIT 1
                """, (session['id'],))
                result = cursor.fetchone()
            except mysql.connector.Error as e:
                # If payment_status column doesn't exist, use alternative query
                cursor.execute("""
                    SELECT id, cost FROM requests 
                    WHERE user_id=%s AND status='Completed'
                    ORDER BY id DESC LIMIT 1
                """, (session['id'],))
                result = cursor.fetchone()
        finally:
            cursor.close()
            db.close()
    
    if result:
        return jsonify({"show": True, "amount": result[1], "req_id": result[0]})
    else:
        return jsonify({"show": False})


# ---------------- LOGOUT ----------------
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

@app.route('/delete_request', methods=['POST'])
def delete_request():
    req_id = request.form.get('id')

    db = get_db_connection()
    if db:
        cursor = db.cursor(buffered=True)
        try:
            cursor.execute("DELETE FROM requests WHERE id=%s", (req_id,))
            db.commit()
        finally:
            cursor.close()
            db.close()

    return redirect('/admin_dashboard')
def get_address(lat, lon):
    try:
        location = geolocator.reverse(f"{lat}, {lon}")
        return location.address
    except:
        return "Location Not Found"


# ---------------- RUN ----------------
if __name__ == '__main__':
    app.run(debug=True)