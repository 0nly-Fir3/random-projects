"""
Example: Scrape product data from Books to Scrape (a practice e-commerce site)
Demonstrates e-commerce scraping patterns and data extraction
"""

import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from scraper import WebScraper, HTMLParser
from scraper.core import ScraperConfig
from scraper.exporters import JSONExporter, CSVExporter, SQLiteExporter


async def scrape_books():
    """Scrape books from books.toscrape.com"""
    
    print("📚 Scraping Books to Scrape...\n")
    
    config = ScraperConfig(
        max_concurrent_requests=5,
        request_delay=0.5,
    )
    
    scraper = WebScraper(config)
    
    # First, get the category pages
    base_url = "https://books.toscrape.com"
    
    # Scrape first page to get total products
    result = await scraper.scrape_single(base_url)
    
    if not result.success:
        print(f"❌ Failed: {result.error}")
        return
    
    parser = HTMLParser(result.html)
    
    # Extract books from main page
    books = []
    
    book_elements = parser.select("article.product_pod")
    
    for book in book_elements:
        # Extract book details
        title_elem = book.select_one("h3 a")
        price_elem = book.select_one(".price_color")
        rating_elem = book.select_one(".star-rating")
        availability_elem = book.select_one(".instock")
        
        # Parse rating (it's in the class name)
        rating_class = rating_elem.get("class", []) if rating_elem else []
        rating_map = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}
        rating = 0
        for cls in rating_class:
            if cls in rating_map:
                rating = rating_map[cls]
                break
        
        book_data = {
            "title": title_elem.get("title") if title_elem else "",
            "price": price_elem.get_text(strip=True) if price_elem else "",
            "price_numeric": float(price_elem.get_text(strip=True).replace("£", "")) if price_elem else 0,
            "rating": rating,
            "rating_stars": "⭐" * rating,
            "in_stock": bool(availability_elem),
            "url": base_url + "/" + title_elem.get("href", "") if title_elem else "",
        }
        books.append(book_data)
    
    # Scrape a few more pages
    page_urls = [f"{base_url}/catalogue/page-{i}.html" for i in range(2, 6)]
    more_results = await scraper.scrape(page_urls)
    
    for result in more_results:
        if not result.success:
            continue
        
        parser = HTMLParser(result.html)
        book_elements = parser.select("article.product_pod")
        
        for book in book_elements:
            title_elem = book.select_one("h3 a")
            price_elem = book.select_one(".price_color")
            rating_elem = book.select_one(".star-rating")
            availability_elem = book.select_one(".instock")
            
            rating_class = rating_elem.get("class", []) if rating_elem else []
            rating_map = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}
            rating = 0
            for cls in rating_class:
                if cls in rating_map:
                    rating = rating_map[cls]
                    break
            
            book_data = {
                "title": title_elem.get("title") if title_elem else "",
                "price": price_elem.get_text(strip=True) if price_elem else "",
                "price_numeric": float(price_elem.get_text(strip=True).replace("£", "")) if price_elem else 0,
                "rating": rating,
                "rating_stars": "⭐" * rating,
                "in_stock": bool(availability_elem),
                "url": base_url + "/catalogue/" + title_elem.get("href", "") if title_elem else "",
            }
            books.append(book_data)
    
    # Display results
    print(f"📖 Found {len(books)} books\n")
    print("Top 5 Highest Rated Books:")
    print("-" * 60)
    
    sorted_books = sorted(books, key=lambda x: (x["rating"], -x["price_numeric"]), reverse=True)
    
    for book in sorted_books[:5]:
        print(f"\n{book['rating_stars']} {book['title'][:40]}...")
        print(f"   💰 {book['price']} | {'✅ In Stock' if book['in_stock'] else '❌ Out of Stock'}")
    
    # Price analysis
    prices = [b["price_numeric"] for b in books]
    avg_price = sum(prices) / len(prices)
    
    print(f"\n💹 Price Analysis:")
    print(f"   Average: £{avg_price:.2f}")
    print(f"   Min: £{min(prices):.2f}")
    print(f"   Max: £{max(prices):.2f}")
    
    # Export to different formats
    json_exporter = JSONExporter()
    csv_exporter = CSVExporter()
    sqlite_exporter = SQLiteExporter(table_name="books")
    
    json_exporter.export(books, "output/books.json")
    csv_exporter.export(books, "output/books.csv")
    sqlite_exporter.export(books, "output/books.db")
    
    print(f"\n✅ Exported to output/books.json, books.csv, and books.db")
    print(f"\n📊 Scraper Stats:", scraper.get_stats())


if __name__ == "__main__":
    asyncio.run(scrape_books())
