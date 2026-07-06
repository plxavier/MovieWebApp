import requests
import os
from dotenv import load_dotenv

# Load environment variables
try:
    load_dotenv()
except Exception as error:
    print(f"Error loading .env file: {error}")

OMDB_API_KEY = os.getenv('API_KEY')
OMDB_URL = 'http://www.omdbapi.com/'


def fetch_movie_details(title):
    """
    Fetch movie details from OMDb API.
    Args:
        title (str): Movie title to search for
    Returns:
        dict: Movie details or None if error
    """
    try:
        if not OMDB_API_KEY:
            print("❌ API_KEY not found in .env file")
            return None

        response = requests.get(OMDB_URL, params={
            't': title,
            'apikey': OMDB_API_KEY,
            'plot': 'short'
        }, timeout=10)

        if response.status_code != 200:
            print(f"❌ API request failed with status: {response.status_code}")
            return None

        data = response.json()

        if data.get('Response') == 'False':
            print(f"❌ Movie not found: {data.get('Error')}")
            return None

        return {
            'title': data.get('Title'),
            'year': data.get('Year'),
            'imdb_id': data.get('imdbID'),
            'poster_url': data.get('Poster') if data.get('Poster') != 'N/A' else None,
            'plot': data.get('Plot'),
            'rating': float(data.get('imdbRating')) if data.get('imdbRating') != 'N/A' else None
        }

    except requests.exceptions.Timeout:
        print(f"❌ Timeout while fetching movie: {title}")
        return None
    except requests.exceptions.ConnectionError:
        print(f"❌ Connection error while fetching movie: {title}")
        return None
    except Exception as error:
        print(f"❌ Error fetching movie details: {error}")
        return None


def search_movies(query):
    """
    Search for movies by title.
    Args:
        query (str): Search query
    Returns:
        list: List of movie search results
    """
    try:
        if not OMDB_API_KEY:
            print("❌ API_KEY not found in .env file")
            return []

        response = requests.get(OMDB_URL, params={
            's': query,
            'apikey': OMDB_API_KEY,
            'type': 'movie'
        }, timeout=10)

        if response.status_code != 200:
            print(f"❌ API request failed with status: {response.status_code}")
            return []

        data = response.json()

        if data.get('Response') == 'False':
            print(f"❌ No movies found: {data.get('Error')}")
            return []

        return data.get('Search', [])

    except Exception as error:
        print(f"❌ Error searching movies: {error}")
        return []