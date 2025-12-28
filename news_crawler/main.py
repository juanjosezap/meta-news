#!/usr/bin/env python3
"""
Main script to run the news crawler
"""

from src.crawler import NewsCrawler
import argparse
import os
import sys

# Load environment variables from .env file if it exists
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv is optional


def main():
    parser = argparse.ArgumentParser(description="News Crawler - Collect news from RSS feeds")
    parser.add_argument("--output", "-o", help="Output filename for articles (optional, saves to DB by default)",
                       default=None)
    parser.add_argument("--config", "-c", help="Configuration file path",
                       default="config/rss_sources.json")
    parser.add_argument("--db-url", "-d", help="Database URL for PostgreSQL connection",
                       default=os.getenv('DATABASE_URL', None))

    args = parser.parse_args()

    crawler = NewsCrawler(config_path=args.config, db_url=args.db_url)
    articles = crawler.crawl_all_feeds()

    # If output is specified, save to JSON file as well
    if args.output:
        crawler.save_articles(articles, filename=args.output)

    # Always save to database with duplicate prevention
    crawler.save_articles_to_db(articles)

    print(f"Crawling completed! {len(articles)} articles processed, with duplicates handled by database.")


if __name__ == "__main__":
    main()