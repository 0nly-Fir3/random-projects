"""
Example: Advanced scraping with hooks, proxies, and custom processing
Demonstrates advanced features of WebScraperPro
"""

import asyncio
import sys
from datetime import datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from scraper import WebScraper, HTMLParser
from scraper.core import ScraperConfig, ScrapeResult
from scraper.exporters import JSONExporter


async def advanced_scraping_demo():
    """Demonstrate advanced scraping features"""
    
    print("🚀 Advanced Scraping Demo\n")
    print("=" * 50)
    
    # Create scraper with custom configuration
    config = ScraperConfig(
        max_concurrent_requests=5,
        request_delay=1.0,
        timeout=20,
        max_retries=3,
        random_delay=True,
    )
    
    scraper = WebScraper(config)
    
    # ==================== Request Hooks ====================
    
    request_log = []
    response_log = []
    
    @scraper.before_request
    def log_request(url: str):
        """Log each request before it's made"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        request_log.append({"url": url, "timestamp": timestamp})
        print(f"⏳ [{timestamp}] Requesting: {url[:50]}...")
    
    @scraper.after_response
    def log_response(result: ScrapeResult):
        """Process each response after it's received"""
        status = "✅" if result.success else "❌"
        response_log.append({
            "url": result.url,
            "status": result.status_code,
            "time": result.response_time
        })
        print(f"{status} [{result.status_code}] {result.url[:50]}... ({result.response_time:.2f}s)")
    
    # ==================== Proxy Support (Demo) ====================
    
    # Uncomment to use proxies:
    # scraper.add_proxies([
    #     "http://proxy1:8080",
    #     "http://proxy2:8080",
    #     "http://user:pass@proxy3:8080",
    # ])
    
    # ==================== Run Scraper ====================
    
    # Test URLs (using practice sites)
    test_urls = [
        "https://quotes.toscrape.com",
        "https://books.toscrape.com",
        "https://httpbin.org/html",
        "https://example.com",
        "https://httpbin.org/status/404",  # This will fail
    ]
    
    print(f"\n📋 Scraping {len(test_urls)} URLs with hooks...\n")
    
    results = await scraper.scrape(test_urls)
    
    # ==================== Custom Processing ====================
    
    print("\n" + "=" * 50)
    print("📊 Processing Results\n")
    
    processed_data = []
    
    for result in results:
        if not result.success:
            processed_data.append({
                "url": result.url,
                "success": False,
                "error": result.error or f"Status {result.status_code}",
            })
            continue
        
        parser = HTMLParser(result.html)
        
        # Extract common data
        data = {
            "url": result.url,
            "success": True,
            "title": parser.get_page_title(),
            "response_time": result.response_time,
            "timestamp": result.timestamp,
            
            # Meta information
            "meta_description": parser.get_attribute("meta[name='description']", "content"),
            "meta_keywords": parser.get_attribute("meta[name='keywords']", "content"),
            
            # Content stats
            "total_links": len(parser.get_links()),
            "total_images": len(parser.get_images()),
            
            # Open Graph data
            "og_data": parser.get_open_graph(),
            
            # JSON-LD structured data
            "structured_data": parser.get_json_ld(),
        }
        
        processed_data.append(data)
    
    # ==================== Display Results ====================
    
    for data in processed_data:
        print(f"\n🔗 {data['url']}")
        if data["success"]:
            print(f"   📄 Title: {data.get('title', 'N/A')}")
            print(f"   🔗 Links: {data.get('total_links', 0)} | 🖼️ Images: {data.get('total_images', 0)}")
            if data.get("og_data"):
                print(f"   📱 OG Data: {list(data['og_data'].keys())}")
        else:
            print(f"   ❌ Error: {data.get('error')}")
    
    # ==================== Statistics ====================
    
    print("\n" + "=" * 50)
    print("📈 Statistics\n")
    
    stats = scraper.get_stats()
    for key, value in stats.items():
        print(f"   {key.replace('_', ' ').title()}: {value}")
    
    print(f"\n   Total Requests Logged: {len(request_log)}")
    print(f"   Total Responses Logged: {len(response_log)}")
    
    # Export results
    exporter = JSONExporter(indent=2)
    exporter.export(processed_data, "output/advanced_results.json")
    
    print(f"\n✅ Results exported to output/advanced_results.json")


# ==================== Schema-Based Extraction Demo ====================

async def schema_extraction_demo():
    """Demonstrate schema-based data extraction"""
    
    print("\n" + "=" * 50)
    print("📋 Schema-Based Extraction Demo\n")
    
    scraper = WebScraper()
    
    # Scrape a page
    result = await scraper.scrape_single("https://quotes.toscrape.com")
    
    if not result.success:
        print("Failed to scrape")
        return
    
    parser = HTMLParser(result.html)
    
    # Define extraction schema
    schema = {
        "page_title": "title",
        "first_quote": ".quote .text",
        "first_author": ".quote .author",
        "all_quotes": ".quote .text[]",
        "all_authors": ".quote .author[]",
        "all_tags": ".quote .tag[]",
        "login_url": "a[href='/login']@href",
    }
    
    # Extract data using schema
    data = parser.extract(schema)
    
    print("📝 Extracted Data:")
    print(f"   Page Title: {data['page_title']}")
    print(f"   First Quote: {data['first_quote'][:50]}...")
    print(f"   First Author: {data['first_author']}")
    print(f"   Total Quotes: {len(data['all_quotes'])}")
    print(f"   Unique Authors: {len(set(data['all_authors']))}")
    print(f"   Total Tags: {len(data['all_tags'])}")
    print(f"   Login URL: {data['login_url']}")


if __name__ == "__main__":
    asyncio.run(advanced_scraping_demo())
    asyncio.run(schema_extraction_demo())
