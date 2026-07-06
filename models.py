from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationship with movies
    movies = db.relationship('Movie', backref='user', lazy=True, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<User {self.name}>'

    def to_dict(self):
        try:
            return {
                'id': self.id,
                'name': self.name,
                'movie_count': len(self.movies),
                'created_at': self.created_at.isoformat() if self.created_at else None
            }
        except Exception as error:
            print(f"Error converting User to dict: {error}")
            return {}


class Movie(db.Model):
    __tablename__ = 'movies'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    year = db.Column(db.String(10))
    imdb_id = db.Column(db.String(20))
    poster_url = db.Column(db.String(300))
    plot = db.Column(db.Text)
    rating = db.Column(db.Float)
    watched = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Foreign key to User
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    def __repr__(self):
        return f'<Movie {self.title}>'

    def to_dict(self):
        try:
            return {
                'id': self.id,
                'title': self.title,
                'year': self.year,
                'imdb_id': self.imdb_id,
                'poster_url': self.poster_url,
                'plot': self.plot,
                'rating': self.rating,
                'watched': self.watched,
                'user_id': self.user_id,
                'user_name': self.user.name if self.user else None,
                'created_at': self.created_at.isoformat() if self.created_at else None
            }
        except Exception as error:
            print(f"Error converting Movie to dict: {error}")
            return {}