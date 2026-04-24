from flask import Flask, render_template, request, redirect, session
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
import requests
from recommendation_engine import init_model, recommend_jobs

app = Flask(__name__)
app.secret_key = "secret"

# Load model


# ---------------- HOME ----------------
@app.route('/')
def index():
    # 🔒 If user NOT logged in → redirect to login
    if 'user' not in session:
        return redirect('/login')

    return render_template("index.html")

# ---------------- SIGNUP ----------------
@app.route('/signup', methods=['GET','POST'])
def signup():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = generate_password_hash(request.form['password'])

        conn = sqlite3.connect("jobs.db")
        cursor = conn.cursor()

        cursor.execute(
            "INSERT INTO auth_users (name,email,password) VALUES (?,?,?)",
            (name,email,password)
        )

        conn.commit()
        conn.close()

        # ✅ After signup → go to login
        return redirect('/login')

    return render_template("signup.html")

# ---------------- LOGIN ----------------
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        conn = sqlite3.connect("jobs.db")
        cursor = conn.cursor()

        user = cursor.execute(
            "SELECT * FROM auth_users WHERE email=?",
            (email,)
        ).fetchone()

        if user and check_password_hash(user[3], password):
            session['user'] = user[1]

            # ✅ Redirect to homepage after login
            return redirect('/')

        return "Invalid credentials"

    return render_template("login.html")



@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect('/')


# ---------------- RECOMMEND ----------------

def fetch_live_jobs(query, location):
    import requests

    app_id = "eb3eac73"
    app_key = "1540c5dba2e98bfa4a959485f0e14a95"
    all_jobs = []
    for page in range(1,6):
        url = f"https://api.adzuna.com/v1/api/jobs/in/search/{page}"

        params = {
            "app_id": app_id,
            "app_key": app_key,
            "what": query,
            "where": location,
            "results_per_page":20
        }

        response = requests.get(url, params=params)
        data = response.json()


        for job in data.get("results", []):
            all_jobs.append({
                "title": job.get("title", ""),
                "company": job.get("company", {}).get("display_name", ""),
                "location": job.get("location", {}).get("display_name", ""),
                "description": job.get("description", ""),
                "skills": job.get("description", ""),
                "apply_link": job.get("redirect_url", "#")
            })

    return all_jobs

@app.route('/recommend', methods=['POST', 'GET'])
def recommend():

    if 'user' not in session:
        return redirect('/login')

    import pandas as pd

    query = request.form.get('skills') or request.args.get('skills') or ""
    location = request.form.get('location') or request.args.get('location') or ""

    if not query:
        return redirect('/')

    page = int(request.args.get('page', 1))

    jobs = fetch_live_jobs(query, location)

    df = pd.DataFrame(jobs)

    vectorizer, tfidf, df = init_model(df)

    results = recommend_jobs(query, location, df, vectorizer, tfidf, top_n=100)

    # Pagination
    per_page = 10
    start = (page - 1) * per_page
    end = start + per_page

    paginated_results = results[start:end]

    total_pages = (len(results) // per_page) + 1

    return render_template(
        "index.html",
        results=paginated_results,
        page=page,
        total_pages=total_pages,
        skills=query,
        location=location
    )

@app.route('/save_job', methods=['POST'])
def save_job():

    if 'user' not in session:
        return {"error": "Not logged in"}

    data = request.get_json()

    user = session['user']

    status = data.get("status", "saved")  # 🔥 default = saved

    conn = sqlite3.connect("jobs.db")
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO user_jobs (user_email, job_title, company, location, apply_link, status)
    VALUES (?, ?, ?, ?, ?, ?)
    """, (user, data['title'], data['company'], data['location'], data['link'], status))

    conn.commit()
    conn.close()

    return {"message": "done"}

@app.route('/apply_job', methods=['POST'])
def apply_job():

    if 'user' not in session:
        return {"error": "Not logged in"}

    data = request.get_json()
    user = session['user']

    conn = sqlite3.connect("jobs.db")
    cursor = conn.cursor()

    cursor.execute("""
    UPDATE user_jobs
    SET status='applied'
    WHERE user_email=? AND job_title=?
    """, (user, data['title']))

    conn.commit()
    conn.close()

    return {"message": "applied"}

@app.route('/my_jobs')
def my_jobs():
    if 'user' not in session:
        return redirect('/login')

    user = session['user']

    conn = sqlite3.connect("jobs.db")
    cursor = conn.cursor()

    jobs = cursor.execute("""
    SELECT job_title, company, location, apply_link, status
    FROM user_jobs
    WHERE user_email=?
    """, (user,)).fetchall()

    conn.close()

    return render_template("my_jobs.html", jobs=jobs)
# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(debug=True)