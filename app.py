from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os
import re
from datetime import datetime, timedelta
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import secrets
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'your-secret-key-here')

# Database setup
DATABASE = 'career_pathfinder.db'

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    
    # Create users table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'student',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create jobs table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            company TEXT NOT NULL,
            description TEXT NOT NULL,
            requirements TEXT NOT NULL,
            location TEXT NOT NULL,
            salary_range TEXT,
            posted_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT DEFAULT 'active'
        )
    ''')
    
    # Create applications table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            job_id INTEGER NOT NULL,
            status TEXT DEFAULT 'pending',
            applied_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (job_id) REFERENCES jobs (id)
        )
    ''')
    
    # Create skills table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS skills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            skill_name TEXT NOT NULL,
            proficiency_level TEXT,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Create interests table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS interests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            interest_area TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Create password_reset_tokens table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS password_reset_tokens (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            token TEXT NOT NULL UNIQUE,
            expires_at TIMESTAMP NOT NULL,
            used BOOLEAN DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Insert default admin user if not exists
    try:
        hashed_admin_pass = generate_password_hash('admin2026')
        conn.execute(
            "INSERT OR IGNORE INTO users (username, email, password_hash, role) VALUES (?, ?, ?, ?)",
            ('admin', 'admin@careerpatherfinder.com', hashed_admin_pass, 'admin')
        )
        
        # Insert sample jobs
        sample_jobs = [
            ('Software Engineer', 'Tech Corp', 'Develop and maintain software applications', 'Python, JavaScript, SQL', 'Remote', '$70,000 - $90,000'),
            ('Data Analyst', 'Data Insights Inc', 'Analyze business data and create reports', 'SQL, Excel, Python', 'New York', '$60,000 - $75,000'),
            ('UX Designer', 'Design Studio', 'Create user-friendly interfaces', 'Figma, Adobe XD, Prototyping', 'San Francisco', '$65,000 - $80,000'),
            ('Marketing Manager', 'Growth Agency', 'Plan and execute marketing campaigns', 'Digital Marketing, SEO, Analytics', 'Chicago', '$55,000 - $70,000'),
            ('Project Manager', 'Innovation Labs', 'Lead cross-functional teams', 'Agile, Scrum, Leadership', 'Boston', '$75,000 - $95,000')
        ]
        
        for job in sample_jobs:
            conn.execute(
                "INSERT OR IGNORE INTO jobs (title, company, description, requirements, location, salary_range) VALUES (?, ?, ?, ?, ?, ?)",
                job
            )
        
        conn.commit()
    except Exception as e:
        print(f"Error initializing database: {e}")
    finally:
        conn.close()

def send_email(to_email, subject, body):
    """Send email using SMTP"""
    try:
        smtp_server = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
        smtp_port = int(os.getenv('SMTP_PORT', '587'))
        sender_email = os.getenv('EMAIL_ADDRESS')
        sender_password = os.getenv('EMAIL_PASSWORD')
        
        if not sender_email or not sender_password:
            print("Email configuration not found. Skipping email sending.")
            return False
            
        msg = MIMEMultipart()
        msg['From'] = sender_email
        msg['To'] = to_email
        msg['Subject'] = subject
        
        msg.attach(MIMEText(body, 'html'))
        
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(sender_email, sender_password)
        
        text = msg.as_string()
        server.sendmail(sender_email, to_email, text)
        server.quit()
        
        return True
    except Exception as e:
        print(f"Error sending email: {e}")
        return False

@app.route('/')
def index():
    if 'user_id' in session:
        if session.get('role') == 'admin':
            return redirect(url_for('admin_dashboard'))
        else:
            return redirect(url_for('career_dashboard'))
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        role = request.form.get('role', 'student')
        access_code = request.form.get('access_code', '')
        
        # Validate inputs
        if len(password) < 6:
            flash('Password must be at least 6 characters long', 'error')
            return render_template('register.html')
        
        if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
            flash('Invalid email format', 'error')
            return render_template('register.html')
        
        # Check if admin registration and validate access code
        if role == 'admin':
            if access_code != 'ADMIN2026':
                flash('Invalid admin access code', 'error')
                return render_template('register.html')
        
        # Hash password
        password_hash = generate_password_hash(password, method='pbkdf2:sha256')
        
        try:
            conn = get_db_connection()
            
            # Check if user already exists
            existing_user = conn.execute('SELECT * FROM users WHERE username = ? OR email = ?', (username, email)).fetchone()
            if existing_user:
                flash('Username or email already exists', 'error')
                conn.close()
                return render_template('register.html')
            
            # Create new user
            conn.execute(
                'INSERT INTO users (username, email, password_hash, role) VALUES (?, ?, ?, ?)',
                (username, email, password_hash, role)
            )
            conn.commit()
            conn.close()
            
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            flash(f'Registration failed: {str(e)}', 'error')
            return render_template('register.html')
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        try:
            conn = get_db_connection()
            user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
            conn.close()
            
            if user and check_password_hash(user['password_hash'], password):
                session['user_id'] = user['id']
                session['username'] = user['username']
                session['role'] = user['role']
                
                if user['role'] == 'admin':
                    return redirect(url_for('admin_dashboard'))
                else:
                    return redirect(url_for('career_dashboard'))
            else:
                flash('Invalid username or password', 'error')
        except Exception as e:
            flash(f'Login error: {str(e)}', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/career_dashboard')
def career_dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    try:
        conn = get_db_connection()
        
        # Get user's applications
        applications = conn.execute('''
            SELECT a.*, j.title, j.company, j.location 
            FROM applications a 
            JOIN jobs j ON a.job_id = j.id 
            WHERE a.user_id = ?
            ORDER BY a.applied_date DESC
        ''', (session['user_id'],)).fetchall()
        
        # Get all active jobs
        jobs = conn.execute('SELECT * FROM jobs WHERE status = "active" ORDER BY posted_date DESC').fetchall()
        
        conn.close()
        
        return render_template('career_dashboard.html', applications=applications, jobs=jobs)
    except Exception as e:
        flash(f'Error loading dashboard: {str(e)}', 'error')
        return redirect(url_for('index'))

@app.route('/application_form', methods=['GET', 'POST'])
def application_form():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        try:
            conn = get_db_connection()
            
            # Get form data
            job_id = request.form['job_id']
            cover_letter = request.form['cover_letter']
            resume_link = request.form.get('resume_link', '')
            
            # Check if application already exists
            existing_app = conn.execute(
                'SELECT * FROM applications WHERE user_id = ? AND job_id = ?',
                (session['user_id'], job_id)
            ).fetchone()
            
            if existing_app:
                flash('You have already applied for this job', 'error')
                conn.close()
                return redirect(url_for('application_form'))
            
            # Insert application
            conn.execute(
                'INSERT INTO applications (user_id, job_id, status, applied_date) VALUES (?, ?, ?, ?)',
                (session['user_id'], job_id, 'submitted', datetime.now())
            )
            conn.commit()
            conn.close()
            
            flash('Application submitted successfully!', 'success')
            return redirect(url_for('career_dashboard'))
        except Exception as e:
            flash(f'Error submitting application: {str(e)}', 'error')
            return redirect(url_for('application_form'))
    
    try:
        conn = get_db_connection()
        jobs = conn.execute('SELECT * FROM jobs WHERE status = "active"').fetchall()
        conn.close()
        
        return render_template('application_form.html', jobs=jobs)
    except Exception as e:
        flash(f'Error loading application form: {str(e)}', 'error')
        return redirect(url_for('career_dashboard'))

@app.route('/admin_dashboard')
def admin_dashboard():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    try:
        conn = get_db_connection()
        
        # Get statistics
        total_users = conn.execute('SELECT COUNT(*) as count FROM users').fetchone()['count']
        total_jobs = conn.execute('SELECT COUNT(*) as count FROM jobs').fetchone()['count']
        total_applications = conn.execute('SELECT COUNT(*) as count FROM applications').fetchone()['count']
        
        # Get recent applications
        recent_apps = conn.execute('''
            SELECT a.*, u.username, j.title, j.company 
            FROM applications a 
            JOIN users u ON a.user_id = u.id 
            JOIN jobs j ON a.job_id = j.id 
            ORDER BY a.applied_date DESC 
            LIMIT 10
        ''').fetchall()
        
        # Get all users
        users = conn.execute('SELECT * FROM users ORDER BY created_at DESC').fetchall()
        
        # Get all jobs
        jobs = conn.execute('SELECT * FROM jobs ORDER BY posted_date DESC').fetchall()
        
        conn.close()
        
        return render_template('admin_dashboard.html', 
                               total_users=total_users,
                               total_jobs=total_jobs,
                               total_applications=total_applications,
                               recent_apps=recent_apps,
                               users=users,
                               jobs=jobs)
    except Exception as e:
        flash(f'Error loading admin dashboard: {str(e)}', 'error')
        return redirect(url_for('index'))

@app.route('/add_job', methods=['GET', 'POST'])
def add_job():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        try:
            title = request.form['title']
            company = request.form['company']
            description = request.form['description']
            requirements = request.form['requirements']
            location = request.form['location']
            salary_range = request.form.get('salary_range', '')
            
            conn = get_db_connection()
            conn.execute('''
                INSERT INTO jobs (title, company, description, requirements, location, salary_range) 
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (title, company, description, requirements, location, salary_range))
            conn.commit()
            conn.close()
            
            flash('Job added successfully!', 'success')
            return redirect(url_for('admin_dashboard'))
        except Exception as e:
            flash(f'Error adding job: {str(e)}', 'error')
            return redirect(url_for('add_job'))
    
    return render_template('add_job.html')

@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form['email']
        
        try:
            conn = get_db_connection()
            user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
            
            if not user:
                flash('No account found with that email address', 'error')
                conn.close()
                return render_template('forgot_password.html')
            
            # Generate reset token
            token = secrets.token_urlsafe(32)
            expires_at = datetime.now() + timedelta(hours=1)  # Token expires in 1 hour
            
            # Store token in database
            conn.execute(
                'INSERT INTO password_reset_tokens (user_id, token, expires_at) VALUES (?, ?, ?)',
                (user['id'], token, expires_at)
            )
            conn.commit()
            conn.close()
            
            # Send email with reset link
            reset_link = f"{request.url_root}reset_password/{token}"
            subject = "Password Reset Request"
            body = f"""
            <html>
                <body>
                    <h2>Password Reset Request</h2>
                    <p>You have requested to reset your password. Click the link below to reset it:</p>
                    <p><a href="{reset_link}">Reset Password</a></p>
                    <p>This link will expire in 1 hour.</p>
                    <p>If you didn't request this, please ignore this email.</p>
                </body>
            </html>
            """
            
            if send_email(email, subject, body):
                flash('Password reset link sent to your email', 'success')
            else:
                flash('Failed to send email, but you can still reset your password', 'warning')
            
            return redirect(url_for('login'))
        except Exception as e:
            flash(f'Error processing reset request: {str(e)}', 'error')
            return render_template('forgot_password.html')
    
    return render_template('forgot_password.html')

@app.route('/reset_password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    try:
        conn = get_db_connection()
        
        # Check if token exists and is not expired
        reset_token = conn.execute('''
            SELECT * FROM password_reset_tokens 
            WHERE token = ? AND used = 0 AND expires_at > ?
        ''', (token, datetime.now())).fetchone()
        
        if not reset_token:
            flash('Invalid or expired reset token', 'error')
            conn.close()
            return redirect(url_for('forgot_password'))
        
        if request.method == 'POST':
            new_password = request.form['new_password']
            confirm_password = request.form['confirm_password']
            
            if new_password != confirm_password:
                flash('Passwords do not match', 'error')
                conn.close()
                return render_template('reset_password.html', token=token)
            
            if len(new_password) < 6:
                flash('Password must be at least 6 characters long', 'error')
                conn.close()
                return render_template('reset_password.html', token=token)
            
            # Update user's password
            hashed_password = generate_password_hash(new_password, method='pbkdf2:sha256')
            conn.execute('UPDATE users SET password_hash = ? WHERE id = ?', 
                        (hashed_password, reset_token['user_id']))
            
            # Mark token as used
            conn.execute('UPDATE password_reset_tokens SET used = 1 WHERE id = ?', 
                        (reset_token['id'],))
            
            conn.commit()
            conn.close()
            
            flash('Password reset successfully. You can now log in with your new password.', 'success')
            return redirect(url_for('login'))
        
        return render_template('reset_password.html', token=token)
    except Exception as e:
        flash(f'Error resetting password: {str(e)}', 'error')
        return redirect(url_for('forgot_password'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True)