import psycopg2
from psycopg2.extras import RealDictCursor
import os
from typing import Optional, List, Dict
import logging
from urllib.parse import urlparse
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime


# Initialize logger
logger = logging.getLogger(__name__)

# Database connection parameters
DEFAULT_DATABASE_URL = 'postgresql://username:password@localhost:5432/news_crawler'

# SQLAlchemy setup - will be initialized later
engine = None
SessionLocal = None
Base = None


# Load environment variables from .env file if it exists
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv is optional

def initialize_database(db_url: str = None):
    """Initialize database connection with the provided URL or from environment"""
    global engine, SessionLocal, Base

    if db_url is None or db_url == "":
        db_url = os.getenv('DATABASE_URL', DEFAULT_DATABASE_URL)

    # SQLAlchemy setup
    engine = create_engine(db_url)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base = declarative_base()

    # Define the NewsArticle class dynamically after Base is initialized
    class NewsArticle(Base):
        """
        SQLAlchemy model for news articles
        """
        __tablename__ = "news_articles"

        id = Column(Integer, primary_key=True, index=True)
        title = Column(String, nullable=False)
        link = Column(String, unique=True, nullable=False)  # Unique constraint to prevent duplicates
        summary = Column(Text)
        pub_date = Column(DateTime)
        author = Column(String)
        categories = Column(String)  # Stored as comma-separated values
        source = Column(String, nullable=False)
        created_at = Column(DateTime, default=datetime.utcnow)
        updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Store the class in the module namespace so it can be accessed
    globals()['NewsArticle'] = NewsArticle

    Base.metadata.create_all(bind=engine)

    return NewsArticle


class DatabaseManager:
    """
    Class to handle database operations
    """

    def __init__(self, db_url: str = None):
        # Initialize database with the provided URL or from environment
        # If no db_url is provided, use the environment variable
        # Only use environment variable if the passed db_url isn't an empty string
        if db_url == "":  # Empty string case
            effective_db_url = os.getenv('DATABASE_URL')
        else:
            effective_db_url = db_url or os.getenv('DATABASE_URL')
        # Make sure to use the DEFAULT_DATABASE_URL if effective_db_url is still None/empty after checking env
        if not effective_db_url:  # This handles both None and empty string
            effective_db_url = DEFAULT_DATABASE_URL
        initialize_database(effective_db_url)
        self.db_url = effective_db_url
        self.connection = None
        self.connect()
    
    def connect(self):
        """Establish connection to the database"""
        try:
            # Parse the database URL
            parsed_url = urlparse(self.db_url)
            self.connection = psycopg2.connect(
                host=parsed_url.hostname,
                port=parsed_url.port,
                database=parsed_url.path.lstrip('/'),
                user=parsed_url.username,
                password=parsed_url.password
            )
            logger.info("Connected to PostgreSQL database")
        except Exception as e:
            logger.error(f"Error connecting to database: {e}")
            raise
    
    def create_tables(self):
        """Create necessary tables if they don't exist"""
        try:
            cursor = self.connection.cursor()
            
            # Create news_articles table
            create_table_query = """
            CREATE TABLE IF NOT EXISTS news_articles (
                id SERIAL PRIMARY KEY,
                title TEXT NOT NULL,
                link VARCHAR(500) UNIQUE NOT NULL,  -- Unique constraint to prevent duplicates
                summary TEXT,
                pub_date TIMESTAMP,
                author VARCHAR(200),
                categories TEXT,  -- Stored as comma-separated values
                source VARCHAR(100) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            
            -- Create indexes for better performance
            CREATE INDEX IF NOT EXISTS idx_articles_link ON news_articles(link);
            CREATE INDEX IF NOT EXISTS idx_articles_source ON news_articles(source);
            CREATE INDEX IF NOT EXISTS idx_articles_pub_date ON news_articles(pub_date);
            """
            
            cursor.execute(create_table_query)
            self.connection.commit()
            cursor.close()
            logger.info("Database tables created successfully")
        except Exception as e:
            logger.error(f"Error creating tables: {e}")
            raise
    
    def article_exists(self, link: str) -> bool:
        """Check if an article with the given link already exists in the database"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "SELECT 1 FROM news_articles WHERE link = %s LIMIT 1;",
                (link,)
            )
            result = cursor.fetchone()
            cursor.close()
            return result is not None
        except Exception as e:
            logger.error(f"Error checking if article exists: {e}")
            return False
    
    def insert_article(self, article: Dict) -> bool:
        """Insert a new article into the database"""
        # Check if article already exists before inserting
        if self.article_exists(article['link']):
            logger.info(f"Article already exists in database: {article['title']}")
            return False  # Indicates duplicate
        
        try:
            cursor = self.connection.cursor()
            insert_query = """
            INSERT INTO news_articles (title, link, summary, pub_date, author, categories, source)
            VALUES (%(title)s, %(link)s, %(summary)s, %(pub_date)s, %(author)s, %(categories)s, %(source)s)
            RETURNING id;
            """
            
            # Convert categories list to comma-separated string
            categories_str = ','.join(article.get('categories', []))
            
            cursor.execute(insert_query, {
                'title': article['title'],
                'link': article['link'],
                'summary': article.get('summary', ''),
                'pub_date': article.get('pub_date'),
                'author': article.get('author', ''),
                'categories': categories_str,
                'source': article.get('source', 'Unknown')
            })
            
            self.connection.commit()
            article_id = cursor.fetchone()[0]
            cursor.close()
            
            logger.info(f"Successfully inserted new article: {article['title']} (ID: {article_id})")
            return True  # Indicates successful insertion
        except Exception as e:
            logger.error(f"Error inserting article: {e}")
            return False
    
    def insert_articles_batch(self, articles: List[Dict]) -> tuple[int, int]:
        """Insert multiple articles, returning count of new and duplicate articles"""
        new_count = 0
        duplicate_count = 0
        
        for article in articles:
            if self.insert_article(article):
                new_count += 1
            else:
                duplicate_count += 1
        
        return new_count, duplicate_count
    
    def get_all_articles(self, limit: int = 100) -> List[Dict]:
        """Retrieve all articles from the database"""
        try:
            cursor = self.connection.cursor(cursor_factory=RealDictCursor)
            cursor.execute("""
                SELECT id, title, link, summary, pub_date, author, categories, source, created_at
                FROM news_articles
                ORDER BY pub_date DESC
                LIMIT %s;
            """, (limit,))
            
            results = cursor.fetchall()
            cursor.close()
            return [dict(row) for row in results]
        except Exception as e:
            logger.error(f"Error retrieving articles: {e}")
            return []
    
    def close_connection(self):
        """Close the database connection"""
        if self.connection:
            self.connection.close()
            logger.info("Database connection closed")


# Dependency to get database session for FastAPI (if needed later)
def get_db():
    db = DatabaseManager()
    try:
        yield db
    finally:
        db.close_connection()
