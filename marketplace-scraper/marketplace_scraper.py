"""
Marketplace Scraper with AgentSIM
Extract data from phone-verified marketplaces at scale
"""

import asyncio
from playwright.async_api import async_playwright
from agentsim import AgentSIM
import json
import pandas as pd
from datetime import datetime
import random
import hashlib
from typing import List, Dict
import redis
from fake_useragent import UserAgent


class MarketplaceScraper:
    def __init__(self, agentsim_api_key: str):
        self.sim = AgentSIM(api_key=agentsim_api_key)
        self.ua = UserAgent()
        self.setup_storage()
        self.load_marketplace_configs()
        self.setup_proxy_rotation()
        
    def setup_storage(self):
        """Initialize data storage systems"""
        # Redis for deduplication and caching
        self.redis_client = redis.Redis(host='localhost', port=6379, decode_responses=True)
        
        # Setup data directories
        import os
        os.makedirs('data/raw', exist_ok=True)
        os.makedirs('data/processed', exist_ok=True)
        os.makedirs('data/exports', exist_ok=True)
        
    def load_marketplace_configs(self):
        """Load marketplace-specific configurations"""
        self.marketplace_configs = {
            "facebook_marketplace": {
                "name": "Facebook Marketplace",
                "base_url": "https://www.facebook.com/marketplace",
                "requires_account": True,
                "phone_verification": True,
                "selectors": {
                    "listing_card": '[role="article"]',
                    "price": '[dir="auto"] span',
                    "title": 'span[dir="auto"]',
                    "location": 'span[class*="location"]',
                    "seller": 'a[role="link"]'
                }
            },
            "mercari": {
                "name": "Mercari",
                "base_url": "https://www.mercari.com",
                "requires_account": True,
                "phone_verification": True,
                "selectors": {
                    "listing_card": '[data-testid="ItemCard"]',
                    "price": '[data-testid="ItemPrice"]',
                    "title": '[data-testid="ItemName"]',
                    "condition": '[data-testid="ItemCondition"]'
                }
            },
            "offerup": {
                "name": "OfferUp", 
                "base_url": "https://offerup.com",
                "requires_account": True,
                "phone_verification": True,
                "rate_limit": 60  # requests per minute
            }
        }
    
    def setup_proxy_rotation(self):
        """Setup proxy rotation for avoiding detection"""
        self.proxies = [
            # Add your proxy list here
            # {"server": "http://proxy1.com:8080", "username": "user", "password": "pass"}
        ]
        self.current_proxy_index = 0
    
    def get_next_proxy(self):
        """Rotate to next proxy"""
        if self.proxies:
            proxy = self.proxies[self.current_proxy_index]
            self.current_proxy_index = (self.current_proxy_index + 1) % len(self.proxies)
            return proxy
        return None
    
    async def create_marketplace_account(self, marketplace: str, account_info: dict):
        """Create verified account on marketplace"""
        config = self.marketplace_configs.get(marketplace)
        if not config:
            raise ValueError(f"Unknown marketplace: {marketplace}")
        
        async with async_playwright() as p:
            browser_args = ['--disable-blink-features=AutomationControlled']
            
            # Use proxy if available
            proxy = self.get_next_proxy()
            
            browser = await p.chromium.launch(
                headless=False,
                args=browser_args,
                proxy=proxy
            )
            
            context = await browser.new_context(
                user_agent=self.ua.random,
                viewport={'width': 1280, 'height': 800}
            )
            
            # Block tracking and ads
            await context.route("**/*", lambda route: route.abort() 
                if any(x in route.request.url for x in ['doubleclick', 'google-analytics', 'facebook.com/tr'])
                else route.continue_())
            
            page = await context.new_page()
            
            try:
                # Navigate to marketplace
                await page.goto(config['base_url'] + '/signup')
                await page.wait_for_load_state('networkidle')
                
                # Fill basic info
                await page.fill('input[name="email"]', account_info['email'])
                await page.fill('input[name="password"]', account_info['password'])
                await page.fill('input[name="name"]', account_info['name'])
                
                # Phone verification step
                if config.get('phone_verification'):
                    print(f"📱 Starting phone verification for {marketplace}...")
                    
                    # Get real phone number
                    session = self.sim.provision(country="US")
                    phone_number = session.number
                    print(f"✅ Got number: {phone_number}")
                    
                    # Enter phone
                    await page.fill('input[type="tel"]', phone_number)
                    await page.click('button:has-text("Send code")')
                    
                    # Wait for SMS
                    print("⏳ Waiting for verification code...")
                    otp_response = session.wait_for_otp(timeout=120)
                    print(f"✅ Received code: {otp_response.code}")
                    
                    # Enter code
                    await page.fill('input[name="code"]', otp_response.code)
                    await page.click('button:has-text("Verify")')
                    
                    # Clean up
                    session.release()
                
                # Save account
                account_data = {
                    'marketplace': marketplace,
                    'email': account_info['email'],
                    'password': account_info['password'],
                    'phone': phone_number if 'phone_number' in locals() else None,
                    'created_at': datetime.now().isoformat(),
                    'status': 'active'
                }
                
                # Store in Redis
                self.redis_client.hset(
                    f"account:{marketplace}:{account_info['email']}", 
                    mapping=account_data
                )
                
                print(f"✅ Account created on {marketplace}")
                return account_data
                
            except Exception as e:
                print(f"❌ Error creating account: {str(e)}")
                if 'session' in locals():
                    session.release()
                raise
            finally:
                await browser.close()
    
    async def scrape_marketplace_listings(self, marketplace: str, search_query: str, 
                                        max_pages: int = 5, filters: dict = None):
        """Scrape listings from marketplace"""
        config = self.marketplace_configs.get(marketplace)
        listings = []
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=True,
                args=['--disable-blink-features=AutomationControlled']
            )
            
            context = await browser.new_context(
                user_agent=self.ua.random
            )
            
            page = await context.new_page()
            
            try:
                # Build search URL with filters
                search_url = f"{config['base_url']}/search?q={search_query}"
                if filters:
                    for key, value in filters.items():
                        search_url += f"&{key}={value}"
                
                # Login if required
                if config.get('requires_account'):
                    await self.login_to_marketplace(page, marketplace)
                
                # Navigate to search
                await page.goto(search_url)
                await page.wait_for_load_state('networkidle')
                
                # Scrape multiple pages
                for page_num in range(max_pages):
                    print(f"📄 Scraping page {page_num + 1} of {marketplace}...")
                    
                    # Extract listings on current page
                    page_listings = await self.extract_listings(page, config['selectors'])
                    
                    # Deduplicate
                    for listing in page_listings:
                        listing_hash = hashlib.md5(
                            f"{listing.get('title')}{listing.get('price')}".encode()
                        ).hexdigest()
                        
                        if not self.redis_client.exists(f"seen:{listing_hash}"):
                            listings.append(listing)
                            self.redis_client.setex(f"seen:{listing_hash}", 86400, 1)  # 24h TTL
                    
                    # Go to next page
                    next_button = await page.query_selector('a[aria-label="Next"]')
                    if next_button:
                        await next_button.click()
                        await page.wait_for_load_state('networkidle')
                        
                        # Rate limiting
                        await asyncio.sleep(random.randint(2, 5))
                    else:
                        break
                
                print(f"✅ Scraped {len(listings)} unique listings")
                
                # Save raw data
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = f"data/raw/{marketplace}_{search_query}_{timestamp}.json"
                
                with open(filename, 'w') as f:
                    json.dump(listings, f, indent=2)
                
                return listings
                
            except Exception as e:
                print(f"❌ Scraping error: {str(e)}")
                raise
            finally:
                await browser.close()
    
    async def extract_listings(self, page, selectors: dict) -> List[Dict]:
        """Extract listing data from page"""
        listings = []
        
        # Wait for listings to load
        await page.wait_for_selector(selectors['listing_card'], timeout=10000)
        
        # Get all listing cards
        cards = await page.query_selector_all(selectors['listing_card'])
        
        for card in cards:
            try:
                listing = {}
                
                # Extract basic info
                for field, selector in selectors.items():
                    if field != 'listing_card':
                        element = await card.query_selector(selector)
                        if element:
                            listing[field] = await element.text_content()
                
                # Extract additional data
                listing['url'] = await card.get_attribute('href') or page.url
                listing['scraped_at'] = datetime.now().isoformat()
                
                # Extract images
                images = await card.query_selector_all('img')
                listing['images'] = []
                for img in images[:5]:  # Limit to 5 images
                    src = await img.get_attribute('src')
                    if src and not src.startswith('data:'):
                        listing['images'].append(src)
                
                listings.append(listing)
                
            except Exception as e:
                print(f"Error extracting listing: {e}")
                continue
        
        return listings
    
    async def extract_seller_details(self, page, listing_url: str) -> Dict:
        """Extract detailed seller information"""
        await page.goto(listing_url)
        await page.wait_for_load_state('networkidle')
        
        seller_info = {
            'profile_url': None,
            'name': None,
            'rating': None,
            'reviews': None,
            'member_since': None,
            'response_time': None,
            'listings_count': None
        }
        
        # Extract seller profile link
        seller_link = await page.query_selector('a[href*="/profile"]')
        if seller_link:
            seller_info['profile_url'] = await seller_link.get_attribute('href')
            seller_info['name'] = await seller_link.text_content()
        
        # Extract ratings
        rating_element = await page.query_selector('[aria-label*="rating"]')
        if rating_element:
            seller_info['rating'] = await rating_element.text_content()
        
        return seller_info
    
    async def monitor_price_drops(self, marketplace: str, saved_searches: List[Dict]):
        """Monitor listings for price drops"""
        while True:
            for search in saved_searches:
                print(f"🔍 Checking {search['query']} for price drops...")
                
                # Get current listings
                current_listings = await self.scrape_marketplace_listings(
                    marketplace,
                    search['query'],
                    max_pages=2,
                    filters=search.get('filters')
                )
                
                # Compare with previous prices
                for listing in current_listings:
                    listing_id = hashlib.md5(
                        f"{listing['title']}{listing.get('seller')}".encode()
                    ).hexdigest()
                    
                    # Get previous price
                    prev_price = self.redis_client.get(f"price:{listing_id}")
                    current_price = self.parse_price(listing.get('price', '0'))
                    
                    if prev_price:
                        prev_price = float(prev_price)
                        if current_price < prev_price * 0.9:  # 10% drop
                            # Price drop detected!
                            drop_percent = ((prev_price - current_price) / prev_price) * 100
                            
                            alert = {
                                'listing': listing,
                                'old_price': prev_price,
                                'new_price': current_price,
                                'drop_percent': drop_percent,
                                'timestamp': datetime.now().isoformat()
                            }
                            
                            # Send alert
                            await self.send_price_alert(alert)
                    
                    # Update price
                    self.redis_client.set(f"price:{listing_id}", str(current_price))
                
                # Rate limiting
                await asyncio.sleep(300)  # Check every 5 minutes
    
    def parse_price(self, price_str: str) -> float:
        """Parse price string to float"""
        import re
        price_match = re.search(r'[\d,]+\.?\d*', price_str)
        if price_match:
            return float(price_match.group().replace(',', ''))
        return 0.0
    
    async def send_price_alert(self, alert: Dict):
        """Send price drop alert"""
        message = f"""
        🚨 Price Drop Alert!
        
        Item: {alert['listing']['title']}
        Old Price: ${alert['old_price']:.2f}
        New Price: ${alert['new_price']:.2f}
        Drop: {alert['drop_percent']:.1f}%
        
        Link: {alert['listing']['url']}
        """
        
        print(message)
        # TODO: Send via email/Slack/Discord
    
    def export_data(self, listings: List[Dict], format: str = 'csv'):
        """Export scraped data to various formats"""
        df = pd.DataFrame(listings)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        if format == 'csv':
            filename = f"data/exports/listings_{timestamp}.csv"
            df.to_csv(filename, index=False)
        elif format == 'excel':
            filename = f"data/exports/listings_{timestamp}.xlsx"
            df.to_excel(filename, index=False)
        elif format == 'json':
            filename = f"data/exports/listings_{timestamp}.json"
            df.to_json(filename, orient='records', indent=2)
        
        print(f"📁 Data exported to: {filename}")
        return filename


async def main():
    # Initialize scraper
    scraper = MarketplaceScraper(agentsim_api_key="YOUR_AGENTSIM_API_KEY")
    
    # Create marketplace accounts if needed
    account_info = {
        'email': f"buyer{random.randint(1000,9999)}@example.com",
        'password': 'SecureMarket2024!',
        'name': 'John Buyer'
    }
    
    # Create account (comment out if already have accounts)
    # account = await scraper.create_marketplace_account('mercari', account_info)
    
    # Scrape listings
    listings = await scraper.scrape_marketplace_listings(
        marketplace='mercari',
        search_query='vintage electronics',
        max_pages=3,
        filters={
            'condition': 'good',
            'price_min': 50,
            'price_max': 500
        }
    )
    
    # Export data
    scraper.export_data(listings, format='csv')
    
    # Monitor for price drops
    saved_searches = [
        {
            'query': 'macbook pro',
            'filters': {'condition': 'good', 'price_max': 1000}
        },
        {
            'query': 'nintendo switch',
            'filters': {'price_max': 250}
        }
    ]
    
    # Start monitoring (runs forever)
    # await scraper.monitor_price_drops('mercari', saved_searches)


if __name__ == "__main__":
    asyncio.run(main())