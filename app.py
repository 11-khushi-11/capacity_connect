import os
import sqlite3
import smtplib
from email.message import EmailMessage
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, g, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "capacity_connect.db")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")

ALLOWED_EXTENSIONS = {
    "pdf", "ppt", "pptx", "doc", "docx",
    "mp4", "png", "jpg", "jpeg"
}


app = Flask(__name__)

app.secret_key = "capacity-connect-secret-key"

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ---------------------------------------------------------
# DATABASE
# ---------------------------------------------------------

def get_db():

    if "db" not in g:

        g.db = sqlite3.connect(DB_PATH)

        g.db.row_factory = sqlite3.Row

        g.db.execute("PRAGMA foreign_keys = ON")

    return g.db


@app.teardown_appcontext
def close_db(error=None):

    db = g.pop("db", None)

    if db:
        db.close()


def query(sql, args=(), one=False):

    cur = get_db().execute(sql, args)

    rows = cur.fetchall()

    cur.close()

    if one:
        return rows[0] if rows else None

    return rows


def execute(sql, args=()):

    db = get_db()

    cur = db.execute(sql, args)

    db.commit()

    return cur.lastrowid


# ---------------------------------------------------------
# DATABASE CREATION
# ---------------------------------------------------------

def init_db():

    db = sqlite3.connect(DB_PATH)

    db.execute("PRAGMA foreign_keys = ON")

    schema = """

    CREATE TABLE IF NOT EXISTS users (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        name TEXT NOT NULL,

        email TEXT UNIQUE NOT NULL,

        password TEXT NOT NULL,

        role TEXT NOT NULL,

        approved INTEGER DEFAULT 1,

        qualification TEXT DEFAULT '',

        experience TEXT DEFAULT '',

        interests TEXT DEFAULT '',

        skills TEXT DEFAULT '',

        certificates TEXT DEFAULT '',

        created_at TEXT DEFAULT CURRENT_TIMESTAMP

    );


    CREATE TABLE IF NOT EXISTS courses (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        title TEXT NOT NULL,

        subject TEXT NOT NULL,

        description TEXT,

        trainer_id INTEGER,

        duration TEXT,

        level TEXT,

        status TEXT DEFAULT 'Published',

        FOREIGN KEY(trainer_id) REFERENCES users(id)

    );


    CREATE TABLE IF NOT EXISTS enrollments (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        trainee_id INTEGER NOT NULL,

        course_id INTEGER NOT NULL,

        progress INTEGER DEFAULT 0,

        enrolled_at TEXT DEFAULT CURRENT_TIMESTAMP,

        UNIQUE(trainee_id, course_id),

        FOREIGN KEY(trainee_id) REFERENCES users(id),

        FOREIGN KEY(course_id) REFERENCES courses(id)

    );


    CREATE TABLE IF NOT EXISTS questions (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        course_id INTEGER,

        subject TEXT NOT NULL,

        question TEXT NOT NULL,

        option_a TEXT NOT NULL,

        option_b TEXT NOT NULL,

        option_c TEXT NOT NULL,

        option_d TEXT NOT NULL,

        correct TEXT NOT NULL,

        difficulty TEXT DEFAULT 'Easy',

        FOREIGN KEY(course_id) REFERENCES courses(id)

    );


    CREATE TABLE IF NOT EXISTS assessments (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        title TEXT NOT NULL,

        course_id INTEGER,

        deadline TEXT,

        duration INTEGER DEFAULT 20,

        created_by INTEGER,

        FOREIGN KEY(course_id) REFERENCES courses(id),

        FOREIGN KEY(created_by) REFERENCES users(id)

    );


    CREATE TABLE IF NOT EXISTS assessment_questions (

        assessment_id INTEGER,

        question_id INTEGER,

        PRIMARY KEY(assessment_id, question_id),

        FOREIGN KEY(assessment_id)
            REFERENCES assessments(id)
            ON DELETE CASCADE,

        FOREIGN KEY(question_id)
            REFERENCES questions(id)
            ON DELETE CASCADE

    );


    CREATE TABLE IF NOT EXISTS attempts (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        assessment_id INTEGER,

        trainee_id INTEGER,

        score INTEGER,

        total INTEGER,

        completed_at TEXT DEFAULT CURRENT_TIMESTAMP,

        FOREIGN KEY(assessment_id)
            REFERENCES assessments(id),

        FOREIGN KEY(trainee_id)
            REFERENCES users(id)

    );


    CREATE TABLE IF NOT EXISTS feedback (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        trainee_id INTEGER,

        course_id INTEGER,

        rating INTEGER,

        message TEXT,

        created_at TEXT DEFAULT CURRENT_TIMESTAMP,

        FOREIGN KEY(trainee_id)
            REFERENCES users(id),

        FOREIGN KEY(course_id)
            REFERENCES courses(id)

    );


    CREATE TABLE IF NOT EXISTS notifications (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        title TEXT NOT NULL,

        message TEXT NOT NULL,

        kind TEXT DEFAULT 'Announcement',

        created_at TEXT DEFAULT CURRENT_TIMESTAMP

    );


    CREATE TABLE IF NOT EXISTS resources (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        course_id INTEGER,

        trainer_id INTEGER,

        title TEXT NOT NULL,

        filename TEXT NOT NULL,

        resource_type TEXT DEFAULT 'Study Material',

        FOREIGN KEY(course_id)
            REFERENCES courses(id),

        FOREIGN KEY(trainer_id)
            REFERENCES users(id)

    );


    CREATE TABLE IF NOT EXISTS competency (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        subject TEXT NOT NULL,

        skill TEXT NOT NULL

    );

    """

    db.executescript(schema)


    # -----------------------------------------------------
    # DEMO USERS
    # -----------------------------------------------------

    users = [

        (
            "Priya Sharma",
            "trainee@capacityconnect.com",
            "trainee123",
            "trainee",
            1,
            "B.Sc. in Computer Science",
            "2 years",
            "Data Science, Meteorology",
            "Python, SQL, Data Analysis",
            "Python Certification, Data Analysis Workshop"
        ),

        (
            "Rohit Verma",
            "trainer@capacityconnect.com",
            "trainer123",
            "trainer",
            1,
            "M.Tech. Computer Science",
            "8 years",
            "Training, Data Analytics",
            "Python, SQL, Statistics, Data Visualization",
            "Trainer Excellence Award"
        ),

        (
            "System Admin",
            "admin@capacityconnect.com",
            "admin123",
            "admin",
            1,
            "M.Sc. Atmospheric Science",
            "10 years",
            "Capacity Building",
            "Training Management, Analytics, Governance",
            "Administration Certification"
        )

    ]


    for u in users:

        exists = db.execute(
            "SELECT id FROM users WHERE email=?",
            (u[1],)
        ).fetchone()

        if not exists:

            db.execute(
                """
                INSERT INTO users
                (
                    name,
                    email,
                    password,
                    role,
                    approved,
                    qualification,
                    experience,
                    interests,
                    skills,
                    certificates
                )
                VALUES (?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    u[0],
                    u[1],
                    generate_password_hash(u[2]),
                    u[3],
                    u[4],
                    u[5],
                    u[6],
                    u[7],
                    u[8],
                    u[9]
                )
            )


    trainer_id = db.execute(
        """
        SELECT id
        FROM users
        WHERE email='trainer@capacityconnect.com'
        """
    ).fetchone()[0]


    # -----------------------------------------------------
    # COURSES
    # -----------------------------------------------------

    courses = [

        (
            "Python for Data Analysis",
            "Data Analytics",
            "Learn Python, pandas and practical data analysis.",
            trainer_id,
            "4 weeks",
            "Beginner"
        ),

        (
            "Machine Learning Basics",
            "Machine Learning",
            "Build a foundation in supervised and unsupervised learning.",
            trainer_id,
            "6 weeks",
            "Intermediate"
        ),

        (
            "Weather Forecasting",
            "Meteorology",
            "Introduction to modern weather forecasting concepts.",
            trainer_id,
            "5 weeks",
            "Intermediate"
        ),

        (
            "Data Visualization",
            "Data Analytics",
            "Create useful charts and communicate data insights.",
            trainer_id,
            "3 weeks",
            "Beginner"
        )

    ]


    for c in courses:

        exists = db.execute(
            "SELECT id FROM courses WHERE title=?",
            (c[0],)
        ).fetchone()

        if not exists:

            db.execute(
                """
                INSERT INTO courses
                (
                    title,
                    subject,
                    description,
                    trainer_id,
                    duration,
                    level
                )
                VALUES (?,?,?,?,?,?)
                """,
                c
            )


    # -----------------------------------------------------
    # QUESTIONS
    # -----------------------------------------------------

    course_id = db.execute(
        """
        SELECT id
        FROM courses
        WHERE title='Python for Data Analysis'
        """
    ).fetchone()[0]


    questions = [

        (
            course_id,
            "Python",
            "Which library is commonly used for tabular data analysis?",
            "NumPy",
            "pandas",
            "Flask",
            "SQLite",
            "B",
            "Easy"
        ),

        (
            course_id,
            "Python",
            "Which data structure stores key-value pairs?",
            "List",
            "Tuple",
            "Dictionary",
            "Set",
            "C",
            "Easy"
        ),

        (
            course_id,
            "Python",
            "What is a Python function used for?",
            "Repeating reusable logic",
            "Only storing images",
            "Creating hardware",
            "Formatting a disk",
            "A",
            "Easy"
        ),

        (
            course_id,
            "Python",
            "Which keyword defines a function?",
            "func",
            "define",
            "def",
            "function",
            "C",
            "Easy"
        ),

        (
            course_id,
            "Python",
            "Which library is popular for plotting in Python?",
            "Matplotlib",
            "SQLite",
            "Flask",
            "Werkzeug",
            "A",
            "Medium"
        )

    ]


    for q in questions:

        exists = db.execute(
            "SELECT id FROM questions WHERE question=?",
            (q[2],)
        ).fetchone()

        if not exists:

            db.execute(
                """
                INSERT INTO questions
                (
                    course_id,
                    subject,
                    question,
                    option_a,
                    option_b,
                    option_c,
                    option_d,
                    correct,
                    difficulty
                )
                VALUES (?,?,?,?,?,?,?,?,?)
                """,
                q
            )


    # -----------------------------------------------------
    # DEFAULT ASSESSMENT
    # -----------------------------------------------------

    if not db.execute(
        """
        SELECT id
        FROM assessments
        WHERE title='Python Basics MCQ'
        """
    ).fetchone():

        db.execute(
            """
            INSERT INTO assessments
            (
                title,
                course_id,
                deadline,
                duration,
                created_by
            )
            VALUES (?,?,?,?,?)
            """,
            (
                "Python Basics MCQ",
                course_id,
                "2026-09-30 10:00",
                20,
                trainer_id
            )
        )

        aid = db.execute(
            """
            SELECT id
            FROM assessments
            WHERE title='Python Basics MCQ'
            """
        ).fetchone()[0]

        qids = db.execute(
            """
            SELECT id
            FROM questions
            WHERE course_id=?
            LIMIT 5
            """,
            (course_id,)
        ).fetchall()

        for qid in qids:

            db.execute(
                """
                INSERT OR IGNORE INTO assessment_questions
                VALUES (?,?)
                """,
                (aid, qid[0])
            )


    # -----------------------------------------------------
    # NOTIFICATIONS
    # -----------------------------------------------------

    notices = [

        (
            "New Learning Content",
            "Python for Data Analysis has new study material.",
            "Learning"
        ),

        (
            "Assessment Reminder",
            "Python Basics MCQ is available for enrolled trainees.",
            "Assessment"
        ),

        (
            "Achievement",
            "Capacity Connect pilot learning milestone completed.",
            "Achievement"
        )

    ]


    for n in notices:

        exists = db.execute(
            "SELECT id FROM notifications WHERE title=?",
            (n[0],)
        ).fetchone()

        if not exists:

            db.execute(
                """
                INSERT INTO notifications
                (title,message,kind)
                VALUES (?,?,?)
                """,
                n
            )


    # -----------------------------------------------------
    # COMPETENCIES
    # -----------------------------------------------------

    competencies = [

        ("Data Analytics", "Python"),
        ("Data Analytics", "SQL"),
        ("Data Analytics", "Statistics"),
        ("Data Analytics", "Data Visualization"),

        ("Machine Learning", "Python"),
        ("Machine Learning", "Machine Learning"),

        ("Meteorology", "Weather Forecasting"),
        ("Meteorology", "Data Analysis")

    ]


    for c in competencies:

        exists = db.execute(
            """
            SELECT id
            FROM competency
            WHERE subject=? AND skill=?
            """,
            c
        ).fetchone()

        if not exists:

            db.execute(
                """
                INSERT INTO competency(subject,skill)
                VALUES (?,?)
                """,
                c
            )


    db.commit()

    db.close()


# ---------------------------------------------------------
# GLOBAL VARIABLES FOR HTML
# ---------------------------------------------------------

@app.context_processor
def inject_globals():

    user = None

    if session.get("user_id"):

        user = query(
            "SELECT * FROM users WHERE id=?",
            (session["user_id"],),
            one=True
        )

    return {
        "current_user": user,
        "notifications": query(
            """
            SELECT *
            FROM notifications
            ORDER BY id DESC
            LIMIT 5
            """
        )
    }


# ---------------------------------------------------------
# LOGIN PROTECTION
# ---------------------------------------------------------

def login_required(f):

    @wraps(f)
    def wrapper(*args, **kwargs):

        if not session.get("user_id"):

            flash("Please login first.", "warning")

            return redirect(url_for("login"))

        return f(*args, **kwargs)

    return wrapper


def role_required(*roles):

    def decorator(f):

        @wraps(f)
        def wrapper(*args, **kwargs):

            if not session.get("user_id"):

                return redirect(url_for("login"))

            user = query(
                """
                SELECT role, approved
                FROM users
                WHERE id=?
                """,
                (session["user_id"],),
                one=True
            )

            if (
                not user
                or user["approved"] != 1
                or user["role"] not in roles
            ):

                flash(
                    "You do not have permission to open this page.",
                    "danger"
                )

                return redirect(url_for("dashboard"))

            return f(*args, **kwargs)

        return wrapper

    return decorator


# ---------------------------------------------------------
# HOME
# ---------------------------------------------------------

@app.route("/")
def home():

    return render_template("home.html")


# ---------------------------------------------------------
# REGISTER
# ---------------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"].strip()

        email = request.form["email"].strip().lower()

        password = request.form["password"]

        role = request.form["role"]


        if role not in {"trainee", "trainer"}:

            flash(
                "Please select Trainee or Trainer.",
                "danger"
            )

            return redirect(url_for("register"))


        if query(
            "SELECT id FROM users WHERE email=?",
            (email,),
            one=True
        ):

            flash(
                "An account with this email already exists.",
                "danger"
            )

            return redirect(url_for("register"))


        approved = 1 if role == "trainee" else 0


        execute(
            """
            INSERT INTO users
            (
                name,
                email,
                password,
                role,
                approved
            )
            VALUES (?,?,?,?,?)
            """,
            (
                name,
                email,
                generate_password_hash(password),
                role,
                approved
            )
        )


        if role == "trainer":

            flash(
                "Trainer account created. Please wait for admin approval.",
                "success"
            )

        else:

            flash(
                "Account created. You can login now.",
                "success"
            )


        return redirect(url_for("login"))


    return render_template("register.html")


# ---------------------------------------------------------
# LOGIN
# ---------------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"].strip().lower()

        password = request.form["password"]


        user = query(
            "SELECT * FROM users WHERE email=?",
            (email,),
            one=True
        )


        if user and check_password_hash(
            user["password"],
            password
        ):

            if user["approved"] != 1:

                flash(
                    "Your account is waiting for admin approval.",
                    "warning"
                )

                return redirect(url_for("login"))


            session.clear()

            session["user_id"] = user["id"]

            return redirect(url_for("dashboard"))


        flash(
            "Invalid email or password.",
            "danger"
        )


    return render_template("login.html")

# ---------------------------------------------------------
# FORGOT PASSWORD
# ---------------------------------------------------------

@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()

        user = query(
            "SELECT * FROM users WHERE email=?",
            (email,),
            one=True
        )

        if user:

            serializer = URLSafeTimedSerializer(app.secret_key)

            token = serializer.dumps(
                email,
                salt="password-reset"
            )

            reset_link = url_for(
                "reset_password",
                token=token,
                _external=True
            )

                        msg = EmailMessage()

            msg["Subject"] = "Reset Your Capacity Connect Password"
            msg["From"] = os.getenv("MAIL_DEFAULT_SENDER")
            msg["To"] = email

            msg.set_content(f"""
Hello {user['name']},

We received a request to reset your Capacity Connect password.

Click the link below to create a new password:

{reset_link}

This link will expire in 30 minutes.

If you did not request this, please ignore this email.

Regards,
Capacity Connect Team
""")

            try:
                with smtplib.SMTP(
                    os.getenv("MAIL_SERVER"),
                    int(os.getenv("MAIL_PORT", 587))
                ) as server:

                    server.starttls()

                    server.login(
                        os.getenv("MAIL_USERNAME"),
                        os.getenv("MAIL_PASSWORD")
                    )

                    server.send_message(msg)

            except Exception:
                app.logger.exception("Password reset email failed")

        flash(
            "If an account exists with this email, password reset instructions will be provided.",
            "info"
        )

        return redirect(url_for("login"))

    return render_template("forgot_password.html")


# ---------------------------------------------------------
# RESET PASSWORD
# ---------------------------------------------------------

@app.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):

    serializer = URLSafeTimedSerializer(app.secret_key)

    try:
        email = serializer.loads(
            token,
            salt="password-reset",
            max_age=1800
        )

    except (SignatureExpired, BadSignature):

        flash("The password reset link is invalid or expired.", "danger")
        return redirect(url_for("forgot_password"))

    if request.method == "POST":

        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if len(password) < 8:

            flash("Password must contain at least 8 characters.", "danger")

        elif password != confirm_password:

            flash("Passwords do not match.", "danger")

        else:

            execute(
                """
                UPDATE users
                SET password=?
                WHERE email=?
                """,
                (
                    generate_password_hash(password),
                    email
                )
            )

            flash("Password changed successfully. Please login.", "success")
            return redirect(url_for("login"))

    return render_template("reset_password.html")


# ---------------------------------------------------------
# LOGOUT
# ---------------------------------------------------------

@app.route("/logout")
def logout():

    session.clear()

    flash(
        "You have been logged out.",
        "success"
    )

    return redirect(url_for("home"))


# ---------------------------------------------------------
# DASHBOARD
# ---------------------------------------------------------

@app.route("/dashboard")
@login_required
def dashboard():

    user = query(
        "SELECT * FROM users WHERE id=?",
        (session["user_id"],),
        one=True
    )


    # TRAINEE
    if user["role"] == "trainee":

        enrolled = query(
            """
            SELECT c.*, e.progress
            FROM courses c
            JOIN enrollments e
            ON c.id=e.course_id
            WHERE e.trainee_id=?
            ORDER BY e.id DESC
            """,
            (user["id"],)
        )


        results = query(
            """
            SELECT
                a.*,
                at.score,
                at.total,
                at.completed_at
            FROM attempts at
            JOIN assessments a
            ON a.id=at.assessment_id
            WHERE at.trainee_id=?
            ORDER BY at.id DESC
            LIMIT 5
            """,
            (user["id"],)
        )


        pending = query(
            """
            SELECT *
            FROM assessments
            WHERE id NOT IN
            (
                SELECT assessment_id
                FROM attempts
                WHERE trainee_id=?
            )
            ORDER BY id DESC
            LIMIT 5
            """,
            (user["id"],)
        )


        return render_template(
            "trainee_dashboard.html",
            user=user,
            enrolled=enrolled,
            results=results,
            pending=pending
        )


    # TRAINER
    if user["role"] == "trainer":

        courses = query(
            """
            SELECT *
            FROM courses
            WHERE trainer_id=?
            """,
            (user["id"],)
        )


        questions = query(
            """
            SELECT *
            FROM questions
            ORDER BY id DESC
            """
        )


        trainees = query(
            """
            SELECT COUNT(*) AS n
            FROM users
            WHERE role='trainee'
            AND approved=1
            """,
            one=True
        )["n"]


        return render_template(
            "trainer_dashboard.html",
            user=user,
            courses=courses,
            questions=questions,
            trainees=trainees
        )


    # ADMIN
    stats = {

        "users": query(
            "SELECT COUNT(*) AS n FROM users",
            one=True
        )["n"],

        "trainees": query(
            """
            SELECT COUNT(*) AS n
            FROM users
            WHERE role='trainee'
            """,
            one=True
        )["n"],

        "trainers": query(
            """
            SELECT COUNT(*) AS n
            FROM users
            WHERE role='trainer'
            """,
            one=True
        )["n"],

        "courses": query(
            "SELECT COUNT(*) AS n FROM courses",
            one=True
        )["n"],

        "assessments": query(
            "SELECT COUNT(*) AS n FROM assessments",
            one=True
        )["n"],

        "attempts": query(
            "SELECT COUNT(*) AS n FROM attempts",
            one=True
        )["n"],

        "pending_users": query(
            """
            SELECT COUNT(*) AS n
            FROM users
            WHERE approved=0
            """,
            one=True
        )["n"]

    }


    return render_template(
        "admin_dashboard.html",
        stats=stats
    )


# ---------------------------------------------------------
# PROFILE
# ---------------------------------------------------------

@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():

    user = query(
        "SELECT * FROM users WHERE id=?",
        (session["user_id"],),
        one=True
    )


    if request.method == "POST":

        fields = (

            request.form.get("qualification", ""),

            request.form.get("experience", ""),

            request.form.get("interests", ""),

            request.form.get("skills", ""),

            request.form.get("certificates", ""),

            session["user_id"]

        )


        execute(
            """
            UPDATE users
            SET
                qualification=?,
                experience=?,
                interests=?,
                skills=?,
                certificates=?
            WHERE id=?
            """,
            fields
        )


        flash(
            "Profile updated successfully.",
            "success"
        )


        return redirect(url_for("profile"))


    return render_template(
        "profile.html",
        user=user
    )


# ---------------------------------------------------------
# COURSES
# ---------------------------------------------------------

@app.route("/courses")
@login_required
def courses():

    rows = query(
        """
        SELECT
            c.*,
            u.name AS trainer_name,

            (
                SELECT COUNT(*)
                FROM enrollments e
                WHERE e.course_id=c.id
            ) AS enrolled_count

        FROM courses c

        LEFT JOIN users u
        ON c.trainer_id=u.id

        ORDER BY c.id DESC
        """
    )


    return render_template(
        "courses.html",
        courses=rows
    )


# ---------------------------------------------------------
# COURSE DETAIL
# ---------------------------------------------------------

@app.route("/course/<int:course_id>", methods=["GET", "POST"])
@login_required
def course_detail(course_id):

    course = query(
        """
        SELECT
            c.*,
            u.name AS trainer_name

        FROM courses c

        LEFT JOIN users u
        ON c.trainer_id=u.id

        WHERE c.id=?
        """,
        (course_id,),
        one=True
    )


    if not course:

        flash(
            "Course not found.",
            "danger"
        )

        return redirect(url_for("courses"))


    if request.method == "POST":

        action = request.form.get("action")


        if action == "enroll":

            execute(
                """
                INSERT OR IGNORE INTO enrollments
                (trainee_id, course_id)
                VALUES (?,?)
                """,
                (
                    session["user_id"],
                    course_id
                )
            )


            flash(
                "You are enrolled in this course.",
                "success"
            )


        elif action == "feedback":

            rating = int(
                request.form.get(
                    "rating",
                    5
                )
            )

            message = request.form.get(
                "message",
                ""
            )


            execute(
                """
                INSERT INTO feedback
                (
                    trainee_id,
                    course_id,
                    rating,
                    message
                )
                VALUES (?,?,?,?)
                """,
                (
                    session["user_id"],
                    course_id,
                    rating,
                    message
                )
            )


            flash(
                "Thank you for your feedback.",
                "success"
            )


        return redirect(
            url_for(
                "course_detail",
                course_id=course_id
            )
        )


    resources = query(
        """
        SELECT *
        FROM resources
        WHERE course_id=?
        ORDER BY id DESC
        """,
        (course_id,)
    )


    enrolled = query(
        """
        SELECT id
        FROM enrollments
        WHERE trainee_id=?
        AND course_id=?
        """,
        (
            session["user_id"],
            course_id
        ),
        one=True
    ) is not None


    assessments = query(
        """
        SELECT *
        FROM assessments
        WHERE course_id=?
        ORDER BY id DESC
        """,
        (course_id,)
    )


    return render_template(
        "course_detail.html",
        course=course,
        resources=resources,
        enrolled=enrolled,
        assessments=assessments
    )


# ---------------------------------------------------------
# TAKE ASSESSMENT
# ---------------------------------------------------------

@app.route(
    "/assessment/<int:assessment_id>",
    methods=["GET", "POST"]
)
@role_required("trainee")
def take_assessment(assessment_id):

    assessment = query(
        """
        SELECT
            a.*,
            c.title AS course_title

        FROM assessments a

        LEFT JOIN courses c
        ON c.id=a.course_id

        WHERE a.id=?
        """,
        (assessment_id,),
        one=True
    )


    questions = query(
        """
        SELECT q.*

        FROM questions q

        JOIN assessment_questions aq
        ON aq.question_id=q.id

        WHERE aq.assessment_id=?

        ORDER BY q.id
        """,
        (assessment_id,)
    )


    if request.method == "POST":

        answers = request.form

        score = 0


        for q in questions:

            if answers.get(
                f"q{q['id']}"
            ) == q["correct"]:

                score += 1


        attempt_id = execute(
            """
            INSERT INTO attempts
            (
                assessment_id,
                trainee_id,
                score,
                total
            )
            VALUES (?,?,?,?)
            """,
            (
                assessment_id,
                session["user_id"],
                score,
                len(questions)
            )
        )


        return redirect(
            url_for(
                "assessment_result",
                attempt_id=attempt_id
            )
        )


    return render_template(
        "assessment.html",
        assessment=assessment,
        questions=questions
    )


# ---------------------------------------------------------
# RESULT
# ---------------------------------------------------------

@app.route(
    "/assessment/result/<int:attempt_id>"
)
@login_required
def assessment_result(attempt_id):

    attempt = query(
        """
        SELECT
            at.*,
            a.title,
            c.title AS course_title

        FROM attempts at

        JOIN assessments a
        ON a.id=at.assessment_id

        LEFT JOIN courses c
        ON c.id=a.course_id

        WHERE at.id=?
        """,
        (attempt_id,),
        one=True
    )


    if not attempt:

        return redirect(
            url_for("dashboard")
        )


    return render_template(
        "result.html",
        attempt=attempt
    )


# ---------------------------------------------------------
# FEEDBACK
# ---------------------------------------------------------

@app.route("/feedback")
@role_required("trainee")
def feedback():

    rows = query(
        """
        SELECT
            f.*,
            c.title

        FROM feedback f

        JOIN courses c
        ON c.id=f.course_id

        WHERE f.trainee_id=?

        ORDER BY f.id DESC
        """,
        (session["user_id"],)
    )


    return render_template(
        "feedback.html",
        feedback=rows
    )


# ---------------------------------------------------------
# QUESTION BANK
# ---------------------------------------------------------

@app.route(
    "/trainer/questions",
    methods=["GET", "POST"]
)
@role_required("trainer", "admin")
def question_bank():

    if request.method == "POST":

        execute(
            """
            INSERT INTO questions
            (
                course_id,
                subject,
                question,
                option_a,
                option_b,
                option_c,
                option_d,
                correct,
                difficulty
            )
            VALUES (?,?,?,?,?,?,?,?,?)
            """,
            (
                request.form.get("course_id") or None,

                request.form["subject"],

                request.form["question"],

                request.form["option_a"],

                request.form["option_b"],

                request.form["option_c"],

                request.form["option_d"],

                request.form["correct"],

                request.form.get(
                    "difficulty",
                    "Easy"
                )
            )
        )


        flash(
            "Question added to the bank.",
            "success"
        )


        return redirect(
            url_for("question_bank")
        )


    qs = query(
        """
        SELECT
            q.*,
            c.title AS course_title

        FROM questions q

        LEFT JOIN courses c
        ON c.id=q.course_id

        ORDER BY q.id DESC
        """
    )


    cs = query(
        """
        SELECT *
        FROM courses
        ORDER BY title
        """
    )


    return render_template(
        "question_bank.html",
        questions=qs,
        courses=cs
    )


# ---------------------------------------------------------
# CREATE ASSESSMENT
# ---------------------------------------------------------

@app.route(
    "/trainer/assessment/create",
    methods=["GET", "POST"]
)
@role_required("trainer", "admin")
def create_assessment():

    courses = query(
        """
        SELECT *
        FROM courses
        ORDER BY title
        """
    )


    questions = query(
        """
        SELECT *
        FROM questions
        ORDER BY id
        """
    )


    if request.method == "POST":

        title = request.form["title"]

        course_id = request.form["course_id"]

        deadline = request.form["deadline"]

        duration = int(
            request.form.get(
                "duration",
                20
            )
        )

        selected = request.form.getlist(
            "questions"
        )


        aid = execute(
            """
            INSERT INTO assessments
            (
                title,
                course_id,
                deadline,
                duration,
                created_by
            )
            VALUES (?,?,?,?,?)
            """,
            (
                title,
                course_id,
                deadline,
                duration,
                session["user_id"]
            )
        )


        for qid in selected:

            execute(
                """
                INSERT INTO assessment_questions
                (
                    assessment_id,
                    question_id
                )
                VALUES (?,?)
                """,
                (
                    aid,
                    qid
                )
            )


        flash(
            "Assessment created successfully.",
            "success"
        )


        return redirect(
            url_for("dashboard")
        )


    return render_template(
        "create_assessment.html",
        courses=courses,
        questions=questions
    )


# ---------------------------------------------------------
# TRAINER LIBRARY
# ---------------------------------------------------------

@app.route(
    "/trainer/library",
    methods=["GET", "POST"]
)
@role_required("trainer", "admin")
def trainer_library():

    if request.method == "POST":

        file = request.files.get("file")

        course_id = request.form.get(
            "course_id"
        )

        title = request.form.get(
            "title",
            "Learning Resource"
        )

        rtype = request.form.get(
            "resource_type",
            "Study Material"
        )


        if not file or not file.filename:

            flash(
                "Choose a file first.",
                "danger"
            )


        elif (
            "." not in file.filename
            or file.filename.rsplit(
                ".",
                1
            )[1].lower()
            not in ALLOWED_EXTENSIONS
        ):

            flash(
                "Unsupported file type.",
                "danger"
            )


        else:

            filename = secure_filename(
                file.filename
            )

            file.save(
                os.path.join(
                    UPLOAD_FOLDER,
                    filename
                )
            )


            execute(
                """
                INSERT INTO resources
                (
                    course_id,
                    trainer_id,
                    title,
                    filename,
                    resource_type
                )
                VALUES (?,?,?,?,?)
                """,
                (
                    course_id,
                    session["user_id"],
                    title,
                    filename,
                    rtype
                )
            )


            flash(
                "Resource uploaded to the trainer library.",
                "success"
            )


        return redirect(
            url_for("trainer_library")
        )


    role = query(
        """
        SELECT role
        FROM users
        WHERE id=?
        """,
        (session["user_id"],),
        one=True
    )["role"]


    resources = query(
        """
        SELECT
            r.*,
            c.title AS course_title

        FROM resources r

        LEFT JOIN courses c
        ON c.id=r.course_id

        WHERE r.trainer_id=?
        OR ?='admin'

        ORDER BY r.id DESC
        """,
        (
            session["user_id"],
            role
        )
    )


    courses = query(
        """
        SELECT *
        FROM courses
        ORDER BY title
        """
    )


    return render_template(
        "library.html",
        resources=resources,
        courses=courses
    )


# ---------------------------------------------------------
# FILE DOWNLOAD
# ---------------------------------------------------------

@app.route(
    "/uploads/<path:filename>"
)
@login_required
def uploaded_file(filename):

    return send_from_directory(
        UPLOAD_FOLDER,
        filename,
        as_attachment=False
    )


# ---------------------------------------------------------
# ADMIN USERS
# ---------------------------------------------------------

@app.route("/admin/users")
@role_required("admin")
def admin_users():

    users = query(
        """
        SELECT *
        FROM users
        ORDER BY id DESC
        """
    )


    return render_template(
        "admin_users.html",
        users=users
    )


@app.route(
    "/admin/user/<int:user_id>/<action>"
)
@role_required("admin")
def admin_user_action(
    user_id,
    action
):

    if action == "approve":

        execute(
            """
            UPDATE users
            SET approved=1
            WHERE id=?
            """,
            (user_id,)
        )

        flash(
            "User approved.",
            "success"
        )


    elif action == "reject":

        execute(
            """
            UPDATE users
            SET approved=0
            WHERE id=?
            """,
            (user_id,)
        )

        flash(
            "User access suspended.",
            "warning"
        )


    elif action in {
        "trainee",
        "trainer",
        "admin"
    }:

        execute(
            """
            UPDATE users
            SET role=?
            WHERE id=?
            """,
            (
                action,
                user_id
            )
        )

        flash(
            "Role updated.",
            "success"
        )


    return redirect(
        url_for("admin_users")
    )


# ---------------------------------------------------------
# COMPETENCY MAPPING
# ---------------------------------------------------------

@app.route(
    "/admin/competency",
    methods=["GET", "POST"]
)
@role_required("admin")
def competency_mapping():

    subjects = sorted(
        {
            r["subject"]
            for r in query(
                """
                SELECT DISTINCT subject
                FROM competency
                """
            )
        }
    )


    subject = request.args.get(
        "subject",
        subjects[0]
        if subjects
        else "Data Analytics"
    )


    required = [
        r["skill"]
        for r in query(
            """
            SELECT skill
            FROM competency
            WHERE subject=?
            """,
            (subject,)
        )
    ]


    trainers = query(
        """
        SELECT *
        FROM users
        WHERE role='trainer'
        AND approved=1
        ORDER BY name
        """
    )


    matches = []


    for trainer in trainers:

        skills = {
            x.strip().lower()
            for x in (
                trainer["skills"] or ""
            ).split(",")
            if x.strip()
        }


        matched = [
            s
            for s in required
            if s.lower() in skills
        ]


        score = (
            round(
                (len(matched) / len(required))
                * 100
            )
            if required
            else 0
        )


        matches.append(
            {
                "name": trainer["name"],
                "skills": trainer["skills"],
                "score": score,
                "matched": matched
            }
        )


    matches.sort(
        key=lambda x: x["score"],
        reverse=True
    )


    return render_template(
        "competency.html",
        subjects=subjects,
        subject=subject,
        required=required,
        matches=matches
    )


# ---------------------------------------------------------
# ANNOUNCEMENTS
# ---------------------------------------------------------

@app.route(
    "/admin/announcements",
    methods=["GET", "POST"]
)
@role_required("admin")
def announcements():

    if request.method == "POST":

        execute(
            """
            INSERT INTO notifications
            (
                title,
                message,
                kind
            )
            VALUES (?,?,?)
            """,
            (
                request.form["title"],
                request.form["message"],
                request.form.get(
                    "kind",
                    "Announcement"
                )
            )
        )


        flash(
            "Announcement published on the platform.",
            "success"
        )


        return redirect(
            url_for("announcements")
        )


    rows = query(
        """
        SELECT *
        FROM notifications
        ORDER BY id DESC
        """
    )


    return render_template(
        "announcements.html",
        announcements=rows
    )


# ---------------------------------------------------------
# NOTIFICATIONS
# ---------------------------------------------------------

@app.route("/notifications")
@login_required
def notification_page():

    return render_template(
        "notifications.html",
        notifications=query(
            """
            SELECT *
            FROM notifications
            ORDER BY id DESC
            """
        )
    )


# ---------------------------------------------------------
# CERTIFICATES
# ---------------------------------------------------------

@app.route("/certificates")
@role_required("trainee")
def certificates():

    results = query(
        """
        SELECT
            at.*,
            a.title,
            c.title AS course_title

        FROM attempts at

        JOIN assessments a
        ON a.id=at.assessment_id

        LEFT JOIN courses c
        ON c.id=a.course_id

        WHERE at.trainee_id=?

        AND at.score >= at.total*0.6

        ORDER BY at.id DESC
        """,
        (session["user_id"],)
    )


    return render_template(
        "certificates.html",
        certificates=results
    )


# ---------------------------------------------------------
# START APPLICATION
# ---------------------------------------------------------

if __name__ == "__main__":

    init_db()

    app.run(
        debug=True
    )