# Online Quiz System

A simple Flask-based online quiz system with user login, quiz taking, score calculation, results, and admin question management.

## Features
- User login with SQLite authentication
- Quiz page with multiple-choice questions
- Automatic score calculation and result display
- Admin dashboard to add, edit, delete questions and view all results
- Responsive UI built with Bootstrap

## Setup Instructions
1. Open a terminal in the project folder.
2. Create a virtual environment:
   - `python -m venv venv`
3. Activate the virtual environment:
   - Windows PowerShell: `venv\Scripts\Activate`
4. Install dependencies:
   - `pip install -r requirements.txt`
5. Initialize the database:
   - `python init_db.py`
6. Run the app:
   - `python app.py`
7. Open http://127.0.0.1:5000 in your browser.

## Default Admin Login
- Username: `admin`
- Password: `admin123`

## Files
- `app.py` - main Flask application
- `init_db.py` - creates SQLite database and sample data
- `templates/` - HTML layout and pages
- `static/css/style.css` - custom styling
- `static/js/script.js` - client-side interactions
