from flask import Flask, render_template, request, redirect, url_for, session, flash, g
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os

app = Flask(__name__)
app.secret_key = "supersecretkey123"  # Replace with a secure key for production.
DB_PATH = os.path.join(os.path.dirname(__file__), "quiz.db")


def get_db():
    """Open a database connection and return the connection object."""
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DB_PATH)
        db.row_factory = sqlite3.Row
    return db


@app.teardown_appcontext
def close_connection(exception):
    """Close the database connection when the application context ends."""
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()


def init_db():
    """Create tables and add default admin user and sample questions."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            is_admin INTEGER DEFAULT 0
        )
    """
    )

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT NOT NULL,
            option_a TEXT NOT NULL,
            option_b TEXT NOT NULL,
            option_c TEXT NOT NULL,
            option_d TEXT NOT NULL,
            correct_option TEXT NOT NULL
        )
    """
    )

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            score INTEGER NOT NULL,
            total_questions INTEGER NOT NULL,
            correct_count INTEGER NOT NULL,
            wrong_count INTEGER NOT NULL,
            percentage REAL NOT NULL,
            passed INTEGER NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """
    )

    # Add default admin user if not exists
    cursor.execute("SELECT id FROM users WHERE username = ?", ("admin",))
    if cursor.fetchone() is None:
        cursor.execute(
            "INSERT INTO users (username, password, is_admin) VALUES (?, ?, ?)",
            ("admin", generate_password_hash("admin123"), 1),
        )

    # Add a sample normal user if not exists
    cursor.execute("SELECT id FROM users WHERE username = ?", ("student",))
    if cursor.fetchone() is None:
        cursor.execute(
            "INSERT INTO users (username, password, is_admin) VALUES (?, ?, ?)",
            ("student", generate_password_hash("student123"), 0),
        )

    # Add sample questions only if table is empty
    cursor.execute("SELECT COUNT(*) as count FROM questions")
    if cursor.fetchone()[0] == 0:
        sample_questions = [
            (
                "What is the capital of France?",
                "Berlin",
                "Madrid",
                "Paris",
                "Rome",
                "C",
            ),
            (
                "Which language is used to build Flask apps?",
                "Ruby",
                "Python",
                "Java",
                "Go",
                "B",
            ),
            (
                "What does HTML stand for?",
                "Hyper Text Markup Language",
                "High Transfer Machine Language",
                "Home Tool Markup Language",
                "Hyperlinks and Text Markup Language",
                "A",
            ),
            (
                "Which HTML tag is used for the largest heading?",
                "<h1>",
                "<p>",
                "<div>",
                "<span>",
                "A",
            ),
            (
                "Bootstrap is primarily used for:",
                "Server-side programming",
                "Database management",
                "Responsive UI design",
                "File storage",
                "C",
            ),
        ]
        cursor.executemany(
            "INSERT INTO questions (question, option_a, option_b, option_c, option_d, correct_option) VALUES (?, ?, ?, ?, ?, ?)",
            sample_questions,
        )

    conn.commit()
    conn.close()


def query_db(query, args=(), one=False):
    """Helper to query the database and return results."""
    cur = get_db().execute(query, args)
    rv = cur.fetchall()
    cur.close()
    return (rv[0] if rv else None) if one else rv


def login_required(view):
    """Decorator to require login for a route."""
    def wrapped_view(**kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(**kwargs)
    wrapped_view.__name__ = view.__name__
    return wrapped_view


def admin_required(view):
    """Decorator to require admin privileges."""
    def wrapped_view(**kwargs):
        if "user_id" not in session or not session.get("is_admin"):
            flash("Admin access required.", "danger")
            return redirect(url_for("login"))
        return view(**kwargs)
    wrapped_view.__name__ = view.__name__
    return wrapped_view


@app.route("/")
def root():
    """Redirect to login or home depending on authentication."""
    if "user_id" in session:
        return redirect(url_for("home"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    """Handle user login and authentication."""
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = query_db("SELECT * FROM users WHERE username = ?", (username,), one=True)
        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["is_admin"] = bool(user["is_admin"])
            flash("Logged in successfully.", "success")
            return redirect(url_for("home"))

        flash("Invalid username or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    """Log the user out and clear session data."""
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


@app.route("/home")
@login_required
def home():
    """Show a welcome home page with quiz action."""
    return render_template("home.html")


@app.route("/quiz", methods=["GET", "POST"])
@login_required
def quiz():
    """Display quiz questions and handle submission."""
    questions = query_db("SELECT * FROM questions")
    if request.method == "POST":
        answers = {}
        for question in questions:
            answer = request.form.get(f"question_{question['id']}")
            answers[str(question["id"])] = answer if answer else ""

        total_questions = len(questions)
        correct_count = 0
        wrong_count = 0
        detailed_results = []

        for question in questions:
            qid = str(question["id"])
            selected = answers[qid]
            is_correct = selected == question["correct_option"]
            if selected:
                if is_correct:
                    correct_count += 1
                else:
                    wrong_count += 1
            else:
                wrong_count += 1

            detailed_results.append(
                {
                    "id": question["id"],
                    "question": question["question"],
                    "selected": selected,
                    "correct": question["correct_option"],
                    "options": {
                        "A": question["option_a"],
                        "B": question["option_b"],
                        "C": question["option_c"],
                        "D": question["option_d"],
                    },
                }
            )

        score = correct_count
        percentage = round((correct_count / total_questions) * 100, 2) if total_questions else 0
        passed = 1 if percentage >= 60 else 0

        db = get_db()
        cursor = db.cursor()
        cursor.execute(
            "INSERT INTO results (user_id, score, total_questions, correct_count, wrong_count, percentage, passed) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (session["user_id"], score, total_questions, correct_count, wrong_count, percentage, passed),
        )
        result_id = cursor.lastrowid
        db.commit()

        session["last_result_id"] = result_id
        session["last_result_data"] = detailed_results
        return redirect(url_for("result", result_id=result_id))

    return render_template("quiz.html", questions=questions)


@app.route("/result/<int:result_id>")
@login_required
def result(result_id):
    """Display the quiz result summary and review answers."""
    result = query_db("SELECT r.*, u.username FROM results r JOIN users u ON r.user_id = u.id WHERE r.id = ?", (result_id,), one=True)
    if not result or result["user_id"] != session["user_id"]:
        flash("Result not found or access denied.", "danger")
        return redirect(url_for("home"))

    detailed_results = session.get("last_result_data", [])
    return render_template(
        "result.html",
        result=result,
        detailed_results=detailed_results,
    )


@app.route("/admin")
@admin_required
def admin_dashboard():
    """Show the admin dashboard overview."""
    question_count = query_db("SELECT COUNT(*) as count FROM questions", one=True)["count"]
    result_count = query_db("SELECT COUNT(*) as count FROM results", one=True)["count"]
    user_count = query_db("SELECT COUNT(*) as count FROM users", one=True)["count"]
    return render_template(
        "admin_dashboard.html",
        question_count=question_count,
        result_count=result_count,
        user_count=user_count,
    )


@app.route("/admin/questions")
@admin_required
def admin_questions():
    """Admin page to view and manage quiz questions."""
    questions = query_db("SELECT * FROM questions ORDER BY id")
    return render_template("admin_questions.html", questions=questions)


@app.route("/admin/add", methods=["GET", "POST"])
@admin_required
def admin_add_question():
    """Allow admin to add a new quiz question."""
    if request.method == "POST":
        question_text = request.form.get("question", "").strip()
        option_a = request.form.get("option_a", "").strip()
        option_b = request.form.get("option_b", "").strip()
        option_c = request.form.get("option_c", "").strip()
        option_d = request.form.get("option_d", "").strip()
        correct_option = request.form.get("correct_option", "").strip().upper()

        if not all([question_text, option_a, option_b, option_c, option_d, correct_option]):
            flash("All fields are required.", "warning")
        elif correct_option not in ["A", "B", "C", "D"]:
            flash("Correct option must be A, B, C, or D.", "warning")
        else:
            db = get_db()
            db.execute(
                "INSERT INTO questions (question, option_a, option_b, option_c, option_d, correct_option) VALUES (?, ?, ?, ?, ?, ?)",
                (question_text, option_a, option_b, option_c, option_d, correct_option),
            )
            db.commit()
            flash("Question added successfully.", "success")
            return redirect(url_for("admin_questions"))

    return render_template("admin_edit_question.html", action="Add", question=None)


@app.route("/admin/edit/<int:question_id>", methods=["GET", "POST"])
@admin_required
def admin_edit_question(question_id):
    """Allow admin to edit an existing quiz question."""
    question = query_db("SELECT * FROM questions WHERE id = ?", (question_id,), one=True)
    if not question:
        flash("Question not found.", "danger")
        return redirect(url_for("admin_questions"))

    if request.method == "POST":
        question_text = request.form.get("question", "").strip()
        option_a = request.form.get("option_a", "").strip()
        option_b = request.form.get("option_b", "").strip()
        option_c = request.form.get("option_c", "").strip()
        option_d = request.form.get("option_d", "").strip()
        correct_option = request.form.get("correct_option", "").strip().upper()

        if not all([question_text, option_a, option_b, option_c, option_d, correct_option]):
            flash("All fields are required.", "warning")
        elif correct_option not in ["A", "B", "C", "D"]:
            flash("Correct option must be A, B, C, or D.", "warning")
        else:
            db = get_db()
            db.execute(
                "UPDATE questions SET question = ?, option_a = ?, option_b = ?, option_c = ?, option_d = ?, correct_option = ? WHERE id = ?",
                (question_text, option_a, option_b, option_c, option_d, correct_option, question_id),
            )
            db.commit()
            flash("Question updated successfully.", "success")
            return redirect(url_for("admin_questions"))

    return render_template("admin_edit_question.html", action="Edit", question=question)


@app.route("/admin/delete/<int:question_id>")
@admin_required
def admin_delete_question(question_id):
    """Allow admin to delete a quiz question."""
    db = get_db()
    db.execute("DELETE FROM questions WHERE id = ?", (question_id,))
    db.commit()
    flash("Question deleted successfully.", "success")
    return redirect(url_for("admin_questions"))


@app.route("/admin/results")
@admin_required
def admin_results():
    """Display all quiz results for admin review."""
    results = query_db(
        "SELECT r.*, u.username FROM results r JOIN users u ON r.user_id = u.id ORDER BY r.timestamp DESC"
    )
    return render_template("admin_results.html", results=results)


if __name__ == "__main__":
    if not os.path.exists(DB_PATH):
        init_db()
    app.run(debug=True)
