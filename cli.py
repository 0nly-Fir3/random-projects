#!/usr/bin/env python3
"""
WebScraperPro CLI - Command-line interface for the web scraper
"""

import argparse
import asyncio
import sys
import json
from pathlib import Path
from typing import List, Optional

from scraper import WebScraper, HTMLParser
from scraper.core import ScraperConfig
from scraper.exporters import JSONExporter, CSVExporter, ExcelExporter, SQLiteExporter, MarkdownExporter


def print_banner():
    """Print the CLI banner"""
    banner = """
╔═══════════════════════════════════════════════════════════╗
║                                                           ║
║   ██╗    ██╗███████╗██████╗ ███████╗ ██████╗██████╗      ║
║   ██║    ██║██╔════╝██╔══██╗██╔════╝██╔════╝██╔══██╗     ║
║   ██║ █╗ ██║█████╗  ██████╔╝███████╗██║     ██████╔╝     ║
║   ██║███╗██║██╔══╝  ██╔══██╗╚════██║██║     ██╔═══╝      ║
║   ╚███╔███╔╝███████╗██████╔╝███████║╚██████╗██║          ║
║    ╚══╝╚══╝ ╚══════╝╚═════╝ ╚══════╝ ╚═════╝╚═╝          ║
║                                                           ║
║          WebScraperPro v1.0 - Async Web Scraping          ║
║                                                           ║
╚═══════════════════════════════════════════════════════════╝
    """
    print(banner)


def parse_args():
    """Parse command-line arguments"""
    parser = argparse.ArgumentParser(
        description="WebScraperPro - A powerful async web scraping toolkit",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Scrape a single URL
  python cli.py https://example.com -o output.json

  # Scrape multiple URLs
  python cli.py https://site1.com https://site2.com -o results.csv -f csv

  # Scrape URLs from a file
  python cli.py -i urls.txt -o data.json -c 20

  # Extract specific data using selectors
  python cli.py https://example.com --extract "title:h1,links:a@href[]"

  # Use custom schema file
  python cli.py https://news.ycombinator.com --schema schema.json -o hn.json
        """
    )
    
    # Input options
    input_group = parser.add_argument_group("Input Options")
    input_group.add_argument(
        "urls",
        nargs="*",
        help="URLs to scrape"
    )
    input_group.add_argument(
        "-i", "--input-file",
        help="File containing URLs (one per line)"
    )
    
    # Output options
    output_group = parser.add_argument_group("Output Options")
    output_group.add_argument(
        "-o", "--output",
        default="output.json",
        help="Output file path (default: output.json)"
    )
    output_group.add_argument(
        "-f", "--format",
        choices=["json", "csv", "excel", "sqlite", "markdown"],
        default="json",
        help="Output format (default: json)"
    )
    
    # Scraper configuration
    config_group = parser.add_argument_group("Scraper Configuration")
    config_group.add_argument(
        "-c", "--concurrent",
        type=int,
        default=10,
        help="Maximum concurrent requests (default: 10)"
    )
    config_group.add_argument(
        "-d", "--delay",
        type=float,
        default=1.0,
        help="Delay between requests in seconds (default: 1.0)"
    )
    config_group.add_argument(
        "-t", "--timeout",
        type=int,
        default=30,
        help="Request timeout in seconds (default: 30)"
    )
    config_group.add_argument(
        "-r", "--retries",
        type=int,
        default=3,
        help="Maximum retry attempts (default: 3)"
    )
    config_group.add_argument(
        "--no-random-delay",
        action="store_true",
        help="Disable random delay variation"
    )
    
    # Extraction options
    extract_group = parser.add_argument_group("Data Extraction")
    extract_group.add_argument(
        "-e", "--extract",
        help="Extraction schema (format: 'field1:selector1,field2:selector2')"
    )
    extract_group.add_argument(
        "-s", "--schema",
        help="Path to JSON schema file for extraction"
    )
    extract_group.add_argument(
        "--links",
        action="store_true",
        help="Extract all links from pages"
    )
    extract_group.add_argument(
        "--images",
        action="store_true",
        help="Extract all images from pages"
    )
    extract_group.add_argument(
        "--meta",
        action="store_true",
        help="Extract meta tags from pages"
    )
    
    # Other options
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose output"
    )
    parser.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="Suppress all output except errors"
    )
    parser.add_argument(
        "--proxy",
        action="append",
        help="Proxy server(s) to use (can be specified multiple times)"
    )
    parser.add_argument(
        "--version",
        action="version",
        version="WebScraperPro v1.0.0"
    )
    
    return parser.parse_args()


def load_urls_from_file(filepath: str) -> List[str]:
    """Load URLs from a text file"""
    urls = []
    with open(filepath, "r") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                urls.append(line)
    return urls


def parse_extraction_schema(schema_string: str) -> dict:
    """Parse extraction schema from command line string"""
    schema = {}
    for pair in schema_string.split(","):
        if ":" in pair:
            field, selector = pair.split(":", 1)
            schema[field.strip()] = selector.strip()
    return schema


def load_schema_file(filepath: str) -> dict:
    """Load extraction schema from JSON file"""
    with open(filepath, "r") as f:
        return json.load(f)


def get_exporter(format_type: str):
    """Get the appropriate exporter based on format type"""
    exporters = {
        "json": JSONExporter(),
        "csv": CSVExporter(),
        "excel": ExcelExporter(),
        "sqlite": SQLiteExporter(),
        "markdown": MarkdownExporter(),
    }
    return exporters.get(format_type, JSONExporter())


async def main():
    """Main entry point"""
    args = parse_args()
    
    if not args.quiet:
        print_banner()
    
    # Collect URLs
    urls = list(args.urls) if args.urls else []
    
    if args.input_file:
        urls.extend(load_urls_from_file(args.input_file))
    
    if not urls:
        print("❌ Error: No URLs provided. Use positional arguments or -i/--input-file")
        sys.exit(1)
    
    if not args.quiet:
        print(f"📋 Found {len(urls)} URLs to scrape")
    
    # Configure scraper
    config = ScraperConfig(
        max_concurrent_requests=args.concurrent,
        request_delay=args.delay,
        timeout=args.timeout,
        max_retries=args.retries,
        random_delay=not args.no_random_delay,
    )
    
    scraper = WebScraper(config)
    
    # Add proxies if provided
    if args.proxy:
        scraper.add_proxies(args.proxy)
    
    # Run scraper
    if not args.quiet:
        print("\n🚀 Starting scraper...\n")
    
    results = await scraper.scrape(urls)
    
    # Process results
    extracted_data = []
    
    # Determine extraction schema
    schema = None
    if args.schema:
        schema = load_schema_file(args.schema)
    elif args.extract:
        schema = parse_extraction_schema(args.extract)
    
    for result in results:
        if not result.success:
            continue
        
        parser = HTMLParser(result.html)
        
        data = {
            "url": result.url,
            "title": parser.get_page_title(),
            "scraped_at": result.timestamp,
            "response_time": f"{result.response_time:.2f}s",
        }
        
        # Apply custom schema
        if schema:
            data.update(parser.extract(schema))
        
        # Extract links
        if args.links:
            data["links"] = parser.get_links(result.url)
        
        # Extract images
        if args.images:
            data["images"] = parser.get_images(result.url)
        
        # Extract meta tags
        if args.meta:
            data["meta"] = parser.get_meta_tags()
            data["open_graph"] = parser.get_open_graph()
        
        extracted_data.append(data)
    
    # Export data
    exporter = get_exporter(args.format)
    output_path = exporter.export(extracted_data, args.output)
    
    # Print summary
    if not args.quiet:
        print("\n" + "=" * 50)
        print("📊 SCRAPING SUMMARY")
        print("=" * 50)
        
        stats = scraper.get_stats()
        for key, value in stats.items():
            print(f"  {key.replace('_', ' ').title()}: {value}")
        
        print(f"\n✅ Data exported to: {output_path}")
        print(f"📁 Format: {args.format.upper()}")
        print(f"📝 Records: {len(extracted_data)}")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n⛔ Scraping cancelled by user")
        sys.exit(130)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)
