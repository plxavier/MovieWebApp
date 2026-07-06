from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from flask_migrate import Migrate
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Movie
from services.omdb_service import fetch_movie_details, search_movies
import sys
import logging
import os
from dotenv import load_dotenv

app = Flask(__name__)

#load environment variables
try:
    load_dotenv()
except Exception as error:
    print(f"Error loading .env file: {error}")


#database configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')


try:
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR, mode=0o777)
        print(f"Created data/ folder at {DATA_DIR}")
except Exception as error:
    print(f"Error creating data directory: {error}")
    sys.exit(1)


DB_PATH = os.path.join(DATA_DIR, 'movies.db')
DB_URI = f'sqlite:///{DB_PATH}'

print(f"Database path: {DB_PATH}")


#logging
try:
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    logger = logging.getLogger(__name__)
except Exception as error:
    print(f"Error configuring logging: {error}")
    sys.exit(1)


#app_creation
try:
    app = Flask(__name__)

    app.config['SQLALCHEMY_DATABASE_URI'] = DB_URI
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'movie-app-secret-key-change-in-production')

    db.init_app(app)
    migrate = Migrate(app, db)

    #flask_login setup
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'

    @login_manager.user_loader
    def load_user(user_id):
        try:
            return User.query.get(int(user_id))
        except Exception as error:
            logger.error(f"Error loading user: {error}")
            return None

    logger.info("Movie App - Flask application created successfully")
    print("Flask application created successfully")
except Exception as error:
    logger.error(f"Error creating Flask application: {error}")
    print(f"Error creating Flask application: {error}")
    sys.exit(1)


#database_initialization
def create_admin_user():
    """Create admin user if it doesn't exist."""
    try:
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin_password = os.getenv('ADMIN_PASSWORD')
            if not admin_password:
                print("ADMIN_PASSWORD not set")
                print("Please set ADMIN_PASSWORD in .env")
                return

            admin = User(
                username='admin',
                email='admin@movieapp.com',
                password_hash=generate_password_hash(admin_password, method='pbkdf2:sha256'),
                role='admin'
            )
            db.session.add(admin)
            db.session.commit()
            print("Admin user created successfully")
        else:
            print("Admin user already exists")
    except Exception as error:
        print(f"Error creating admin: {error}")


def init_db():
    """Create database tables and seed sample data if empty."""
    try:
        with app.app_context():
            db.create_all()
            logger.info("Database tables created successfully")
            print("Database tables created successfully")
            print(f"Database created at: {DB_PATH}")
            create_admin_user()
    except Exception as error:
        logger.error(f"Error initializing database: {error}")
        print(f"Error initializing database: {error}")


#auth_routes
@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login page."""
    try:
        if current_user.is_authenticated:
            return redirect(url_for('index'))

        if request.method == 'POST':
            username = request.form.get('username', '').strip()
            password = request.form.get('password', '')

            if not username or not password:
                flash('Please enter both username and password.', 'error')
                return render_template('login.html')

            user = User.query.filter_by(username=username).first()

            if not user:
                flash('Username not found. Please sign up.', 'error')
                return render_template('login.html')

            if not check_password_hash(user.password_hash, password):
                flash('Incorrect password. Please try again.', 'error')
                return render_template('login.html')

            login_user(user)
            flash(f'Welcome back, {user.username}!', 'success')

            next_page = request.args.get('next')
            if next_page:
                return redirect(next_page)
            return redirect(url_for('index'))

        return render_template('login.html')
    except Exception as error:
        logger.error(f"Error in login: {error}")
        flash(f'Login error: {error}', 'error')
        return render_template('login.html')


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    """User signup page."""
    try:
        if current_user.is_authenticated:
            return redirect(url_for('index'))

        if request.method == 'POST':
            username = request.form.get('username', '').strip()
            email = request.form.get('email', '').strip()
            password = request.form.get('password', '')
            confirm_password = request.form.get('confirm_password', '')

            if not username or not email or not password:
                flash('All fields are required.', 'error')
                return render_template('signup.html')

            if password != confirm_password:
                flash('Passwords do not match.', 'error')
                return render_template('signup.html')

            if len(password) < 6:
                flash('Password must be at least 6 characters.', 'error')
                return render_template('signup.html')

            existing_user = User.query.filter_by(username=username).first()
            if existing_user:
                flash('Username already taken. Please choose another.', 'error')
                return render_template('signup.html')

            existing_email = User.query.filter_by(email=email).first()
            if existing_email:
                flash('Email already registered. Please login.', 'error')
                return render_template('signup.html')

            hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
            new_user = User(
                username=username,
                email=email,
                password_hash=hashed_password,
                role='user'
            )

            db.session.add(new_user)
            db.session.commit()

            flash(f'Account created successfully! Welcome, {username}!', 'success')
            login_user(new_user)
            return redirect(url_for('index'))

        return render_template('signup.html')
    except Exception as error:
        db.session.rollback()
        logger.error(f"Error in signup: {error}")
        flash(f'Signup error: {error}', 'error')
        return render_template('signup.html')


@app.route('/logout')
@login_required
def logout():
    """User logout."""
    try:
        logout_user()
        flash('You have been logged out.', 'info')
    except Exception as error:
        logger.error(f"Error in logout: {error}")
    return redirect(url_for('index'))

#routes
@app.route('/')
def index():
    """Home page with movie app info."""
    try:
        if current_user.is_authenticated:
            total_users = User.query.count()
            total_movies = Movie.query.count()
            recent_movies = Movie.query.filter_by(user_id=current_user.id).order_by(Movie.created_at.desc()).limit(5).all()
            return render_template('index.html',
                                   total_users=total_users,
                                   total_movies=total_movies,
                                   recent_movies=recent_movies,
                                   user=current_user)
        else:
            return render_template('index.html', user=None)
    except Exception as error:
        logger.error(f"Error in index: {error}")
        return render_template('index.html', error=str(error), user=None)


@app.route('/my-movies')
@login_required
def my_movies():
    """Show current user's movie collection."""
    try:
        movies = Movie.query.filter_by(user_id=current_user.id).order_by(Movie.title).all()
        return render_template('my_movies.html', movies=movies, user=current_user)
    except Exception as error:
        logger.error(f"Error in my_movies: {error}")
        flash(f'Error loading movies: {error}', 'error')
        return render_template('my_movies.html', movies=[])


@app.route('/users')
@login_required
def users():
    """List all users (admin view)."""
    try:
        if not current_user.is_admin():
            flash('Admin access required.', 'error')
            return redirect(url_for('index'))
        all_users = User.query.order_by(User.username).all()
        return render_template('users.html', users=all_users)
    except Exception as error:
        logger.error(f"Error in users: {error}")
        flash(f"Error loading users: {error}", 'error')
        return render_template('users.html', users=[])


@app.route('/users/add', methods=['GET', 'POST'])
@login_required
def add_user():
    """Add a new user."""
    try:
        if not current_user.is_admin():
            flash('Admin access required.', 'error')
            return redirect(url_for('index'))

        if request.method == 'POST':
            try:
                username = request.form.get('username', '').strip()
                email = request.form.get('email', '').strip()
                password = request.form.get('password', '')
                role = request.form.get('role', 'user')

                if not username or not email or not password:
                    flash('All fields are required.', 'error')
                    return render_template('add_user.html')

                existing_user = User.query.filter_by(username=username).first()
                if existing_user:
                    flash(f'User "{username}" already exists!', 'error')
                    return render_template('add_user.html')

                hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
                new_user = User(
                    username=username,
                    email=email,
                    password_hash=hashed_password,
                    role=role
                )
                db.session.add(new_user)
                db.session.commit()

                flash(f'User "{username}" added successfully!', 'success')
                return redirect(url_for('users'))

            except Exception as error:
                db.session.rollback()
                logger.error(f"Error adding user: {error}")
                flash(f'Error adding user: {error}', 'error')
                return render_template('add_user.html')

        return render_template('add_user.html')
    except Exception as error:
        logger.error(f"Error in add_user GET: {error}")
        flash(f'Error loading page: {error}', 'error')
        return redirect(url_for('users'))


@app.route('/users/<int:user_id>')
@login_required
def user_movies(user_id):
    """View a user's movie collection."""
    try:
        user = User.query.get_or_404(user_id)
        movies = Movie.query.filter_by(user_id=user_id).order_by(Movie.title).all()
        return render_template('user_movies.html', user=user, movies=movies)
    except Exception as error:
        logger.error(f"Error in user_movies: {error}")
        flash(f'Error loading user: {error}', 'error')
        return redirect(url_for('users'))


@app.route('/users/<int:user_id>/add-movie', methods=['GET', 'POST'])
@login_required
def add_movie(user_id):
    """Add a movie to a user's collection."""
    try:
        user = User.query.get_or_404(user_id)

        if request.method == 'POST':
            try:
                title = request.form.get('title', '').strip()

                if not title:
                    flash('Movie title is required!', 'error')
                    return render_template('add_movie.html', user=user)

                movie_data = fetch_movie_details(title)

                if not movie_data:
                    flash(f'Movie "{title}" not found. Please check the title and try again.', 'error')
                    return render_template('add_movie.html', user=user)

                existing_movie = Movie.query.filter_by(
                    user_id=user_id,
                    title=movie_data['title']
                ).first()

                if existing_movie:
                    flash(f'Movie "{movie_data["title"]}" already in your collection!', 'error')
                    return render_template('add_movie.html', user=user)

                new_movie = Movie(
                    title=movie_data['title'],
                    year=movie_data['year'],
                    imdb_id=movie_data['imdb_id'],
                    poster_url=movie_data['poster_url'],
                    plot=movie_data['plot'],
                    rating=movie_data['rating'],
                    user_id=user_id,
                    watched=False
                )

                db.session.add(new_movie)
                db.session.commit()

                flash(f'Movie "{new_movie.title}" added successfully!', 'success')
                return redirect(url_for('user_movies', user_id=user_id))

            except Exception as error:
                db.session.rollback()
                logger.error(f"Error adding movie: {error}")
                flash(f'Error adding movie: {error}', 'error')
                return render_template('add_movie.html', user=user)

        return render_template('add_movie.html', user=user)
    except Exception as error:
        logger.error(f"Error in add_movie GET: {error}")
        flash(f'Error loading page: {error}', 'error')
        return redirect(url_for('users'))


@app.route('/users/<int:user_id>/edit-movie/<int:movie_id>', methods=['GET', 'POST'])
@login_required
def edit_movie(user_id, movie_id):
    """Edit a movie in a user's collection."""
    try:
        user = User.query.get_or_404(user_id)
        movie = Movie.query.get_or_404(movie_id)

        if movie.user_id != user_id:
            flash('Unauthorized access!', 'error')
            return redirect(url_for('users'))

        if request.method == 'POST':
            try:
                watched = request.form.get('watched') == 'on'
                rating = request.form.get('rating')
                notes = request.form.get('notes', '').strip()

                movie.watched = watched
                movie.rating = float(rating) if rating and rating.isdigit() else None
                movie.notes = notes if notes else None

                db.session.commit()

                flash(f'Movie "{movie.title}" updated successfully!', 'success')
                return redirect(url_for('user_movies', user_id=user_id))

            except Exception as error:
                db.session.rollback()
                logger.error(f"Error updating movie: {error}")
                flash(f'Error updating movie: {error}', 'error')

        return render_template('edit_movie.html', user=user, movie=movie)
    except Exception as error:
        logger.error(f"Error in edit_movie: {error}")
        flash(f'Error loading page: {error}', 'error')
        return redirect(url_for('users'))


@app.route('/users/<int:user_id>/remove-movie/<int:movie_id>', methods=['POST'])
@login_required
def remove_movie(user_id, movie_id):
    """Remove a movie from a user's collection."""
    try:
        movie = Movie.query.get_or_404(movie_id)

        if movie.user_id != user_id:
            flash('Unauthorized access!', 'error')
            return redirect(url_for('users'))

        title = movie.title
        db.session.delete(movie)
        db.session.commit()

        flash(f'Movie "{title}" removed successfully!', 'success')
    except Exception as error:
        db.session.rollback()
        logger.error(f"Error removing movie: {error}")
        flash(f'Error removing movie: {error}', 'error')

    return redirect(url_for('user_movies', user_id=user_id))


#api_endpoints
@app.route('/api/search-movies')
def api_search_movies():
    """Search movies via OMDb API."""
    try:
        query = request.args.get('q', '').strip()

        if not query:
            return jsonify({'error': 'Search query required'}), 400

        results = search_movies(query)
        return jsonify({'results': results})
    except Exception as error:
        logger.error(f"Error in api_search_movies: {error}")
        return jsonify({'error': str(error)}), 500


@app.route('/api/users')
@login_required
def api_users():
    """API endpoint for users."""
    try:
        users = User.query.all()
        return jsonify([user.to_dict() for user in users])
    except Exception as error:
        logger.error(f"Error in api_users: {error}")
        return jsonify({'error': str(error)}), 500


#error_handling
@app.errorhandler(404)
def not_found_error(error):
    logger.warning(f"404 error: {request.url}")
    return render_template('error.html',
                           error_code=404,
                           error_message="Page not found"), 404


@app.errorhandler(500)
def internal_error(error):
    logger.error(f"500 error: {error}")
    db.session.rollback()
    return render_template('error.html',
                           error_code=500,
                           error_message="Internal server error"), 500


#main
if __name__ == '__main__':
    try:
        print("\n" + "=" * 50)
        print("Movie App - CineScope")
        print("Running on http://127.0.0.1:5000")
        print("=" * 50 + "\n")

        init_db()

        app.run(host="0.0.0.0", port=5000, debug=True)
    except KeyboardInterrupt:
        print("\nServer stopped by user.")
        logger.info("Server stopped by user")
    except Exception as error:
        print(f"Error starting server: {error}")
        logger.error(f"Error starting server: {error}")
        sys.exit(1)