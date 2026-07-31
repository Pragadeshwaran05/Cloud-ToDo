from flask import Flask, render_template, request, redirect, session, flash
import sqlite3
import bcrypt
app = Flask(__name__)
app.secret_key = "cloudtodo_secret_key"
def create_users_table():

    conn = sqlite3.connect("cloudtodo.db")

    cur = conn.cursor()


    cur.execute("""
    CREATE TABLE IF NOT EXISTS users(

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        username TEXT,

        email TEXT UNIQUE,

        password TEXT

    )
    """)


    conn.commit()

    conn.close()



create_users_table()

# -----------------------------
# Database Connection
# -----------------------------
def get_db():
    conn = sqlite3.connect("cloudtodo.db")
    conn.row_factory = sqlite3.Row
    return conn


# -----------------------------
# Home
# -----------------------------
@app.route("/")
def home():
    return render_template("index.html")


# -----------------------------
# Register
# -----------------------------
@app.route("/register", methods=["GET","POST"])
def register():

    if request.method=="POST":

        username=request.form["username"]

        email=request.form["email"]

        password=request.form["password"]


        hashed=bcrypt.hashpw(
            password.encode("utf-8"),
            bcrypt.gensalt()
        )


        conn=sqlite3.connect("cloudtodo.db")

        cur=conn.cursor()


        cur.execute("""
        INSERT INTO users
        (username,email,password)

        VALUES(?,?,?)
        """,
        (
            username,
            email,
            hashed.decode("utf-8")
        ))


        conn.commit()

        conn.close()


        flash("Registration Successful")

        return redirect("/login")


    return render_template("register.html")
# -----------------------------
# Login
# -----------------------------
@app.route("/login", methods=["GET","POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]


        conn = sqlite3.connect("cloudtodo.db")
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()


        cur.execute(
            "SELECT * FROM users WHERE email=?",
            (email,)
        )


        user = cur.fetchone()


        conn.close()


        if user:

            if bcrypt.checkpw(
                password.encode("utf-8"),
                user["password"].encode("utf-8")
            ):

                session["user_id"] = user["id"]
                session["username"] = user["username"]

                return redirect("/dashboard")


        flash("Invalid Email or Password")


    return render_template("login.html")
# -----------------------------
# Dashboard
# -----------------------------
@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect("/login")

    conn = sqlite3.connect("cloudtodo.db")
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # Get all tasks of logged-in user
    cur.execute("""
        SELECT * FROM tasks
        WHERE user_id=?
        ORDER BY id DESC
    """, (session["user_id"],))

    tasks = cur.fetchall()

    # Statistics
    cur.execute("SELECT COUNT(*) FROM tasks WHERE user_id=?", (session["user_id"],))
    total = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM tasks WHERE user_id=? AND status='Completed'", (session["user_id"],))
    completed = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM tasks WHERE user_id=? AND status='Pending'", (session["user_id"],))
    pending = cur.fetchone()[0]

    conn.close()

    return render_template(
        "dashboard.html",
        username=session["username"],
        tasks=tasks,
        total=total,
        completed=completed,
        pending=pending
    )
# -----------------------------
# Add Task
# -----------------------------
@app.route("/add-task", methods=["GET", "POST"])
def add_task():

    if request.method == "POST":

        title = request.form["title"]
        description = request.form["description"]
        priority = request.form["priority"]
        due_date = request.form["due_date"]

        conn = sqlite3.connect("cloudtodo.db")
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO tasks
            (user_id, title, description, priority, due_date)
            VALUES (?, ?, ?, ?, ?)
        """, (
            session["user_id"],
            title,
            description,
            priority,
            due_date
        ))

        conn.commit()
        conn.close()

        return redirect("/dashboard")

    return render_template("add_task.html")
# -----------------------------
# Logout
# -----------------------------
@app.route("/logout")
def logout():

    session.clear()

    return redirect("/")



@app.route("/delete-task/<int:id>")
def delete_task(id):

    if "user_id" not in session:
        return redirect("/login")

    conn = sqlite3.connect("cloudtodo.db")
    cur = conn.cursor()

    cur.execute("""
        DELETE FROM tasks
        WHERE id=? AND user_id=?
    """,
    (id, session["user_id"]))


    conn.commit()
    conn.close()

    return redirect("/dashboard")

@app.route("/complete-task/<int:id>")
def complete_task(id):

    if "user_id" not in session:
        return redirect("/login")


    conn = sqlite3.connect("cloudtodo.db")
    cur = conn.cursor()


    cur.execute("""
        UPDATE tasks
        SET status='Completed'
        WHERE id=? AND user_id=?
    """,
    (
        id,
        session["user_id"]
    ))


    conn.commit()
    conn.close()


    return redirect("/dashboard")

@app.route("/edit-task/<int:id>", methods=["GET","POST"])
def edit_task(id):

    if "user_id" not in session:
        return redirect("/login")


    conn = sqlite3.connect("cloudtodo.db")
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()


    # Get existing task

    cur.execute("""
        SELECT * FROM tasks
        WHERE id=? AND user_id=?
    """,
    (
        id,
        session["user_id"]
    ))


    task = cur.fetchone()



    if request.method == "POST":


        title = request.form["title"]

        description = request.form["description"]

        priority = request.form["priority"]

        due_date = request.form["due_date"]



        cur.execute("""
            UPDATE tasks

            SET title=?,
                description=?,
                priority=?,
                due_date=?

            WHERE id=? AND user_id=?

        """,
        (
            title,
            description,
            priority,
            due_date,
            id,
            session["user_id"]
        ))



        conn.commit()

        conn.close()


        return redirect("/dashboard")



    conn.close()


    return render_template(
        "edit_task.html",
        task=task
    )



@app.route("/calendar")
def calendar():

    if "user_id" not in session:
        return redirect("/login")


    conn = sqlite3.connect("cloudtodo.db")

    conn.row_factory = sqlite3.Row

    cur = conn.cursor()



    # Upcoming tasks

    cur.execute("""
        SELECT * FROM tasks
        WHERE user_id=?
        AND due_date >= date('now')
        ORDER BY due_date ASC
    """,
    (
        session["user_id"],
    ))


    upcoming = cur.fetchall()



    # Completed tasks

    cur.execute("""
        SELECT * FROM tasks
        WHERE user_id=?
        AND status='Completed'
        ORDER BY due_date DESC
    """,
    (
        session["user_id"],
    ))


    completed = cur.fetchall()



    conn.close()


    return render_template(
        "calendar.html",
        upcoming=upcoming,
        completed=completed
    )

from flask import jsonify
@app.route("/calendar-events")
def calendar_events():

    if "user_id" not in session:
        return jsonify([])


    conn = sqlite3.connect("cloudtodo.db")

    conn.row_factory = sqlite3.Row

    cur = conn.cursor()



    cur.execute("""
        SELECT *
        FROM tasks
        WHERE user_id=?
    """,
    (
        session["user_id"],
    ))



    tasks = cur.fetchall()


    events=[]



    for task in tasks:


        color="#22c55e"


        if task["status"]=="Pending":

            color="#2563eb"



        events.append({

            "title":task["title"],

            "start":task["due_date"],

            "color":color,


            "extendedProps":{

                "status":task["status"],

                "priority":task["priority"]

            }

        })



    conn.close()



    return jsonify(events)

@app.route("/profile")
def profile():

    if "user_id" not in session:
        return redirect("/login")


    conn = sqlite3.connect("cloudtodo.db")

    conn.row_factory = sqlite3.Row

    cur = conn.cursor()



    # User details

    cur.execute("""
        SELECT *
        FROM users
        WHERE id=?
    """,
    (
        session["user_id"],
    ))


    user = cur.fetchone()



    # Total tasks

    cur.execute("""
        SELECT COUNT(*)
        FROM tasks
        WHERE user_id=?
    """,
    (
        session["user_id"],
    ))

    total = cur.fetchone()[0]



    # Completed

    cur.execute("""
        SELECT COUNT(*)
        FROM tasks
        WHERE user_id=?
        AND status='Completed'
    """,
    (
        session["user_id"],
    ))

    completed = cur.fetchone()[0]



    # Pending

    pending = total - completed



    conn.close()



    if total > 0:

        score = round((completed/total)*100)

    else:

        score = 0



    return render_template(
        "profile.html",
        user=user,
        total=total,
        completed=completed,
        pending=pending,
        score=score
    )

@app.route("/priority")
def priority():

    if "user_id" not in session:
        return redirect("/login")


    conn = sqlite3.connect("cloudtodo.db")

    conn.row_factory = sqlite3.Row

    cur = conn.cursor()


    cur.execute("""
        SELECT *
        FROM tasks
        WHERE user_id=?
        ORDER BY 
        CASE priority
            WHEN 'High' THEN 1
            WHEN 'Medium' THEN 2
            WHEN 'Low' THEN 3
        END
    """,
    (
        session["user_id"],
    ))


    tasks = cur.fetchall()


    conn.close()


    return render_template(
        "priority.html",
        tasks=tasks
    )

@app.route("/my-tasks")
def my_tasks():

    if "user_id" not in session:
        return redirect("/login")


    conn = sqlite3.connect("cloudtodo.db")

    conn.row_factory = sqlite3.Row

    cur = conn.cursor()


    cur.execute("""
        SELECT *
        FROM tasks
        WHERE user_id=?
        ORDER BY created_at DESC
    """,
    (
        session["user_id"],
    ))


    tasks = cur.fetchall()


    conn.close()


    return render_template(
        "my_tasks.html",
        tasks=tasks
    )
# -----------------------------
# Run
# -----------------------------
if __name__ == "__main__":
    app.run(debug=True)
