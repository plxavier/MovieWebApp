cat > README.md << 'EOF'
# 🎬 MovieWebApp

A Flask web app to manage your movie collection. Search movies via OMDb API, add them to your personal library, and keep track of what you've watched.

## Features

- User authentication (signup, login, logout)
- Admin and user roles
- Search movies using OMDb API
- Add, view, edit, and delete movies
- Responsive design

## Tech Stack

- Python 3
- Flask
- SQLAlchemy
- SQLite
- Flask-Login
- OMDb API

## Setup

### 1. Clone the repo
git clone https://github.com/plxavier/MovieWebApp.git
cd MovieWebApp

### 2. Create virtual environment
python3 -m venv venv
source venv/bin/activate

### 3. Install dependencies
pip install -r requirements.txt

### 4. Create .env file
API_KEY=your_omdb_api_key
ADMIN_PASSWORD=your_password

### 5. Run the app
python app.py


## Default Admin
Username: admin


## For Demo

[🎬 CineScope](https://paulxavier.pythonanywhere.com)

## Dependencies

Flask==2.3.2
Flask-SQLAlchemy==3.1.1
Flask-Login==0.6.2
python-dotenv==1.0.0
requests==2.31.0

