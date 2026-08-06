from flask import Flask, render_template_string, request, redirect, url_for, flash, session
import sqlite3
import random

app = Flask(__name__)
app.secret_key = 'super_secret_assignment_key_934'

def init_db():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    # Create the users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            email TEXT NOT NULL,
            failed_attempts INTEGER DEFAULT 0
        )
    ''')
    
    # Pre-populate a test student account if it doesn't exist yet
    try:
        cursor.execute('''
            INSERT INTO users (username, password, email, failed_attempts)
            VALUES (?, ?, ?, ?)
        ''', ('student1', 'password123', 'student@school.edu', 0))
    except sqlite3.IntegrityError:
        pass # Student already exists
        
    conn.commit()
    conn.close()

# --- HTML TEMPLATES ---

LOGIN_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Secure Student Portal - Login</title>
    <style>
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #121214; display: flex; justify-content: center; align-items: center; min-height: 100vh; margin: 0; color: #e1e1e6; }
        .login-card { background: #202024; padding: 40px; border-radius: 8px; box-shadow: 0 8px 32px rgba(0,0,0,0.5); width: 100%; max-width: 400px; border-top: 4px solid #00b37e; }
        h2 { text-align: center; color: #00b37e; margin-top: 0; margin-bottom: 24px; letter-spacing: 0.5px; }
        .form-group { margin-bottom: 20px; }
        label { display: block; margin-bottom: 8px; color: #c4c4cc; font-size: 14px; }
        input { width: 100%; padding: 14px; background: #121214; border: 1px solid #323238; border-radius: 4px; box-sizing: border-box; color: #fff; font-size: 15px; }
        input:focus { outline: none; border-color: #00b37e; }
        .btn { width: 100%; padding: 14px; background: #00b37e; border: none; color: #fff; font-size: 16px; border-radius: 4px; cursor: pointer; font-weight: bold; transition: background 0.2s; }
        .btn:hover { background: #00875f; }
        .alert { background: #f75a68; color: #fff; padding: 12px; border-radius: 4px; margin-bottom: 20px; font-size: 14px; text-align: center; }
        .info { background: #323238; padding: 12px; border-radius: 4px; font-size: 13px; color: #8d8d99; text-align: center; margin-top: 20px; }
    </style>
</head>
<body>
    <div class="login-card">
        <h2>STUDENT LOGIN</h2>
        
        {% with messages = get_flashed_messages(category_filter=["error"]) %}
          {% if messages %}
            {% for message in messages %}
              <div class="alert">{{ message }}</div>
            {% endfor %}
          {% endif %}
        {% endwith %}

        <form action="/login" method="POST">
            <div class="form-group">
                <label>Username</label>
                <input type="text" name="username" placeholder="e.g., student1" required>
            </div>
            <div class="form-group">
                <label>Password</label>
                <input type="password" name="password" placeholder="••••••••" required>
            </div>
            <button type="submit" class="btn">PROCEED</button>
        </form>

        <div class="info">
            <strong>Demo Credentials:</strong><br>
            Username: <code>student1</code> | Password: <code>password123</code>
        </div>
    </div>
</body>
</html>
"""

VERIFY_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>2FA Verification Code</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #121214; display: flex; justify-content: center; align-items: center; min-height: 100vh; margin: 0; color: #e1e1e6; }
        .verify-card { background: #202024; padding: 40px; border-radius: 8px; box-shadow: 0 8px 32px rgba(0,0,0,0.5); width: 100%; max-width: 400px; border-top: 4px solid #e1b12c; text-align: center; }
        h2 { color: #e1b12c; margin-top: 0; }
        p { color: #c4c4cc; font-size: 14px; line-height: 1.6; }
        input { width: 100%; padding: 14px; background: #121214; border: 1px solid #323238; border-radius: 4px; box-sizing: border-box; color: #fff; font-size: 18px; text-align: center; letter-spacing: 4px; margin: 20px 0; }
        input:focus { outline: none; border-color: #e1b12c; }
        .btn { width: 100%; padding: 14px; background: #e1b12c; border: none; color: #121214; font-size: 16px; border-radius: 4px; cursor: pointer; font-weight: bold; }
        .btn:hover { background: #c89b23; }
        .alert { background: #f75a68; color: #fff; padding: 12px; border-radius: 4px; margin-bottom: 20px; font-size: 14px; }
        .simulation-box { background: #29292e; border: 1px dashed #e1b12c; padding: 15px; border-radius: 4px; margin-top: 25px; text-align: left; }
        .simulation-box h4 { margin: 0 0 8px 0; color: #e1b12c; font-size: 12px; text-transform: uppercase; }
        .simulation-box p { margin: 0; font-family: monospace; font-size: 13px; color: #00b37e; }
    </style>
</head>
<body>
    <div class="verify-card">
        <h2>Enter Verification Code</h2>
        <p>A 2FA code has been generated for your academic portal login.</p>

        {% with messages = get_flashed_messages(category_filter=["error"]) %}
          {% if messages %}
            {% for message in messages %}
              <div class="alert">{{ message }}</div>
            {% endfor %}
          {% endif %}
        {% endwith %}

        <form action="/verify" method="POST">
            <input type="text" name="code" maxlength="6" placeholder="000000" required autocomplete="off">
            <button type="submit" class="btn">VERIFY & ENTER</button>
        </form>

        <!-- SIMULATING THE OUTGOING EMAIL/SMS TO THE USER'S DEVICE -->
        <div class="simulation-box">
            <h4>[SIMULATION] Outgoing Security Notification</h4>
            <p><strong>To:</strong> {{ email }}</p>
            <p><strong>Subject:</strong> Portal Login Code</p>
            <p>Your security verification code is: <strong style="font-size: 16px; color:#fff;">{{ code }}</strong></p>
        </div>
    </div>
</body>
</html>
"""

PORTAL_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Student Portal - Home</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #121214; margin: 0; color: #e1e1e6; }
        .navbar { background: #202024; padding: 20px; display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #323238; }
        .navbar h2 { margin: 0; color: #00b37e; font-size: 20px; }
        .logout { color: #f75a68; text-decoration: none; font-weight: bold; }
        .container { max-width: 900px; margin: 40px auto; padding: 20px; }
        .welcome-box { background: #202024; padding: 30px; border-radius: 8px; border-left: 4px solid #00b37e; }
        h1 { margin-top: 0; color: #fff; }
        p { color: #c4c4cc; line-height: 1.6; }
    </style>
</head>
<body>
    <div class="navbar">
        <h2>STUDENT ACADEMIC PORTAL</h2>
        <a href="/logout" class="logout">Logout</a>
    </div>
    <div class="container">
        <div class="welcome-box">
            <h1>Welcome Back, {{ username }}!</h1>
            <p>You have successfully authenticated using multi-factor verification.</p>
            <p>This is your secure student profile zone. All login history, grades, and registrations are protected under security protocols.</p>
        </div>
    </div>
</body>
</html>
"""

ALERT_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>SECURITY ALERT - ACCOUNT LOCKED</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #0c0c0e; display: flex; justify-content: center; align-items: center; min-height: 100vh; margin: 0; color: #f75a68; }
        .alert-card { background: #1c1c1e; padding: 40px; border-radius: 8px; box-shadow: 0 8px 32px rgba(247,90,104,0.2); width: 100%; max-width: 500px; text-align: center; border: 2px solid #f75a68; }
        h1 { font-size: 28px; margin-top: 0; text-transform: uppercase; letter-spacing: 1px; }
        p { color: #c4c4cc; font-size: 15px; line-height: 1.6; }
        .warning-icon { font-size: 64px; margin-bottom: 15px; display: inline-block; }
        .sim-container { background: #291415; border: 1px dashed #f75a68; padding: 15px; border-radius: 4px; text-align: left; margin-top: 25px; color: #fcc2c3; }
        .sim-container h4 { margin: 0 0 8px 0; font-size: 12px; text-transform: uppercase; color: #f75a68; }
        .sim-container p { margin: 0; font-family: monospace; font-size: 13px; color: #fcc2c3; }
        .btn { display: inline-block; margin-top: 20px; padding: 12px 24px; background: #f75a68; color: #fff; text-decoration: none; border-radius: 4px; font-weight: bold; }
        .btn:hover { background: #e04a57; }
    </style>
</head>
<body>
    <div class="alert-card">
        <span class="warning-icon">⚠️</span>
        <h1>Strange Login Detected</h1>
        <p><strong>SECURITY INCIDENT ALERT:</strong> Multiple failed credentials attempts have been detected on username: <strong>{{ username }}</strong>.</p>
        <p>To prevent unauthorized compromise, this student account has been temporarily locked.</p>
        
        <div class="sim-container">
            <h4>[SIMULATION] Critical Security Alert Dispatched</h4>
            <p><strong>Dispatch Channel:</strong> {{ email }} / SMS Alert Service</p>
            <p><strong>Alert Message:</strong> WARNING: An unauthorized login attempt was blocked. Your account has been temporarily disabled due to suspicious brute-force activity.</p>
        </div>

        <a href="/" class="btn">Return to Login Screen</a>
    </div>
</body>
</html>
"""

# --- ROUTING ---

@app.route('/')
def index():
    return render_template_string(LOGIN_HTML)

@app.route('/login', methods=['POST'])
def login():
    username = request.form['username']
    password = request.form['password']

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
    user = cursor.fetchone()

    if not user:
        conn.close()
        flash("Invalid username or password.", "error")
        return redirect(url_for('index'))

    user_id, db_user, db_pass, email, failed_attempts = user

    # 1. Check if the account is already locked out (strange login threshold: 3 failed attempts)
    if failed_attempts >= 3:
        conn.close()
        return render_template_string(ALERT_HTML, username=username, email=email)

    # 2. Check Password
    if password == db_pass:
        # Reset failed attempts on success
        cursor.execute("UPDATE users SET failed_attempts = 0 WHERE id = ?", (user_id,))
        conn.commit()
        conn.close()

        # Generate a temporary login/verification code
        temp_code = str(random.randint(100000, 999999))
        session['mfa_code'] = temp_code
        session['temp_user'] = username
        session['temp_email'] = email
        return redirect(url_for('verify_page'))
    else:
        # Password failed: Increment counter
        new_failed = failed_attempts + 1
        cursor.execute("UPDATE users SET failed_attempts = ? WHERE id = ?", (new_failed, user_id))
        conn.commit()
        conn.close()

        if new_failed >= 3:
            # Trigger immediate locked account screen and security alert simulation
            return render_template_string(ALERT_HTML, username=username, email=email)
        else:
            flash(f"Incorrect password. Attempt {new_failed} of 3.", "error")
            return redirect(url_for('index'))

@app.route('/verify-page')
def verify_page():
    if 'mfa_code' not in session:
        return redirect(url_for('index'))
    return render_template_string(VERIFY_HTML, code=session['mfa_code'], email=session['temp_email'])

@app.route('/verify', methods=['POST'])
def verify():
    if 'mfa_code' not in session:
        return redirect(url_for('index'))

    user_code = request.form['code']
    if user_code == session['mfa_code']:
        session['logged_in_user'] = session['temp_user']
        # Clean up temporary session states
        session.pop('mfa_code', None)
        session.pop('temp_user', None)
        session.pop('temp_email', None)
        return redirect(url_for('portal'))
    else:
        flash("Invalid verification code. Please check the simulated terminal message and try again.", "error")
        return redirect(url_for('verify_page'))

@app.route('/portal')
def portal():
    if 'logged_in_user' not in session:
        return redirect(url_for('index'))
    return render_template_string(PORTAL_HTML, username=session['logged_in_user'])

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    init_db()
    # Accept local network connections for potential presentation tests
    app.run(host='0.0.0.0', port=5000, debug=True)