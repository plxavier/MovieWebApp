from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_migrate import Migrate
from models import db, User, Movie
from services.omdb_service import fetch_movie_details, search_movies
import sys
import logging
import os
from dotenv import load_dotenv

#loading_env_variables
try:
    load_dotenv()
except Exception as error:
    print(f"Error loading .env file: {error}")


#configuring database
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

print(f"📁 Database path: {DB_PATH}")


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


#creating app
try:
    app = Flask(__name__)

    app.config['SQLALCHEMY_DATABASE_URI'] = DB_URI
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = 'movie-app-secret-key'

    db.init_app(app)
    migrate = Migrate(app, db)

    logger.info("Movie App - Flask application created successfully")
    print("Flask application created successfully")
except Exception as error:
    logger.error(f"Error creating Flask application: {error}")
    print(f"Error creating Flask application: {error}")
    sys.exit(1)


#initializing database
def seed_sample_data():
    """Add sample data if database is empty."""
    try:
        if User.query.count() == 0:
            print("📚 Adding sample users...")

            users = [
                User(name="Deb"),
                User(name="Paul"),
                User(name="Alice"),
                User(name="Bob")
            ]
            db.session.add_all(users)
            db.session.commit()
            print(f"Added {len(users)} users!")
        else:
            print(f"📚 Database already has {User.query.count()} users. Skipping seed.")
    except Exception as error:
        print(f"⚠Error adding sample data: {error}")


def init_db():
    """Create database tables and seed sample data if empty."""
    try:
        with app.app_context():
            db.create_all()
            logger.info("Database tables created successfully")
            print("Database tables created successfully")
            print(f"Database created at: {DB_PATH}")
            seed_sample_data()
    except Exception as error:
        logger.error(f"Error initializing database: {error}")
        print(f"Error initializing database: {error}")


#app_routes
@app.route('/')
def index():
    """Home page with movie app info."""
    try:
        total_users = User.query.count()
        total_movies = Movie.query.count()
        recent_movies = Movie.query.order_by(Movie.created_at.desc()).limit(5).all()

        return render_template('index.html',
                               total_users=total_users,
                               total_movies=total_movies,
                               recent_movies=recent_movies)
    except Exception as error:
        logger.error(f"Error in index: {error}")
        return render_template('index.html', error=str(error))


@app.route('/users')
def users():
    """List all users."""
    try:
        all_users = User.query.order_by(User.name).all()
        return render_template('users.html', users=all_users)
    except Exception as error:
        logger.error(f"Error in users: {error}")
        flash(f"Error loading users: {error}", 'error')
        return render_template('users.html', users=[])


@app.route('/users/add', methods=['GET', 'POST'])
def add_user():
    """Add a new user."""
    try:
        if request.method == 'POST':
            try:
                name = request.form.get('name', '').strip()

                if not name:
                    flash('User name is required!', 'error')
                    return render_template('add_user.html')

                # Check if user already exists
                existing_user = User.query.filter_by(name=name).first()
                if existing_user:
                    flash(f'User "{name}" already exists!', 'error')
                    return render_template('add_user.html')

                new_user = User(name=name)
                db.session.add(new_user)
                db.session.commit()

                flash(f'User "{name}" added successfully!', 'success')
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


# ========== MOVIE ROUTES ==========

@app.route('/users/<int:user_id>/add-movie', methods=['GET', 'POST'])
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

                # Fetch movie details from OMDb API
                movie_data = fetch_movie_details(title)

                if not movie_data:
                    flash(f'Movie "{title}" not found. Please check the title and try again.', 'error')
                    return render_template('add_movie.html', user=user)

                # Check if movie already exists for this user
                existing_movie = Movie.query.filter_by(
                    user_id=user_id,
                    title=movie_data['title']
                ).first()

                if existing_movie:
                    flash(f'Movie "{movie_data["title"]}" already in your collection!', 'error')
                    return render_template('add_movie.html', user=user)

                # Add movie to database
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
def edit_movie(user_id, movie_id):
    """Edit a movie in a user's collection."""
    try:
        user = User.query.get_or_404(user_id)
        movie = Movie.query.get_or_404(movie_id)

        # Ensure movie belongs to user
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
def remove_movie(user_id, movie_id):
    """Remove a movie from a user's collection."""
    try:
        movie = Movie.query.get_or_404(movie_id)

        # Ensure movie belongs to user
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
def api_users():
    """API endpoint for users."""
    try:
        users = User.query.all()
        return jsonify([user.to_dict() for user in users])
    except Exception as error:
        logger.error(f"Error in api_users: {error}")
        return jsonify({'error': str(error)}), 500


# ========== ERROR HANDLERS ==========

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
        print("MovieWebApp - CineScope")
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