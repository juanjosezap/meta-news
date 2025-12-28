import feedparser
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import pytz
from dateutil import parser as date_parser
import json
import os
import logging
from typing import List, Dict, Optional
import click
from .database import DatabaseManager

# Load environment variables from .env file if it exists
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv is optional


class NewsCrawler:
    """
    A class to crawl news from multiple RSS feeds
    """

    def __init__(self, config_path: str = "config/rss_sources.json", db_url: str = None):
        self.config_path = config_path
        self.rss_sources = self._load_rss_sources()
        self.setup_logging()
        self.db_manager = DatabaseManager(db_url)  # Initialize database manager
        
    def setup_logging(self):
        """Setup logging configuration"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('news_crawler.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
    def _load_rss_sources(self) -> Dict:
        """Load RSS sources from configuration file"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            self.logger.warning(f"Configuration file {self.config_path} not found. Using empty sources.")
            return {}
        except json.JSONDecodeError:
            self.logger.error(f"Invalid JSON in configuration file {self.config_path}")
            return {}
    
    def fetch_feed(self, url: str) -> Optional[List[Dict]]:
        """
        Fetch and parse a single RSS feed
        """
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            # Parse the feed
            feed = feedparser.parse(response.content)
            
            articles = []
            for entry in feed.entries:
                article = self._process_entry(entry)
                if article:
                    articles.append(article)
                    
            self.logger.info(f"Fetched {len(articles)} articles from {url}")
            return articles
            
        except Exception as e:
            self.logger.error(f"Error fetching feed {url}: {str(e)}")
            return []
    
    def _process_entry(self, entry) -> Optional[Dict]:
        """Process a single entry from the RSS feed"""
        try:
            # Extract title
            title = getattr(entry, 'title', '').strip()
            
            # Extract link
            link = getattr(entry, 'link', '')
            
            # Extract summary/description
            summary = getattr(entry, 'summary', '')
            
            # Clean HTML from summary if present
            if summary:
                soup = BeautifulSoup(summary, 'html.parser')
                summary = soup.get_text().strip()
                
            # Extract publication date
            pub_date = None
            if hasattr(entry, 'published'):
                try:
                    pub_date = date_parser.parse(entry.published)
                except:
                    pass
            
            # If no published date, use updated date
            if not pub_date and hasattr(entry, 'updated'):
                try:
                    pub_date = date_parser.parse(entry.updated)
                except:
                    pass
                    
            # If neither, use current time
            if not pub_date:
                pub_date = datetime.now(pytz.utc)
            
            # Extract author
            author = getattr(entry, 'author', '')
            
            # Extract tags/categories
            categories = [tag.term for tag in getattr(entry, 'tags', [])]
            
            # Return the processed article
            return {
                'title': title,
                'link': link,
                'summary': summary[:500],  # Limit summary length
                'pub_date': pub_date.isoformat(),
                'author': author,
                'categories': categories,
                'source': entry.feedtitle if hasattr(entry, 'feedtitle') else 'Unknown Source'
            }
            
        except Exception as e:
            self.logger.error(f"Error processing entry: {str(e)}")
            return None
    
    def crawl_all_feeds(self) -> List[Dict]:
        """Crawl all configured RSS feeds"""
        all_articles = []
        
        for feed_name, feed_url in self.rss_sources.items():
            self.logger.info(f"Crawling {feed_name}: {feed_url}")
            
            # Temporarily assign feed title to entries for source identification
            try:
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                }
                
                response = requests.get(feed_url, headers=headers, timeout=10)
                response.raise_for_status()
                
                feed = feedparser.parse(response.content)
                
                # Temporarily store the feed name to identify the source
                for entry in feed.entries:
                    entry.feedtitle = feed_name
                
                articles = []
                for entry in feed.entries:
                    article = self._process_entry(entry)
                    if article:
                        articles.append(article)
                        
                all_articles.extend(articles)
                self.logger.info(f"Found {len(articles)} articles from {feed_name}")
                
            except Exception as e:
                self.logger.error(f"Error crawling {feed_name}: {str(e)}")
        
        self.logger.info(f"Total articles crawled: {len(all_articles)}")
        return all_articles
    
    def save_articles_to_db(self, articles: List[Dict]):
        """Save articles to the database with duplicate prevention"""
        if not articles:
            self.logger.info("No articles to save to database")
            return

        new_count, duplicate_count = self.db_manager.insert_articles_batch(articles)
        self.logger.info(f"Saved {new_count} new articles to database, {duplicate_count} duplicates skipped")

    def save_articles(self, articles: List[Dict], filename: str = None):
        """Save articles to a JSON file (kept for compatibility)"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"data/news_articles_{timestamp}.json"

        # Ensure data directory exists
        os.makedirs(os.path.dirname(filename), exist_ok=True)

        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(articles, f, indent=2, ensure_ascii=False)

        self.logger.info(f"Saved {len(articles)} articles to {filename}")


@click.command()
@click.option('--output', '-o', default=None, help='Output filename for articles (optional, saves to DB by default)')
@click.option('--config', '-c', default='config/rss_sources.json', help='Configuration file path')
@click.option('--db-url', '-d', default=None, help='Database URL for PostgreSQL connection')
def main(output, config, db_url):
    """Main function to run the news crawler"""
    crawler = NewsCrawler(config_path=config, db_url=db_url)
    articles = crawler.crawl_all_feeds()

    # If output is specified, save to JSON file as well
    if output:
        crawler.save_articles(articles, filename=output)

    # Always save to database with duplicate prevention
    crawler.save_articles_to_db(articles)

    print(f"Crawling completed! {len(articles)} articles processed, with duplicates handled by database.")


if __name__ == "__main__":
    main()