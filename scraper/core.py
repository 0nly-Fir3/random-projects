"""
Core scraping engine with async support, rate limiting, and retry logic
"""

import asyncio
import aiohttp
import random
import time
from dataclasses import dataclass, field
from typing import Optional, Dict, List, Any, Callable
from urllib.parse import urljoin, urlparse
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class ScraperConfig:
    """Configuration for the web scraper"""
    max_concurrent_requests: int = 10
    request_delay: float = 1.0  # seconds between requests
    timeout: int = 30
    max_retries: int = 3
    retry_delay: float = 2.0
    respect_robots_txt: bool = True
    random_delay: bool = True  # Add randomness to avoid detection
    

@dataclass
class ScrapeResult:
    """Result of a single scrape operation"""
    url: str
    status_code: int
    html: Optional[str] = None
    error: Optional[str] = None
    response_time: float = 0.0
    timestamp: str = field(default_factory=lambda: time.strftime("%Y-%m-%d %H:%M:%S"))
    
    @property
    def success(self) -> bool:
        return self.status_code == 200 and self.html is not None


class WebScraper:
    """
    Async web scraper with advanced features:
    - Concurrent requests with rate limiting
    - Automatic retry with exponential backoff
    - User-agent rotation
    - Proxy support
    - Request/response hooks
    """
    
    # Rotate user agents to avoid detection
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    ]
    
    def __init__(self, config: Optional[ScraperConfig] = None):
        self.config = config or ScraperConfig()
        self.session: Optional[aiohttp.ClientSession] = None
        self.semaphore: Optional[asyncio.Semaphore] = None
        self.results: List[ScrapeResult] = []
        self.proxies: List[str] = []
        
        # Hooks for custom processing
        self._before_request_hooks: List[Callable] = []
        self._after_response_hooks: List[Callable] = []
        
    def add_proxies(self, proxies: List[str]) -> None:
        """Add proxy servers for rotation"""
        self.proxies = proxies
        logger.info(f"Added {len(proxies)} proxies")
        
    def before_request(self, func: Callable) -> Callable:
        """Decorator to add a before-request hook"""
        self._before_request_hooks.append(func)
        return func
    
    def after_response(self, func: Callable) -> Callable:
        """Decorator to add an after-response hook"""
        self._after_response_hooks.append(func)
        return func
        
    def _get_random_user_agent(self) -> str:
        """Get a random user agent"""
        return random.choice(self.USER_AGENTS)
    
    def _get_random_proxy(self) -> Optional[str]:
        """Get a random proxy if available"""
        return random.choice(self.proxies) if self.proxies else None
    
    async def _create_session(self) -> aiohttp.ClientSession:
        """Create an aiohttp session with default headers"""
        headers = {
            "User-Agent": self._get_random_user_agent(),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate, br",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        }
        
        timeout = aiohttp.ClientTimeout(total=self.config.timeout)
        connector = aiohttp.TCPConnector(limit=self.config.max_concurrent_requests)
        
        return aiohttp.ClientSession(
            headers=headers,
            timeout=timeout,
            connector=connector
        )
    
    async def _fetch_with_retry(self, url: str) -> ScrapeResult:
        """Fetch a URL with retry logic and exponential backoff"""
        last_error = None
        
        for attempt in range(self.config.max_retries):
            try:
                # Run before-request hooks
                for hook in self._before_request_hooks:
                    await hook(url) if asyncio.iscoroutinefunction(hook) else hook(url)
                
                # Add delay between requests
                if self.config.request_delay > 0:
                    delay = self.config.request_delay
                    if self.config.random_delay:
                        delay *= random.uniform(0.5, 1.5)
                    await asyncio.sleep(delay)
                
                # Rotate user agent for each request
                headers = {"User-Agent": self._get_random_user_agent()}
                
                # Get proxy if available
                proxy = self._get_random_proxy()
                
                start_time = time.time()
                
                async with self.semaphore:
                    async with self.session.get(url, headers=headers, proxy=proxy) as response:
                        response_time = time.time() - start_time
                        html = await response.text()
                        
                        result = ScrapeResult(
                            url=url,
                            status_code=response.status,
                            html=html if response.status == 200 else None,
                            response_time=response_time
                        )
                        
                        # Run after-response hooks
                        for hook in self._after_response_hooks:
                            await hook(result) if asyncio.iscoroutinefunction(hook) else hook(result)
                        
                        if response.status == 200:
                            logger.info(f"✓ Scraped {url} ({response_time:.2f}s)")
                            return result
                        else:
                            logger.warning(f"⚠ Status {response.status} for {url}")
                            
            except asyncio.TimeoutError:
                last_error = "Request timed out"
                logger.warning(f"Timeout for {url} (attempt {attempt + 1}/{self.config.max_retries})")
            except aiohttp.ClientError as e:
                last_error = str(e)
                logger.warning(f"Error for {url}: {e} (attempt {attempt + 1}/{self.config.max_retries})")
            except Exception as e:
                last_error = str(e)
                logger.error(f"Unexpected error for {url}: {e}")
            
            # Exponential backoff
            if attempt < self.config.max_retries - 1:
                backoff = self.config.retry_delay * (2 ** attempt)
                await asyncio.sleep(backoff)
        
        return ScrapeResult(url=url, status_code=0, error=last_error)
    
    async def scrape(self, urls: List[str]) -> List[ScrapeResult]:
        """
        Scrape multiple URLs concurrently
        
        Args:
            urls: List of URLs to scrape
            
        Returns:
            List of ScrapeResult objects
        """
        self.results = []
        self.semaphore = asyncio.Semaphore(self.config.max_concurrent_requests)
        
        async with await self._create_session() as session:
            self.session = session
            
            # Create tasks for all URLs
            tasks = [self._fetch_with_retry(url) for url in urls]
            
            # Execute with progress logging
            logger.info(f"Starting to scrape {len(urls)} URLs...")
            self.results = await asyncio.gather(*tasks)
            
            success_count = sum(1 for r in self.results if r.success)
            logger.info(f"Completed: {success_count}/{len(urls)} successful")
            
        return self.results
    
    async def scrape_single(self, url: str) -> ScrapeResult:
        """Scrape a single URL"""
        results = await self.scrape([url])
        return results[0]
    
    def run(self, urls: List[str]) -> List[ScrapeResult]:
        """
        Synchronous wrapper for scrape()
        
        Args:
            urls: List of URLs to scrape
            
        Returns:
            List of ScrapeResult objects
        """
        return asyncio.run(self.scrape(urls))
    
    def get_successful_results(self) -> List[ScrapeResult]:
        """Get only successful scrape results"""
        return [r for r in self.results if r.success]
    
    def get_failed_results(self) -> List[ScrapeResult]:
        """Get only failed scrape results"""
        return [r for r in self.results if not r.success]
    
    def get_stats(self) -> Dict[str, Any]:
        """Get scraping statistics"""
        if not self.results:
            return {}
        
        successful = self.get_successful_results()
        failed = self.get_failed_results()
        response_times = [r.response_time for r in successful]
        
        return {
            "total_urls": len(self.results),
            "successful": len(successful),
            "failed": len(failed),
            "success_rate": f"{len(successful) / len(self.results) * 100:.1f}%",
            "avg_response_time": f"{sum(response_times) / len(response_times):.2f}s" if response_times else "N/A",
            "min_response_time": f"{min(response_times):.2f}s" if response_times else "N/A",
            "max_response_time": f"{max(response_times):.2f}s" if response_times else "N/A",
        }
