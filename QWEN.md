# Meta News Project Context

## Project Overview

The Meta News project is a comprehensive news aggregation system consisting of one main component:

1. **News Crawler**: A Python-based RSS news crawler that collects news from multiple sources and stores them in a PostgreSQL database

### News Crawler Component

The news crawler is a robust Python application that:

- Fetches news articles from multiple RSS feeds
- Parses and extracts article metadata (title, link, summary, publication date, author)
- Stores articles in PostgreSQL database with duplicate prevention
- Saves articles to JSON files (optional)
- Features configurable RSS sources and comprehensive logging

#### Key Technologies:
- Python 3.8+
- PostgreSQL database
- feedparser (for parsing RSS feeds)
- requests (for HTTP requests)
- BeautifulSoup4 (for HTML parsing)
- SQLAlchemy (for ORM operations)
- psycopg2 (for PostgreSQL connectivity)
- uv (recommended package manager)

#### Project Structure:
```
news_crawler/
├── config/
│   └── rss_sources.json          # RSS feed configuration
├── data/                         # Crawled articles stored here
├── src/
│   ├── crawler.py                # Main crawler implementation
│   └── database.py               # Database utilities and models
├── tests/                        # Test files
├── main.py                       # Entry point script
├── docker-compose.yml            # Docker services for PostgreSQL
├── pyproject.toml               # Project dependencies and metadata
├── .env                          # Environment variables
├── .env.example                  # Example environment variables
└── README.md                     # Documentation
```

#### Database Schema:
The crawler creates a `news_articles` table with the following columns:
- `id` (SERIAL, PRIMARY KEY)
- `title` (TEXT, NOT NULL)
- `link` (VARCHAR(500), UNIQUE, NOT NULL) - Prevents duplicates
- `summary` (TEXT)
- `pub_date` (TIMESTAMP)
- `author` (VARCHAR(200))
- `categories` (TEXT) - Comma-separated values
- `source` (VARCHAR(100), NOT NULL)
- `created_at` (TIMESTAMP)
- `updated_at` (TIMESTAMP)

#### Usage:
- Basic usage: `python main.py`
- With output file: `python main.py --output data/my_articles.json`
- With custom config: `python main.py --config config/my_config.json`
- With custom DB URL: `python main.py --db-url postgresql://user:pass@localhost:5432/news_crawler`


## Building and Running

### News Crawler Setup:

1. **Database Setup** (using Docker recommended):
   ```bash
   cd news_crawler
   cp .env.example .env
   docker-compose up -d postgres
   ```

2. **Install Dependencies** (using uv recommended):
   ```bash
   cd news_crawler
   uv sync
   ```

3. **Configure RSS Sources**:
   Add RSS sources to `config/rss_sources.json`

4. **Run the Crawler**:
   ```bash
   python main.py
   ```

## Integration

The overall workflow is:
1. Configure RSS sources in the news crawler
2. Run the news crawler to collect articles and store in PostgreSQL

## Development Conventions

- The news crawler follows standard Python practices with type hints
- Database operations include duplicate prevention mechanisms
- Configuration is managed through JSON files and environment variables
- Logging is implemented for debugging and monitoring purposes
- Both components use Docker for containerization and deployment

## Important Notes

- The crawler prevents duplicate articles using a unique constraint on the `link` column in the database