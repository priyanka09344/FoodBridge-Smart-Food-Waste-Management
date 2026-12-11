
from flask import Flask, render_template, request, redirect, session

import sqlite3

app = Flask(__name__)
app.secret_key = 'foodbridge_secret_key_123'

# Create database
def create_database():
    conn = sqlite3.connect("foodbridge.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS donations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            food TEXT,
            quantity INTEGER,
            location TEXT,
            phone TEXT
        )
    """)

    conn.commit()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS delivery_assignments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        donation_id INTEGER,
        delivery_person_id INTEGER,
        status TEXT DEFAULT 'Assigned',
        FOREIGN KEY (donation_id) REFERENCES donations(id),
        FOREIGN KEY (delivery_person_id) REFERENCES delivery_people(id)
    )
""")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS delivery_accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person_id INTEGER UNIQUE,
            username TEXT UNIQUE,
            password TEXT,
            FOREIGN KEY (person_id) REFERENCES delivery_people(id)
        )
    """)

    conn.commit()
    conn.close()


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/submit-donation", methods=["POST"])
def submit_donation():

    name = request.form.get("name")
    food = request.form.get("food")
    quantity = request.form.get("quantity")
    location = request.form.get("location")
    phone = request.form.get("phone")

    conn = sqlite3.connect("foodbridge.db")
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO donations
        (name, food, quantity, location, phone)
        VALUES (?, ?, ?, ?, ?)
    """, (name, food, quantity, location, phone))

    conn.commit()
    conn.close()

    return render_template(
        "success.html",
        name=name,
        food=food,
        quantity=quantity,
        location=location,
        phone=phone
    )


# Donation History
@app.route("/donations")
def donations():

    conn = sqlite3.connect("foodbridge.db")
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM donations ORDER BY id DESC")
    records = cursor.fetchall()

    conn.close()

    return render_template("history.html", donations=records)


@app.route("/delete-donation/<int:donation_id>", methods=["POST"])
def delete_donation(donation_id):
    conn = sqlite3.connect("foodbridge.db")
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM donations WHERE id = ?",
        (donation_id,)
    )

    conn.commit()
    conn.close()

    return redirect("/donations")



@app.route('/dashboard')
def dashboard():
    conn = sqlite3.connect('foodbridge.db')
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM donations")
    total_donations = cursor.fetchone()[0]

    cursor.execute("SELECT SUM(quantity) FROM donations")
    total_food = cursor.fetchone()[0] or 0

    cursor.execute("SELECT * FROM donations ORDER BY id DESC LIMIT 5")
    recent_donations = cursor.fetchall()

    conn.close()

    return render_template(
        'dashboard.html',
        total_donations=total_donations,
        total_food=total_food,
        recent_donations=recent_donations
    )
@app.route('/admin')
def admin():
    if 'admin' not in session:
        return redirect('/login')
    conn = sqlite3.connect('foodbridge.db')
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM donations")
    total_donations = cursor.fetchone()[0]

    cursor.execute("""
    SELECT COUNT(*)
    FROM delivery_assignments da
    JOIN donations d ON da.donation_id = d.id
    JOIN delivery_people p ON da.delivery_person_id = p.id
    WHERE da.status != 'Delivered'
""")
    pending_deliveries = cursor.fetchone()[0]

    cursor.execute("""
    SELECT COUNT(*)
    FROM delivery_assignments da
    JOIN donations d ON da.donation_id = d.id
    JOIN delivery_people p ON da.delivery_person_id = p.id
    WHERE da.status = 'Delivered'
""")
    completed_deliveries = cursor.fetchone()[0]

    conn.close()

    return render_template(
        'admin.html',
        total_donations=total_donations,
        pending_deliveries=pending_deliveries,
        completed_deliveries=completed_deliveries
    )
@app.route('/delivery-people')
def delivery_people():
    conn = sqlite3.connect('foodbridge.db')
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS delivery_people (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            location TEXT NOT NULL
        )
    """)

    cursor.execute("SELECT * FROM delivery_people")
    people = cursor.fetchall()

    conn.close()

    return render_template('delivery_people.html', people=people)


@app.route('/add-delivery-person', methods=['POST'])
def add_delivery_person():
    name = request.form['person_name']
    phone = request.form['phone']
    location = request.form['location']
    username = request.form['username']
    password = request.form['password']

    conn = sqlite3.connect('foodbridge.db')
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS delivery_people (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            location TEXT NOT NULL
        )
    """)

    cursor.execute(
        "INSERT INTO delivery_people (name, phone, location) VALUES (?, ?, ?)",
        (name, phone, location)
    )

    person_id = cursor.lastrowid

    cursor.execute("""
        INSERT INTO delivery_accounts
        (person_id, username, password)
        VALUES (?, ?, ?)
    """, (person_id, username, password))
    conn.commit()
    conn.close()

    return redirect('/delivery-people')
@app.route('/assignments')
def assignments():
    conn = sqlite3.connect('foodbridge.db')
    cursor = conn.cursor()

    cursor.execute("""
    SELECT d.*
    FROM donations d
    LEFT JOIN delivery_assignments da
    ON d.id = da.donation_id
    WHERE da.id IS NULL
    ORDER BY d.id DESC
""")
    donations = cursor.fetchall()

    cursor.execute("SELECT * FROM delivery_people")
    people = cursor.fetchall()

    conn.close()

    return render_template(
        'assign_delivery.html',
        donations=donations,
        people=people
    )


@app.route('/assign-delivery', methods=['POST'])
def assign_delivery():
    donation_id = request.form['donation_id']
    delivery_person_id = request.form['delivery_person_id']

    conn = sqlite3.connect('foodbridge.db')
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM delivery_assignments WHERE donation_id = ?",
        (donation_id,)
    )

    existing = cursor.fetchone()

    if existing:
        conn.close()
        return redirect('/assigned-deliveries')

    cursor.execute("""
        INSERT INTO delivery_assignments
        (donation_id, delivery_person_id)
        VALUES (?, ?)
    """, (donation_id, delivery_person_id))

    conn.commit()
    conn.close()

    return redirect('/assigned-deliveries')
    cursor.execute("""
        INSERT INTO delivery_assignments
        (donation_id, delivery_person_id)
        VALUES (?, ?)
    """, (donation_id, delivery_person_id))

    conn.commit()
    conn.close()

    return redirect('/assignments')
@app.route('/assigned-deliveries')
def assigned_deliveries():
    conn = sqlite3.connect('foodbridge.db')
    cursor = conn.cursor()
    cursor.execute("""
    DELETE FROM delivery_assignments
    WHERE id NOT IN (
        SELECT MIN(id)
        FROM delivery_assignments
        GROUP BY donation_id
    )
""")

    conn.commit()

    cursor.execute("""
        SELECT
            d.id,
            d.name,
            d.food,
            d.quantity,
            d.location,
            p.name,
            p.phone,
            da.status
        FROM delivery_assignments da
        JOIN donations d
        ON da.donation_id = d.id
        JOIN delivery_people p
        ON da.delivery_person_id = p.id
        ORDER BY da.id DESC
    """)

    assignments = cursor.fetchall()
    conn.close()

    return render_template(
        'assigned_deliveries.html',
        assignments=assignments
    )


@app.route('/delivery-dashboard/<int:person_id>')
def delivery_dashboard(person_id):
    if session.get('delivery_person_id') != person_id:
        return redirect('/delivery-login')
    conn = sqlite3.connect('foodbridge.db')
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            d.id,
            d.name,
            d.food,
            d.quantity,
            d.location,
            d.phone,
            da.status
        FROM delivery_assignments da
        JOIN donations d ON da.donation_id = d.id
        WHERE da.delivery_person_id = ?
    """, (person_id,))

    deliveries = cursor.fetchall()
    conn.close()

    return render_template(
        'delivery_dashboard.html',
        deliveries=deliveries
    )


@app.route('/update-delivery-status', methods=['POST'])

@app.route('/update-delivery-status', methods=['POST'])
def update_delivery_status():
    donation_id = request.form['donation_id']
    status = request.form['status']

    conn = sqlite3.connect('foodbridge.db')
    cursor = conn.cursor()

    if 'delivery_person_id' in session:
        cursor.execute("""
            UPDATE delivery_assignments
            SET status = ?
            WHERE donation_id = ?
            AND delivery_person_id = ?
        """, (status, donation_id, session['delivery_person_id']))

        conn.commit()
        conn.close()

        return redirect(
            f"/delivery-dashboard/{session['delivery_person_id']}"
        )

    elif 'admin' in session:
        cursor.execute("""
            UPDATE delivery_assignments
            SET status = ?
            WHERE donation_id = ?
        """, (status, donation_id))

        conn.commit()
        conn.close()

        return redirect('/assigned-deliveries')

    conn.close()
    return redirect('/login')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        if username == 'admin' and password == 'food123':
            session['admin'] = True
            return redirect('/admin')
        else:
            return "Invalid username or password!"

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('admin', None)
    return redirect('/login')

@app.route('/delivery-login', methods=['GET', 'POST'])
def delivery_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = sqlite3.connect('foodbridge.db')
        cursor = conn.cursor()

        cursor.execute("""
            SELECT person_id
            FROM delivery_accounts
            WHERE username = ? AND password = ?
        """, (username, password))

        account = cursor.fetchone()
        conn.close()

        if account:
            session['delivery_person_id'] = account[0]
            return redirect(f"/delivery-dashboard/{account[0]}")

        return "Invalid username or password!"

    return render_template('delivery_login.html')

if __name__ == "__main__":
    create_database()
    app.run(debug=True)

