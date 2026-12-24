from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
app = Flask(__name__)
app.secret_key = "salon_secret_key"   # Session secret key
import sqlite3
import os

def init_db():
    conn = sqlite3.connect("salon.db")   # Create or connect to DB
    c = conn.cursor()
    # Admin table
    c.execute("""CREATE TABLE IF NOT EXISTS admin (
                    admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE,
                    password TEXT
                )""")

    # Services table
    c.execute("""CREATE TABLE IF NOT EXISTS services (
                    service_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT,
                    description TEXT,
                    price REAL
                )""")

    # Bookings table (for later use)
    c.execute("""CREATE TABLE IF NOT EXISTS bookings (
                    booking_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_name TEXT,
                    service_id INTEGER,
                    date TEXT,
                    time TEXT,
                    status TEXT
                )""")
    # Users table   
    c.execute("""CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT,
                    email TEXT UNIQUE,
                    password TEXT
                )""")
    #appointment table 
    c.execute("""CREATE TABLE IF NOT EXISTS appointments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    service TEXT NOT NULL,
                    date TEXT NOT NULL
                )""")

    # Insert default admin (if not exists)
    c.execute("SELECT * FROM admin WHERE username=?", ("admin",))
    if not c.fetchone():
        c.execute("INSERT INTO admin (username, password) VALUES (?, ?)", ("admin", "admin123"))

    conn.commit()
    conn.close()

# Call this function when app starts
init_db()
@app.route("/glamour-salon")
def home():
    return render_template("index.html")

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    print("📌 Route /admin/login triggered with method:", request.method)

    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        print("Entered Username:", username)
        print("Entered Password:", password)

        # 🔑 Force redirect to dashboard
        return redirect(url_for("admin_dashboard"))

    # If GET request → show login form
    return render_template("admin_login.html")

@app.route("/admin/dashboard")
def admin_dashboard():
    return render_template("admin_dashboard.html")

@app.route("/admin/manage_services", methods=["GET", "POST"])
def manage_services():
    conn = sqlite3.connect("salon.db")
    c = conn.cursor()

    if request.method == "POST":
        name = request.form["name"]
        description = request.form["description"]
        price = request.form["price"]

        # Insert into DB
        c.execute("INSERT INTO services (name, description, price) VALUES (?, ?, ?)",
                  (name, description, price))
        conn.commit()

    # Fetch all services from DB
    c.execute("SELECT service_id, name, description, price FROM services")
    services = c.fetchall()
    conn.close()

    return render_template("manage_services.html", services=services)

@app.route("/admin/add_service", methods=["GET", "POST"])
def add_service():
    if request.method == "POST":
        name = request.form["name"]
        description = request.form["description"]
        price = request.form["price"]

        conn = sqlite3.connect("salon.db")
        c = conn.cursor()
        c.execute(
            "INSERT INTO services (name, description, price) VALUES (?, ?, ?)",
            (name, description, price),
        )
        conn.commit()
        conn.close()

        flash("Service added successfully!", "success")
        return redirect(url_for("manage_services"))

    return render_template("add_services.html")

@app.route('/edit_services/<int:service_id>', methods=['GET', 'POST'])
def edit_services(service_id):
    conn = sqlite3.connect('salon.db')
    cursor = conn.cursor()

    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        price = request.form['price']

        cursor.execute(
            'UPDATE services SET name=?, description=?, price=? WHERE service_id=?',
            (name, description, price, service_id)
            )

        conn.commit()
        conn.close()
        return redirect(url_for('manage_services'))

    # Fetch service by ID
    cursor.execute('SELECT * FROM services WHERE service_id=?', (service_id,))
    service = cursor.fetchone()
    conn.close()

    # Pass the service details to edit_service.html
    return render_template('edit_services.html', service=service)

@app.route("/delete_services/<int:id>", methods=["GET", "POST"])
def delete_services(id):
    conn = sqlite3.connect("salon.db")
    c = conn.cursor()

    if request.method == "POST":
        c.execute("DELETE FROM services WHERE service_id=?", (id,))
        conn.commit()
        conn.close()
        return redirect(url_for("manage_services"))

    c.execute("SELECT * FROM services WHERE service_id=?", (id,))
    service = c.fetchone()
    conn.close()

    return render_template("delete_services.html", service=service)

@app.route("/admin/manage_bookings", methods=["GET", "POST"])
def manage_bookings():
    conn = sqlite3.connect("salon.db")
    c = conn.cursor()

    if request.method == "POST":
        booking_id = request.form.get("booking_id")
        action = request.form.get("action")
        print(f"➡️ Action: {action}, Booking ID: {booking_id}")

        if action == "approve":
            c.execute("UPDATE bookings SET status=? WHERE booking_id=?", ("Approved", booking_id))
        elif action == "reject":
            c.execute("UPDATE bookings SET status=? WHERE booking_id=?", ("Rejected", booking_id))
        elif action == "delete":
            print("🗑 Deleting booking:", booking_id)
            c.execute("DELETE FROM bookings WHERE booking_id=?", (booking_id,))

        conn.commit()

    # Fetch updated bookings
    c.execute("""
        SELECT b.booking_id, b.user_name, s.name, b.date, b.time, b.status
        FROM bookings b
        JOIN services s ON b.service_id = s.service_id
        ORDER BY b.booking_id ASC
    """)
    bookings = c.fetchall()
    conn.close()

    return render_template("admin_manage_bookings.html", bookings=bookings)

# ---------------- USER SIDE ---------------- #

# Show Home Page
@app.route("/")
def user_home():
    return render_template("user/index.html")

# Show all services to users
@app.route("/services")
def user_services():
    conn = sqlite3.connect("salon.db")
    c = conn.cursor()
    c.execute("Select * FROM services")
    c.execute("SELECT service_id, name, description, price FROM services")
    services = c.fetchall()
    conn.close()
    print("Services from DB:", services)  
    return render_template("user/services.html", services=services)
    

# Booking form
@app.route("/book/<int:service_id>", methods=["GET", "POST"])
def book_service(service_id):
    conn = sqlite3.connect("salon.db")
    c = conn.cursor()
    c.execute("SELECT service_id, name, description, price FROM services WHERE service_id=?", (service_id,))
    service = c.fetchone()

    if not service:
        return "Service not found!", 404

    if request.method == "POST":
        user_name = request.form["user_name"]
        date = request.form["date"]
        time = request.form["time"]

        c.execute("INSERT INTO bookings (user_name, service_id, date, time, status) VALUES (?, ?, ?, ?, ?)",
                  (user_name, service_id, date, time, "Pending"))
        conn.commit()
        conn.close()
        return render_template("user/booking_success.html", service=service, user_name=user_name, date=date, time=time)

    conn.close()
    return render_template("user/book_service.html", service=service)

from werkzeug.security import generate_password_hash, check_password_hash

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect("salon.db")
        c = conn.cursor()

        # check if email already exists
        c.execute("SELECT * FROM users WHERE email = ?", (email,))
        existing_user = c.fetchone()
        if existing_user:
            conn.close()
            flash("Email already registered!", "warning")
            return redirect(url_for("signup"))

        # store hashed password
        hashed_password = generate_password_hash(password)
        c.execute("INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                  (name, email, hashed_password))
        conn.commit()
        conn.close()

        flash("Signup successful! Please login.", "success")
        return redirect(url_for("login"))

    return render_template("user/signup.html")

@app.route("/success")
def success():
    return render_template("success.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect("salon.db")
        c = conn.cursor()
        c.execute("SELECT user_id, name, email, password FROM users WHERE email=?", (email,))
        user = c.fetchone()
        conn.close()

        if user and check_password_hash(user[3], password):
            session["user_id"] = user[0]
            session["user_name"] = user[1]
            flash("Login successful!", "success")
            return redirect(url_for("user_home"))
        else:
            flash("Invalid email or password", "error")
            return render_template("user/index.html")  # 👈 return here

    # For GET request → just show login page
    return render_template("user/login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("user_home"))
@app.route("/my_bookings")
def my_bookings():
    if "user_id" not in session:
        flash("Please login first.", "warning")
        return redirect(url_for("login"))

    conn = sqlite3.connect("salon.db")
    c = conn.cursor()
    c.execute("""SELECT b.booking_id, s.name, b.date, b.time, b.status
                 FROM bookings b 
                 JOIN services s ON b.service_id = s.service_id
                 WHERE b.user_name=?""", (session["user_name"],))
    bookings = c.fetchall()
    conn.close()

    return render_template("user/my_bookings.html", bookings=bookings)

@app.route('/my_appointments')
def my_appointments():
    conn = sqlite3.connect("salon.db")
    c = conn.cursor()
    # Fetch all bookings with service names
    c.execute("""
        SELECT b.booking_id, s.name, b.date, b.time, b.status
        FROM bookings b
        JOIN services s ON b.service_id = s.service_id
        ORDER BY b.date ASC, b.time ASC
    """)
    appointments = c.fetchall()
    conn.close()

    # Convert to list of dicts for easier template rendering
    appointments_list = []
    for a in appointments:
        appointments_list.append({
            "id": a[0],
            "service_name": a[1],
            "date": a[2],
            "time": a[3],
            "status": a[4]
        })

    return render_template("user/my_appointments.html", appointments=appointments_list)

import sqlite3
from flask import redirect, url_for

@app.route('/cancel_appointment/<int:id>')
def cancel_appointment(id):
    conn = sqlite3.connect("salon.db")
    c = conn.cursor()

    # ✅ Delete from bookings table, not appointments
    c.execute("DELETE FROM bookings WHERE booking_id = ?", (id,))
    conn.commit()
    conn.close()

    flash("✅ Successfully cancelled your appointment!", "success")
    return redirect(url_for('my_appointments'))

@app.route('/products')               
def all_products():
    return render_template('all_products.html')

if __name__ == '__main__':
    app.run(debug=True)
