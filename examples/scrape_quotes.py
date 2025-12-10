"""
Example: Scrape quotes from Quotes to Scrape (a practice site for web scraping)
Demonstrates pagination and structured data extraction
"""

import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from scraper import WebScraper, HTMLParser
from scraper.core import ScraperConfig
from scraper.exporters import JSONExporter, ExcelExporter


async def scrape_quotes():
    """Scrape quotes from quotes.toscrape.com"""
    
    print("📚 Scraping Quotes to Scrape...\n")
    
    # Configure for faster scraping (this is a practice site)
    config = ScraperConfig(
        max_concurrent_requests=5,
        request_delay=0.5,
        random_delay=True,
    )
    
    scraper = WebScraper(config)
    
    # Generate URLs for multiple pages
    base_url = "https://quotes.toscrape.com/page/{}/"
    urls = [base_url.format(i) for i in range(1, 11)]  # Pages 1-10
    
    print(f"📄 Scraping {len(urls)} pages...\n")
    
    # Scrape all pages
    results = await scraper.scrape(urls)
    
    # Extract quotes from all pages
    all_quotes = []
    
    for result in results:
        if not result.success:
            continue
        
        parser = HTMLParser(result.html)
        
        # Extract each quote block
        quote_blocks = parser.select(".quote")
        
        for block in quote_blocks:
            quote = {
                "text": block.select_one(".text").get_text(strip=True) if block.select_one(".text") else "",
                "author": block.select_one(".author").get_text(strip=True) if block.select_one(".author") else "",
                "tags": [tag.get_text(strip=True) for tag in block.select(".tag")],
                "source_page": result.url,
            }
            all_quotes.append(quote)
    
    # Display sample results
    print("📖 Sample Quotes:")
    print("-" * 60)
    
    for quote in all_quotes[:5]:
        text = quote["text"][:100] + "..." if len(quote["text"]) > 100 else quote["text"]
        print(f"\n\"{text}\"")
        print(f"   — {quote['author']}")
        print(f"   Tags: {', '.join(quote['tags'][:3])}")
    
    # Export to multiple formats
    json_exporter = JSONExporter()
    json_exporter.export(all_quotes, "output/quotes.json")
    
    try:
        excel_exporter = ExcelExporter(sheet_name="Quotes")
        # Flatten tags for Excel
        excel_data = [{**q, "tags": ", ".join(q["tags"])} for q in all_quotes]
        excel_exporter.export(excel_data, "output/quotes.xlsx")
        print(f"\n✅ Exported {len(all_quotes)} quotes to output/quotes.json and output/quotes.xlsx")
    except ImportError:
        print(f"\n✅ Exported {len(all_quotes)} quotes to output/quotes.json")
        print("   (Install openpyxl for Excel export: pip install openpyxl)")
    
    # Group quotes by author
    authors = {}
    for quote in all_quotes:
        author = quote["author"]
        if author not in authors:
            authors[author] = []
        authors[author].append(quote["text"])
    
    print(f"\n📊 Statistics:")
    print(f"   Total quotes: {len(all_quotes)}")
    print(f"   Unique authors: {len(authors)}")
    if authors:
        print(f"   Most quoted: {max(authors.keys(), key=lambda a: len(authors[a]))} ({max(len(v) for v in authors.values())} quotes)")
    
    print("\n📈 Scraper Stats:", scraper.get_stats())


if __name__ == "__main__":
    asyncio.run(scrape_quotes())
