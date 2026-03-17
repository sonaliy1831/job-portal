import os
from werkzeug.utils import secure_filename

from flask import Flask, render_template, request, redirect, session
import sqlite3

app = Flask(__name__)
app.secret_key = "secret123"

UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


# DATABASE CONNECTION
def get_db():
    conn = sqlite3.connect("jobs.db")
    conn.row_factory = sqlite3.Row
    return conn


# CREATE TABLES
def init_db():
    conn = sqlite3.connect("jobs.db")
    cursor = conn.cursor()
    
    cursor.execute("""
CREATE TABLE IF NOT EXISTS applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    job_id INTEGER,
    resume TEXT
)
""")

    # USERS TABLE
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT,
        password TEXT
    )
    """)

    # JOBS TABLE
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS jobs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        company TEXT,
        location TEXT,
        salary TEXT,
        description TEXT
    )
    """)

    # APPLICATIONS TABLE
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS applications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        job_id INTEGER
    )
    """)

    conn.commit()
    conn.close()


# HOME PAGE
@app.route('/')
def home():
    return render_template("index.html")


# REGISTER
@app.route('/register', methods=['GET','POST'])
def register():

    if request.method == "POST":

        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute(
            "INSERT INTO users (name,email,password) VALUES (?,?,?)",
            (name,email,password)
        )

        conn.commit()
        conn.close()

        return redirect('/login')

    return render_template("register.html")


# LOGIN
@app.route('/login', methods=['GET','POST'])
def login():

    if request.method == "POST":

        email = request.form['email']
        password = request.form['password']

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM users WHERE email=? AND password=?",
            (email,password)
        )

        user = cursor.fetchone()

        conn.close()

        if user:
            session['user_id'] = user['id']
            return redirect('/jobs')
        else:
            return "Invalid Login"

    return render_template("login.html")


# LOGOUT
@app.route('/logout')
def logout():

    session.clear()
    return redirect('/login')


# SHOW JOBS
@app.route('/jobs')
def jobs():

    search = request.args.get("search")

    conn = get_db()
    cursor = conn.cursor()

    if search:
        cursor.execute(
            "SELECT * FROM jobs WHERE title LIKE ?",
            ('%' + search + '%',)
        )
    else:
        cursor.execute("SELECT * FROM jobs")

    jobs = cursor.fetchall()
    conn.close()

    return render_template("jobs.html", jobs=jobs)

# post job
@app.route('/post_job', methods=['GET', 'POST'])
def post_job():
    if request.method == 'POST':
        title = request.form['title']
        company = request.form['company']
        location = request.form['location']
        salary = request.form['salary']
        description = request.form['description']
        
        conn = sqlite3.connect('jobs.db')
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO jobs (title, company, location, salary, description)
            VALUES (?, ?, ?, ?, ?)
        """, (title, company, location, salary, description))
        
        conn.commit()
        conn.close()

        return redirect('/jobs')   # better than '/'

    return render_template('post_job.html')

# APPLY JOB
@app.route('/apply/<int:job_id>', methods=['GET','POST'])
def apply_job(job_id):

    conn = sqlite3.connect('jobs.db')
    cursor = conn.cursor()

    if request.method == 'POST':

        file = request.files['resume']

        if file:
            filename = file.filename
            file.save(os.path.join('uploads', filename))

            cursor.execute(
                "INSERT INTO applications (user_id, job_id, resume) VALUES (?, ?, ?)",
                (session['user_id'], job_id, filename)
            )

            conn.commit()

            return redirect('/applications')

    return render_template('apply.html')


#application

@app.route('/applications')
def applications():

    conn = sqlite3.connect('jobs.db')
    cursor = conn.cursor()

    cursor.execute("""
    SELECT jobs.title, applications.resume
    FROM applications
    JOIN jobs ON applications.job_id = jobs.id
    WHERE applications.user_id = ?
    """, (session['user_id'],))

    data = cursor.fetchall()

    return render_template("applications.html", applications=data)

# USER DASHBOARD
@app.route('/dashboard')
def dashboard():

    if 'user_id' not in session:
        return redirect('/login')

    user_id = session['user_id']

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT jobs.title
    FROM applications
    JOIN jobs ON applications.job_id = jobs.id
    WHERE applications.user_id=?
    """, (user_id,))

    jobs = cursor.fetchall()

    conn.close()

    return render_template("dashboard.html", jobs=jobs)


# ADMIN ADD JOB
@app.route('/add_job', methods=['GET','POST'])
def add_job():

    if request.method == 'POST':

        title = request.form['title']
        company = request.form['company']
        location = request.form['location']
        salary = request.form['salary']
        description = request.form['description']

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute(
        "INSERT INTO jobs (title,company,location,salary,description) VALUES (?,?,?,?,?)",
        (title,company,location,salary,description)
        )

        conn.commit()
        conn.close()

        return redirect('/jobs')

    return render_template("add_job.html")

#dashboard for admin to see all applications

@app.route('/admin_dashboard')
def admin_dashboard():
    conn = sqlite3.connect('jobs.db')
    cursor = conn.cursor()

    cursor.execute("""
        SELECT applications.id, jobs.title, applications.name, applications.email, applications.resume
        FROM applications
        JOIN jobs ON applications.job_id = jobs.id
    """)

    data = cursor.fetchall()
    conn.close()

    return render_template('dashboard.html', data=data)


# ADMIN PAGE
@app.route('/admin')
def admin():
    return render_template("admin.html")


if __name__ == "__main__":
    init_db()
    app.run(debug=True)