from flask import Flask, request, jsonify
from flask_cors import CORS
import mysql.connector
import random
import string

app = Flask(__name__)
CORS(app, origins=["http://localhost:8080", "http://127.0.0.1:8080", "http://0.0.0.0:8080"])

def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="cjsj2712",   # change to your actual MySQL password
        database="mini_proj"
    )

# --- Helper: generate random ID ---
def generate_id(prefix):
    return prefix + ''.join(random.choices(string.digits, k=6))

# --- 1. Dashboard Stats ---
@app.route('/api/stats', methods=['GET'])
def get_stats():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        stats = {}
        cursor.execute("SELECT COUNT(*) as count FROM users WHERE role='student'")
        stats['students'] = cursor.fetchone()['count']
        cursor.execute("SELECT COUNT(*) as count FROM events")
        stats['events'] = cursor.fetchone()['count']
        cursor.execute("SELECT COUNT(*) as count FROM clubs")
        stats['clubs'] = cursor.fetchone()['count']
        cursor.execute("SELECT COUNT(*) as count FROM event_registrations")
        stats['registrations'] = cursor.fetchone()['count']
        return jsonify({"success": True, "stats": stats})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})
    finally:
        if 'cursor' in locals(): cursor.close()
        if 'conn' in locals(): conn.close()

# --- 2. Authentication (unified users table) ---
@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    email = data.get('email')
    password = data.get('password')
    role = data.get('type')   # 'student' or 'admin'
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM users WHERE email = %s AND password = %s AND role = %s", (email, password, role))
        user = cursor.fetchone()
        if user:
            # For admin, also fetch club info if needed
            if role == 'admin':
                # You can extend this to get club details from a separate admin-club mapping
                user['club_id'] = 1      # placeholder – adjust as needed
                user['club_name'] = 'Tech Club'
                user['role'] = 'admin'
            return jsonify({"success": True, "user": user})
        return jsonify({"success": False, "error": "Invalid credentials"})
    finally:
        cursor.close()
        conn.close()

# --- 3. Student Registration (now uses users table) ---
@app.route('/api/register_student', methods=['POST'])
def register_student():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        sql = "INSERT INTO users (name, email, password, role, department, college, phone) VALUES (%s, %s, %s, 'student', %s, %s, %s)"
        val = (data['name'], data['email'], data['password'], data['department'], data['college'], data.get('phone', ''))
        cursor.execute(sql, val)
        conn.commit()
        return jsonify({"success": True, "message": "Registered successfully!"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})
    finally:
        cursor.close()
        conn.close()

# --- 4. Get all students (for admin) ---
@app.route('/api/students', methods=['GET'])
def get_students():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    sql = """
        SELECT u.id, u.name, u.email, u.department, u.college, u.phone,
               GROUP_CONCAT(e.title SEPARATOR ', ') as registered_events
        FROM users u
        LEFT JOIN event_registrations er ON u.id = er.user_id
        LEFT JOIN events e ON er.event_id = e.id
        WHERE u.role = 'student'
        GROUP BY u.id
    """
    cursor.execute(sql)
    students = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify({"success": True, "students": students})

@app.route('/api/delete_student/<int:student_id>', methods=['DELETE'])
def delete_student(student_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE id = %s AND role='student'", (student_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"success": True, "message": "Student deleted."})

# --- 5. Event Routes ---
@app.route('/api/events', methods=['GET'])
def get_events():
    club_id = request.args.get('club_id')
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    if club_id:
        cursor.execute("SELECT * FROM events WHERE club_id = %s ORDER BY event_date", (club_id,))
    else:
        cursor.execute("SELECT * FROM events ORDER BY event_date")
    events = cursor.fetchall()
    # Rename columns to match frontend expectations
    for ev in events:
        ev['name'] = ev['title']
        ev['date'] = ev['event_date']
        ev['club_name'] = ev.get('club_name', 'Club')
    cursor.close()
    conn.close()
    return jsonify({"success": True, "events": events})

@app.route('/api/add_event', methods=['POST'])
def add_event():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        sql = "INSERT INTO events (title, event_date, venue, fee, club_id, club_name, description, status) VALUES (%s, %s, %s, %s, %s, %s, %s, 'upcoming')"
        val = (data['name'], data['date'], data['venue'], data['fee'], data['club_id'], data['club_name'], '')
        cursor.execute(sql, val)
        conn.commit()
        return jsonify({"success": True, "message": "Event created!"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})
    finally:
        cursor.close()
        conn.close()

@app.route('/api/delete_event/<int:event_id>', methods=['DELETE'])
def delete_event(event_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM events WHERE id = %s", (event_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"success": True, "message": "Event deleted."})

@app.route('/api/register_event', methods=['POST'])
def register_event():
    data = request.json
    user_id = data.get('student_id')
    event_id = data.get('event_id')
    transaction_id = generate_id('TXN')
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO event_registrations (user_id, event_id, payment_status, transaction_id) VALUES (%s, %s, 'paid', %s)",
            (user_id, event_id, transaction_id)
        )
        conn.commit()
        return jsonify({"success": True, "message": "Successfully registered for event!"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})
    finally:
        cursor.close()
        conn.close()

@app.route('/api/my_registrations/<int:student_id>', methods=['GET'])
def get_my_registrations(student_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    sql = """
        SELECT er.status, er.registered_at, e.title as event_name, e.event_date, e.venue
        FROM event_registrations er
        JOIN events e ON er.event_id = e.id
        WHERE er.user_id = %s
    """
    cursor.execute(sql, (student_id,))
    regs = cursor.fetchall()
    for r in regs:
        r['event_date'] = r['event_date'].isoformat() if r['event_date'] else None
    cursor.close()
    conn.close()
    return jsonify({"success": True, "registrations": regs})

# --- 6. Analytics ---
@app.route('/api/analytics', methods=['GET'])
def get_analytics():
    club_id = request.args.get('club_id')
    role = request.args.get('role')
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    analytics_data = {"departments": [], "events": []}
    try:
        if role == 'superadmin':
            cursor.execute("SELECT u.department as label, COUNT(er.id) as count FROM event_registrations er JOIN users u ON er.user_id = u.id GROUP BY u.department")
        else:
            cursor.execute("SELECT u.department as label, COUNT(er.id) as count FROM event_registrations er JOIN users u ON er.user_id = u.id JOIN events e ON er.event_id = e.id WHERE e.club_id = %s GROUP BY u.department", (club_id,))
        analytics_data['departments'] = cursor.fetchall()

        if role == 'superadmin':
            cursor.execute("SELECT e.title as label, COUNT(er.id) as count FROM event_registrations er JOIN events e ON er.event_id = e.id GROUP BY e.id")
        else:
            cursor.execute("SELECT e.title as label, COUNT(er.id) as count FROM event_registrations er JOIN events e ON er.event_id = e.id WHERE e.club_id = %s GROUP BY e.id", (club_id,))
        analytics_data['events'] = cursor.fetchall()
        return jsonify({"success": True, "data": analytics_data})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})
    finally:
        cursor.close()
        conn.close()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)