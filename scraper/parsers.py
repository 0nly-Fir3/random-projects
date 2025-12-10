"""
HTML parsing utilities with multiple extraction methods
"""

from typing import List, Dict, Any, Optional, Union
from bs4 import BeautifulSoup, Tag
import re
import json


class HTMLParser:
    """
    Powerful HTML parser with multiple extraction methods:
    - CSS selectors
    - XPath-like navigation
    - Regex patterns
    - Structured data extraction (JSON-LD, microdata)
    """
    
    def __init__(self, html: str, parser: str = "html.parser"):
        """
        Initialize parser with HTML content
        
        Args:
            html: HTML string to parse
            parser: BeautifulSoup parser ('html.parser', 'lxml', 'html5lib')
        """
        self.html = html
        self.soup = BeautifulSoup(html, parser)
        
    @classmethod
    def from_file(cls, filepath: str, encoding: str = "utf-8") -> "HTMLParser":
        """Create parser from HTML file"""
        with open(filepath, "r", encoding=encoding) as f:
            return cls(f.read())
    
    # ==================== Selection Methods ====================
    
    def select(self, css_selector: str) -> List[Tag]:
        """Select elements using CSS selector"""
        return self.soup.select(css_selector)
    
    def select_one(self, css_selector: str) -> Optional[Tag]:
        """Select first element matching CSS selector"""
        return self.soup.select_one(css_selector)
    
    def find_all(self, tag: str, **kwargs) -> List[Tag]:
        """Find all elements matching criteria"""
        return self.soup.find_all(tag, **kwargs)
    
    def find(self, tag: str, **kwargs) -> Optional[Tag]:
        """Find first element matching criteria"""
        return self.soup.find(tag, **kwargs)
    
    # ==================== Text Extraction ====================
    
    def get_text(self, selector: str, strip: bool = True) -> Optional[str]:
        """Get text content of selected element"""
        element = self.select_one(selector)
        if element:
            return element.get_text(strip=strip)
        return None
    
    def get_all_text(self, selector: str, strip: bool = True) -> List[str]:
        """Get text content of all matching elements"""
        elements = self.select(selector)
        return [el.get_text(strip=strip) for el in elements]
    
    def get_attribute(self, selector: str, attribute: str) -> Optional[str]:
        """Get attribute value of selected element"""
        element = self.select_one(selector)
        if element:
            return element.get(attribute)
        return None
    
    def get_all_attributes(self, selector: str, attribute: str) -> List[str]:
        """Get attribute values of all matching elements"""
        elements = self.select(selector)
        return [el.get(attribute) for el in elements if el.get(attribute)]
    
    # ==================== Link Extraction ====================
    
    def get_links(self, base_url: str = "") -> List[Dict[str, str]]:
        """Extract all links from the page"""
        links = []
        for a in self.soup.find_all("a", href=True):
            href = a["href"]
            # Convert relative URLs to absolute
            if base_url and not href.startswith(("http://", "https://", "mailto:", "tel:")):
                from urllib.parse import urljoin
                href = urljoin(base_url, href)
            
            links.append({
                "url": href,
                "text": a.get_text(strip=True),
                "title": a.get("title", ""),
            })
        return links
    
    def get_images(self, base_url: str = "") -> List[Dict[str, str]]:
        """Extract all images from the page"""
        images = []
        for img in self.soup.find_all("img"):
            src = img.get("src", "")
            if base_url and src and not src.startswith(("http://", "https://", "data:")):
                from urllib.parse import urljoin
                src = urljoin(base_url, src)
            
            images.append({
                "src": src,
                "alt": img.get("alt", ""),
                "title": img.get("title", ""),
                "width": img.get("width", ""),
                "height": img.get("height", ""),
            })
        return images
    
    # ==================== Structured Data Extraction ====================
    
    def get_meta_tags(self) -> Dict[str, str]:
        """Extract all meta tags"""
        meta = {}
        for tag in self.soup.find_all("meta"):
            name = tag.get("name") or tag.get("property") or tag.get("http-equiv")
            content = tag.get("content")
            if name and content:
                meta[name] = content
        return meta
    
    def get_open_graph(self) -> Dict[str, str]:
        """Extract Open Graph meta tags"""
        og_data = {}
        for tag in self.soup.find_all("meta", property=re.compile(r"^og:")):
            prop = tag.get("property", "").replace("og:", "")
            content = tag.get("content")
            if prop and content:
                og_data[prop] = content
        return og_data
    
    def get_json_ld(self) -> List[Dict[str, Any]]:
        """Extract JSON-LD structured data"""
        scripts = self.soup.find_all("script", type="application/ld+json")
        data = []
        for script in scripts:
            try:
                if script.string:
                    data.append(json.loads(script.string))
            except json.JSONDecodeError:
                continue
        return data
    
    def get_page_title(self) -> Optional[str]:
        """Get page title"""
        title = self.soup.find("title")
        return title.get_text(strip=True) if title else None
    
    # ==================== Table Extraction ====================
    
    def get_tables(self) -> List[List[List[str]]]:
        """Extract all tables as list of rows"""
        tables = []
        for table in self.soup.find_all("table"):
            rows = []
            for tr in table.find_all("tr"):
                cells = []
                for cell in tr.find_all(["td", "th"]):
                    cells.append(cell.get_text(strip=True))
                if cells:
                    rows.append(cells)
            if rows:
                tables.append(rows)
        return tables
    
    def get_table_as_dicts(self, table_index: int = 0) -> List[Dict[str, str]]:
        """
        Extract table as list of dictionaries using first row as headers
        
        Args:
            table_index: Index of table to extract (default: first table)
        """
        tables = self.get_tables()
        if not tables or table_index >= len(tables):
            return []
        
        table = tables[table_index]
        if len(table) < 2:
            return []
        
        headers = table[0]
        rows = table[1:]
        
        return [
            {headers[i]: row[i] if i < len(row) else "" for i in range(len(headers))}
            for row in rows
        ]
    
    # ==================== Pattern Extraction ====================
    
    def find_by_regex(self, pattern: str, flags: int = 0) -> List[str]:
        """Find all matches of regex pattern in HTML"""
        return re.findall(pattern, self.html, flags)
    
    def find_emails(self) -> List[str]:
        """Extract all email addresses"""
        pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        return list(set(self.find_by_regex(pattern)))
    
    def find_phone_numbers(self) -> List[str]:
        """Extract phone numbers (US format)"""
        patterns = [
            r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}',
            r'\+1[-.\s]?\d{3}[-.\s]?\d{3}[-.\s]?\d{4}',
        ]
        phones = []
        for pattern in patterns:
            phones.extend(self.find_by_regex(pattern))
        return list(set(phones))
    
    # ==================== Data Extraction Templates ====================
    
    def extract(self, schema: Dict[str, str]) -> Dict[str, Any]:
        """
        Extract data using a schema definition
        
        Args:
            schema: Dictionary mapping field names to CSS selectors
                    Use @attr suffix to extract attribute (e.g., "a@href")
                    Use [] suffix for multiple elements (e.g., "li[]")
        
        Example:
            schema = {
                "title": "h1",
                "description": "meta[name='description']@content",
                "links": "a@href[]",
                "prices": ".price[]"
            }
        """
        result = {}
        
        for field, selector in schema.items():
            # Check for attribute extraction
            attr = None
            if "@" in selector:
                selector, attr = selector.rsplit("@", 1)
                # Check if it's an array
                if attr.endswith("[]"):
                    attr = attr[:-2]
                    is_array = True
                else:
                    is_array = False
            else:
                is_array = selector.endswith("[]")
                if is_array:
                    selector = selector[:-2]
            
            if is_array:
                if attr:
                    result[field] = self.get_all_attributes(selector, attr)
                else:
                    result[field] = self.get_all_text(selector)
            else:
                if attr:
                    result[field] = self.get_attribute(selector, attr)
                else:
                    result[field] = self.get_text(selector)
        
        return result
    
    def __repr__(self) -> str:
        title = self.get_page_title() or "No title"
        return f"HTMLParser(title='{title[:50]}...')" if len(title) > 50 else f"HTMLParser(title='{title}')"
