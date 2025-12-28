# Meta News Crawler

A Python-based RSS news crawler that collects news from multiple sources.

## Features

- Fetch news articles from multiple RSS feeds
- Parse and extract article metadata (title, link, summary, publication date, author)
- Store articles in PostgreSQL database with duplicate prevention
- Save articles to JSON files (optional)
- Configurable RSS sources
- Logging support

## Requirements

- Python 3.8+
- PostgreSQL database
- [uv](https://github.com/astral-sh/uv) package manager (recommended)

## Setup

### Database Setup

You have two options for setting up the PostgreSQL database:

#### Option 1: Using Docker (Recommended)

The project includes a `docker-compose.yml` file to easily set up a PostgreSQL database:

1. Make sure you have Docker and Docker Compose installed
2. Copy the example environment file:
   ```bash
   cp .env.example .env
   ```
3. Start the PostgreSQL service:
   ```bash
   docker-compose up -d postgres
   ```
4. Optionally, start pgAdmin for database management:
   ```bash
   docker-compose up -d
   ```

The database will be available at `postgresql://crawler_user:crawler_password@localhost:5432/news_crawler` by default.

#### Option 2: Manual PostgreSQL Setup

If you prefer to set up PostgreSQL manually:

1. Install PostgreSQL on your system
2. Create a database for the news crawler:
   ```sql
   CREATE DATABASE news_crawler;
   -- Create a user and grant permissions as needed
   ```

### Using uv (Recommended)

```bash
cd news_crawler
uv sync
```

Or to install in development mode:
```bash
uv pip install -e .
```

### Using pip

```bash
cd news_crawler
pip install -r requirements.txt
```

## Configuration

### Environment Variables

The application reads the database URL from the `DATABASE_URL` environment variable.
If using the Docker setup with default settings, add this to your `.env` file:

```bash
DATABASE_URL=postgresql://crawler_user:crawler_password@localhost:5432/news_crawler
```

Or export it directly:
```bash
export DATABASE_URL=postgresql://crawler_user:crawler_password@localhost:5432/news_crawler
```

### RSS Sources

Add your RSS sources to `config/rss_sources.json` in the following format:

```json
{
  "Source Name": "https://example.com/rss-feed-url",
  "Another Source": "https://another-example.com/rss"
}
```

## Usage

### Starting the Database

Before running the crawler, make sure your PostgreSQL database is running:

Using Docker:
```bash
# Start just the PostgreSQL service
docker-compose up -d postgres

# Or start both PostgreSQL and pgAdmin
docker-compose up -d
```

### Command Line Interface

```bash
# Basic usage - crawls all configured sources and saves to database
python main.py

# Specify output file (also saves to database)
python main.py --output data/my_articles.json

# Use custom config file
python main.py --config config/my_config.json

# Specify database URL directly
python main.py --db-url postgresql://user:pass@localhost:5432/news_crawler

# Help
python main.py --help
```

### Docker Usage (Alternative)

You can also run the crawler inside a Docker container:

1. Build the crawler container:
   ```dockerfile
   # Dockerfile
   FROM python:3.11-slim

   WORKDIR /app

   COPY requirements.txt .
   RUN pip install -r requirements.txt

   COPY . .

   CMD ["python", "main.py"]
   ```

2. Build and run:
   ```bash
   docker build -t news-crawler .
   docker run --env-file .env news-crawler
   ```

### Programmatic Usage

```python
from src.crawler import NewsCrawler

# Using environment variable for database URL
crawler = NewsCrawler(config_path="config/rss_sources.json")
articles = crawler.crawl_all_feeds()
crawler.save_articles_to_db(articles)  # Save to database with duplicate prevention

# Or specify database URL directly
crawler = NewsCrawler(config_path="config/rss_sources.json",
                      db_url="postgresql://user:pass@localhost:5432/news_crawler")
```

## Database Schema

The crawler creates the following table:

```
news_articles
├── id (SERIAL, PRIMARY KEY)
├── title (TEXT, NOT NULL)
├── link (VARCHAR(500), UNIQUE, NOT NULL)  -- Prevents duplicates
├── summary (TEXT)
├── pub_date (TIMESTAMP)
├── author (VARCHAR(200))
├── categories (TEXT)  -- Comma-separated values
├── source (VARCHAR(100), NOT NULL)
├── created_at (TIMESTAMP)
└── updated_at (TIMESTAMP)
```

## Project Structure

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
├── pyproject.toml               # Project dependencies and metadata
└── README.md                     # Documentation
```

## Data Format

Each article in the database contains:
- `title`: Article title
- `link`: URL to the original article (unique, prevents duplicates)
- `summary`: Article summary/description
- `pub_date`: Publication date in ISO format
- `author`: Article author (if available)
- `categories`: List of categories/tags
- `source`: Name of the RSS source

## Duplicate Prevention

The crawler prevents duplicate articles by:
1. Using a unique constraint on the `link` column in the database
2. Checking for existing articles before insertion
3. Logging duplicate articles to avoid re-processing

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

MIT License