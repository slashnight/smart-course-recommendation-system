from flask import Flask, redirect, render_template, request, session, url_for
from ai_engine import AIEngine

app = Flask(__name__)
app.secret_key = "smart-course-secret-key"

# ─── Auth ────────────────────────────────────────────────────────────────────
DEMO_USERNAME = "admin"
DEMO_PASSWORD = "admin123"
users = {DEMO_USERNAME: DEMO_PASSWORD}

# ─── Master Skill List ───────────────────────────────────────────────────────
SKILLS = [
    "HTML & CSS", "JavaScript", "Python", "SQL",
    "ReactJS", "Node.js", "FastAPI", "Pandas", "ML Libraries",
    "Figma", "Design Fundamentals",
]

SKILL_ICONS = {
    "HTML & CSS": "🌐", "JavaScript": "⚡", "Python": "🐍", "SQL": "🗄️",
    "ReactJS": "⚛️", "Node.js": "💚", "FastAPI": "🔗", "Pandas": "🐼",
    "ML Libraries": "🧠", "Figma": "🎭", "Design Fundamentals": "🎨",
}

# ─── Career Goals & Requirements ─────────────────────────────────────────────
# Format: { career_goal: { skill: minimum_required_mark } }
JOB_REQUIREMENTS = {
    "Frontend Developer": {
        "HTML & CSS": 80, "JavaScript": 75, "ReactJS": 70,
    },
    "Backend Developer": {
        "Python": 80, "SQL": 70, "FastAPI": 65,
    },
    "Data Analyst": {
        "Python": 65, "SQL": 80, "Pandas": 75,
    },
    "UI/UX Designer": {
        "Figma": 85, "Design Fundamentals": 80,
    },
    "Full Stack Developer": {
        "HTML & CSS": 75, "JavaScript": 75, "ReactJS": 65,
        "Python": 70, "SQL": 65, "Node.js": 65,
    },
    "ML Engineer": {
        "Python": 85, "Pandas": 75, "SQL": 65, "ML Libraries": 70,
    },
}
CAREER_GOALS = list(JOB_REQUIREMENTS.keys())

CAREER_ICONS = {
    "Frontend Developer": "🎨",
    "Backend Developer": "⚙️",
    "Data Analyst": "📊",
    "UI/UX Designer": "✏️",
    "Full Stack Developer": "🚀",
    "ML Engineer": "🤖",
}

# ─── Course Catalog ──────────────────────────────────────────────────────────
# teaches      : which skill this course improves
# output_mark  : the skill mark guaranteed after completing this course
# prerequisites: {skill: minimum_current_mark_to_unlock}
# difficulty   : easy | medium | hard
COURSES = [
    {
        "name": "HTML & CSS Basics",
        "teaches": "HTML & CSS", "output_mark": 50,
        "prerequisites": {}, "difficulty": "easy",
    },
    {
        "name": "Responsive Web Design",
        "teaches": "HTML & CSS", "output_mark": 82,
        "prerequisites": {"HTML & CSS": 40}, "difficulty": "medium",
    },
    {
        "name": "JavaScript Fundamentals",
        "teaches": "JavaScript", "output_mark": 55,
        "prerequisites": {"HTML & CSS": 40}, "difficulty": "medium",
    },
    {
        "name": "Advanced JavaScript",
        "teaches": "JavaScript", "output_mark": 80,
        "prerequisites": {"JavaScript": 40}, "difficulty": "hard",
    },
    {
        "name": "ReactJS Essentials",
        "teaches": "ReactJS", "output_mark": 72,
        "prerequisites": {"JavaScript": 60}, "difficulty": "medium",
    },
    {
        "name": "Python for Beginners",
        "teaches": "Python", "output_mark": 55,
        "prerequisites": {}, "difficulty": "easy",
    },
    {
        "name": "Python Advanced",
        "teaches": "Python", "output_mark": 85,
        "prerequisites": {"Python": 40}, "difficulty": "hard",
    },
    {
        "name": "SQL Fundamentals",
        "teaches": "SQL", "output_mark": 55,
        "prerequisites": {}, "difficulty": "easy",
    },
    {
        "name": "Advanced SQL & Databases",
        "teaches": "SQL", "output_mark": 82,
        "prerequisites": {"SQL": 40}, "difficulty": "medium",
    },
    {
        "name": "FastAPI Development",
        "teaches": "FastAPI", "output_mark": 68,
        "prerequisites": {"Python": 60}, "difficulty": "medium",
    },
    {
        "name": "Data Analysis with Pandas",
        "teaches": "Pandas", "output_mark": 78,
        "prerequisites": {"Python": 50}, "difficulty": "medium",
    },
    {
        "name": "Node.js Backend",
        "teaches": "Node.js", "output_mark": 68,
        "prerequisites": {"JavaScript": 50}, "difficulty": "medium",
    },
    {
        "name": "Figma for UI Designers",
        "teaches": "Figma", "output_mark": 88,
        "prerequisites": {}, "difficulty": "easy",
    },
    {
        "name": "Design Fundamentals",
        "teaches": "Design Fundamentals", "output_mark": 83,
        "prerequisites": {}, "difficulty": "easy",
    },
    {
        "name": "Machine Learning with Scikit-learn",
        "teaches": "ML Libraries", "output_mark": 73,
        "prerequisites": {"Python": 65, "Pandas": 50}, "difficulty": "hard",
    },
]

COURSE_MAP = {c["name"]: c for c in COURSES}
ai_engine = AIEngine(COURSES, JOB_REQUIREMENTS)


# ─── Helper Utilities ────────────────────────────────────────────────────────

def skill_to_key(skill: str) -> str:
    """Convert skill name to a safe HTML form field key."""
    return skill.replace(" ", "_").replace("&", "and").replace("/", "_")


def get_proficiency(mark: int):
    """Return (label, emoji) for a mark value."""
    if mark >= 75:
        return "Advanced", "🟢"
    elif mark >= 40:
        return "Intermediate", "🟡"
    else:
        return "Beginner", "🔴"


def is_course_unlocked(course: dict, skill_marks: dict) -> bool:
    """Return True if all prerequisite skill marks are satisfied."""
    for skill, min_mark in course["prerequisites"].items():
        if skill_marks.get(skill, 0) < min_mark:
            return False
    return True


def calculate_score(course: dict, skill_marks: dict, career_goal: str):
    """
    Score a course based on skill-gap analysis for the chosen career goal.
    Returns (score, explanation, skill_taught, gap_closed, locked, lock_reason)
    """
    skill = course["teaches"]
    current_mark = skill_marks.get(skill, 0)
    output_mark = course["output_mark"]

    # Locked?
    if not is_course_unlocked(course, skill_marks):
        lock_reasons = [
            f"{s} ≥ {m} (you have {skill_marks.get(s, 0)})"
            for s, m in course["prerequisites"].items()
            if skill_marks.get(s, 0) < m
        ]
        return 0, f"Locked — requires: {', '.join(lock_reasons)}", skill, 0, True, lock_reasons

    # Already beyond what this course offers?
    if output_mark <= current_mark:
        return 0, f"Already at {current_mark}/100 in {skill} — beyond this course", skill, 0, False, []

    job_reqs = JOB_REQUIREMENTS.get(career_goal, {})
    required_mark = job_reqs.get(skill)

    if required_mark is not None:
        if current_mark >= required_mark:
            return 5, f"{skill} requirement already met ({current_mark}/{required_mark})", skill, 0, False, []
        gap = required_mark - current_mark
        gap_score = (gap / required_mark) * 60
        gap_closed = max(0, min(output_mark, required_mark) - current_mark)
        is_required = True
    else:
        gap_score = 12
        gap_closed = max(0, output_mark - current_mark)
        is_required = False

    # Difficulty modifier
    diff_penalty = {"hard": 10, "medium": 5, "easy": 0}.get(course["difficulty"], 5)
    diff_label = {"hard": "harder course", "medium": "moderate difficulty", "easy": "easy to start"}.get(
        course["difficulty"], "")

    score = max(0, min(100, int(gap_score - diff_penalty)))

    if is_required:
        explanation = (
            f"Teaches {skill} · Current: {current_mark} → Target: {required_mark} "
            f"(closes gap by {gap_closed}) · {diff_label}"
        )
    else:
        explanation = f"Bonus skill ({skill}) — useful but not required for {career_goal} · {diff_label}"

    return score, explanation, skill, gap_closed, False, []


def recommend_courses(skill_marks: dict, career_goal: str):
    """Return all courses scored and sorted by recommendation strength."""
    recommendations = []
    for course in COURSES:
        score, explanation, skill_taught, gap_closed, locked, lock_reasons = calculate_score(
            course, skill_marks, career_goal
        )
        current = skill_marks.get(skill_taught, 0)
        prof_label, prof_emoji = get_proficiency(current)
        recommendations.append({
            "name": course["name"],
            "score": score,
            "difficulty": course["difficulty"],
            "explanation": explanation,
            "skill_taught": skill_taught,
            "skill_icon": SKILL_ICONS.get(skill_taught, "📚"),
            "gap_closed": gap_closed,
            "current_mark": current,
            "proficiency": prof_label,
            "prof_emoji": prof_emoji,
            "locked": locked,
        })
    recommendations.sort(key=lambda x: x["score"], reverse=True)
    return recommendations


def build_career_progress(skill_marks: dict, career_goal: str):
    """Build per-skill progress breakdown toward a career goal."""
    job_reqs = JOB_REQUIREMENTS.get(career_goal, {})
    progress = []
    for skill, required in job_reqs.items():
        current = skill_marks.get(skill, 0)
        pct = min(100, int((current / required) * 100))
        prof_label, prof_emoji = get_proficiency(current)
        progress.append({
            "skill": skill,
            "skill_icon": SKILL_ICONS.get(skill, "📚"),
            "current": current,
            "required": required,
            "gap": max(0, required - current),
            "pct": pct,
            "met": current >= required,
            "proficiency": prof_label,
            "prof_emoji": prof_emoji,
        })
    return progress


# ─── Template Context Helper ─────────────────────────────────────────────────

def base_context(**kwargs):
    return dict(
        skills=SKILLS,
        skill_icons=SKILL_ICONS,
        career_goals=CAREER_GOALS,
        career_icons=CAREER_ICONS,
        job_requirements=JOB_REQUIREMENTS,
        courses_data=COURSES,
        **kwargs,
    )


# ─── Routes ──────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    if "username" not in session:
        return redirect(url_for("login"))
    return render_template("app.html", mode="dashboard",
                           **base_context(
                               recommendations=None, ai_path=None,
                               ai_schedule=None, ai_stats=None,
                               student=None, career_progress=None,
                               username=session["username"], error_message=None,
                           ))


@app.route("/recommend", methods=["POST"])
def recommend():
    if "username" not in session:
        return redirect(url_for("login"))

    career_goal = request.form.get("career_goal", "").strip()
    action_type = request.form.get("action_type", "recommend")

    # Collect skill marks from sliders
    skill_marks = {}
    for skill in SKILLS:
        key = f"skill_{skill_to_key(skill)}"
        try:
            skill_marks[skill] = int(request.form.get(key, 0))
        except ValueError:
            skill_marks[skill] = 0

    student = {"career_goal": career_goal, "skill_marks": skill_marks}

    recommendations = ai_path = ai_schedule = ai_stats = career_progress = None
    error_message = None

    if not career_goal:
        error_message = "Please select a career goal first."
    else:
        career_progress = build_career_progress(skill_marks, career_goal)

        if action_type == "recommend":
            recommendations = recommend_courses(skill_marks, career_goal)

        elif action_type == "find_path":
            algorithm = request.form.get("algorithm", "BFS")
            path, steps, total_cost, effort_label = ai_engine.search(
                skill_marks, career_goal, algorithm
            )
            if path is None:
                error_message = f"No path found — you may already meet all requirements for {career_goal}! 🎉"
            else:
                # Annotate path with skill info
                ai_path = [
                    {
                        "name": step,
                        "teaches": COURSE_MAP[step]["teaches"],
                        "skill_icon": SKILL_ICONS.get(COURSE_MAP[step]["teaches"], "📚"),
                        "difficulty": COURSE_MAP[step]["difficulty"],
                    }
                    for step in path
                ]
                ai_stats = {
                    "target": career_goal,
                    "steps": steps,
                    "effort": effort_label,
                    "total_cost": total_cost,
                    "algorithm": algorithm,
                }

        elif action_type == "schedule":
            # Only schedule courses that still close a gap for this career goal
            needed = []
            for course in COURSES:
                skill = course["teaches"]
                req = JOB_REQUIREMENTS.get(career_goal, {}).get(skill)
                if req and skill_marks.get(skill, 0) < req and course["output_mark"] > skill_marks.get(skill, 0):
                    needed.append(course["name"])
            if not needed:
                error_message = f"🎉 You already meet all skill requirements for {career_goal}!"
            else:
                schedule, msg = ai_engine.csp_scheduling(needed, skill_marks)
                if schedule:
                    semesters = {}
                    for cname, sem in schedule.items():
                        semesters.setdefault(sem, []).append(cname)
                    ai_schedule = sorted(semesters.items())
                else:
                    error_message = msg

    return render_template("app.html", mode="dashboard",
                           **base_context(
                               recommendations=recommendations,
                               ai_path=ai_path,
                               ai_schedule=ai_schedule,
                               ai_stats=ai_stats,
                               student=student,
                               career_progress=career_progress,
                               username=session["username"],
                               error_message=error_message,
                           ))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        if username in users and users[username] == password:
            session["username"] = username
            return redirect(url_for("index"))
        return render_template("app.html", mode="login",
                               **base_context(
                                   recommendations=None, ai_path=None,
                                   ai_schedule=None, ai_stats=None,
                                   student=None, career_progress=None,
                                   username=None, error_message="Invalid username or password",
                               ))
    return render_template("app.html", mode="login",
                           **base_context(
                               recommendations=None, ai_path=None,
                               ai_schedule=None, ai_stats=None,
                               student=None, career_progress=None,
                               username=None, error_message=None,
                           ))


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        confirm_password = request.form.get("confirm_password", "").strip()
        if not username or not password:
            return render_template("app.html", mode="signup",
                                   **base_context(
                                       recommendations=None, ai_path=None,
                                       ai_schedule=None, ai_stats=None,
                                       student=None, career_progress=None,
                                       username=None, error_message="Username and password are required",
                                   ))
        if username in users:
            return render_template("app.html", mode="signup",
                                   **base_context(
                                       recommendations=None, ai_path=None,
                                       ai_schedule=None, ai_stats=None,
                                       student=None, career_progress=None,
                                       username=None, error_message="Username already exists",
                                   ))
        if password != confirm_password:
            return render_template("app.html", mode="signup",
                                   **base_context(
                                       recommendations=None, ai_path=None,
                                       ai_schedule=None, ai_stats=None,
                                       student=None, career_progress=None,
                                       username=None, error_message="Passwords do not match",
                                   ))
        users[username] = password
        session["username"] = username
        return redirect(url_for("index"))
    return render_template("app.html", mode="signup",
                           **base_context(
                               recommendations=None, ai_path=None,
                               ai_schedule=None, ai_stats=None,
                               student=None, career_progress=None,
                               username=None, error_message=None,
                           ))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)
