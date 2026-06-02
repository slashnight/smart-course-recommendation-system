# Smart Course Recommendation System - Administrative Documentation

## Complete Project Structure

Below is the complete folder structure and a breakdown of all the files powering the Smart Course Recommendation System.

```text
SmartCourseRecommendationLogic/
│
├── app.py                   # The core backend application and API logic
├── requirements.txt         # Python package dependencies (Flask)
├── README.md                # Quickstart guide and basic project information
├── Administrative.md        # Administrative documentation (this file)
│
├── templates/               # Frontend directory containing HTML files
│   └── app.html             # The comprehensive UI combining login, signup, and the dynamic dashboard
│
├── .venv/                   # Local Python Virtual Environment containing installed packages
├── .vscode/                 # IDE specific settings and launch configurations
└── __pycache__/             # Compiled Python bytecode cache for faster execution
```

## Component Details

### 1. Backend Service (`app.py`)
This is the main entry point and workhorse of the application. It utilizes the **Flask** web framework to handle HTTP requests.
*   **Authentication**: Manages in-memory user registration, login, and secure sessions.
*   **Course Data**: Maintains a structured dictionary of available courses, their prerequisites, and difficulty levels.
*   **Recommendation Algorithm**: Contains the `calculate_score()` and `recommend_courses()` functions which evaluate a student's completed courses, area of interest, and specifically the prerequisite marks to generate dynamic, unique confidence scores for all remaining courses.
*   **Validation**: Ensures required fields (like area of interest) are provided before processing requests.

### 2. Frontend Interface (`templates/app.html`)
This file houses the complete frontend User Interface, utilizing Jinja2 templating to render dynamic content passed from `app.py`.
*   **Responsive Design**: Utilizes a flexbox grid system to display side-by-side modules (Student Profile and Marks Entry) that collapse smoothly on mobile devices.
*   **Interactive Components**: Features a dynamic Javascript toggle system for selecting courses, making the subject cards change color when clicked.
*   **Slider UI**: Implements a sleek, custom CSS `<input type="range">` color bar slider (red to green) for users to seamlessly input their course marks.
*   **Dynamic Views**: Uses Jinja `{% if mode == ... %}` blocks to switch between the Login view, Signup view, and the main Dashboard view without needing separate HTML files.

### 3. Configuration & Environment (`requirements.txt`, `.venv`, `.vscode`)
*   **`requirements.txt`**: Specifies the necessary Python libraries required to run the project. In this case, `Flask` is the primary dependency.
*   **`.venv`**: The isolated environment where Flask and its dependencies are installed, preventing conflicts with global system Python packages.
*   **`.vscode`**: Contains settings configured for the VSCode editor to streamline debugging and running the application.

## Maintenance Notes
- **Outdated Files Removed**: As of the latest update, obsolete console-based scripts (`main.py`, `test.py`) have been removed to maintain a clean directory focused entirely on the web application.
- **Future Database Integration**: Currently, users and course progress are stored in memory. For production readiness, implementing a database (like SQLite or PostgreSQL) inside `app.py` would be the next administrative priority.
