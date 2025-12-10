"""
Example: Scrape Hacker News front page
Demonstrates basic scraping with custom extraction
"""

import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from scraper import WebScraper, HTMLParser
from scraper.exporters import JSONExporter, CSVExporter


async def scrape_hacker_news():
    """Scrape Hacker News front page stories"""
    
    print("🔶 Scraping Hacker News...\n")
    
    # Create scraper with conservative settings
    scraper = WebScraper()
    
    # Scrape the front page
    result = await scraper.scrape_single("https://news.ycombinator.com")
    
    if not result.success:
        print(f"❌ Failed to scrape: {result.error}")
        return
    
    # Parse the HTML
    parser = HTMLParser(result.html)
    
    # Extract stories using CSS selectors
    stories = []
    
    # Find all story rows
    title_rows = parser.select(".titleline > a")
    score_elements = parser.select(".score")
    
    for i, title_link in enumerate(title_rows[:30]):  # Top 30 stories
        story = {
            "rank": i + 1,
            "title": title_link.get_text(strip=True),
            "url": title_link.get("href"),
            "score": score_elements[i].get_text(strip=True) if i < len(score_elements) else "0 points",
        }
        stories.append(story)
    
    # Display results
    print("📰 Top Hacker News Stories:")
    print("-" * 60)
    
    for story in stories[:10]:
        print(f"\n{story['rank']}. {story['title']}")
        print(f"   🔗 {story['url'][:50]}..." if len(story.get('url', '')) > 50 else f"   🔗 {story.get('url', 'N/A')}")
        print(f"   ⬆️  {story['score']}")
    
    # Export to files
    json_exporter = JSONExporter()
    csv_exporter = CSVExporter()
    
    json_exporter.export(stories, "output/hacker_news.json")
    csv_exporter.export(stories, "output/hacker_news.csv")
    
    print(f"\n✅ Exported {len(stories)} stories to output/")
    
    # Print stats
    print("\n📊 Stats:", scraper.get_stats())


if __name__ == "__main__":
    asyncio.run(scrape_hacker_news())
