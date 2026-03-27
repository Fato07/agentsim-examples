"""
E-commerce Price Monitor with AgentSIM
Monitor competitor prices on phone-gated wholesale and retail sites
"""

import asyncio
from playwright.async_api import async_playwright
from agentsim import AgentSIM
import json
import sqlite3
from datetime import datetime
from typing import List, Dict
import smtplib
from email.mime.text import MIMEText


class EcommercePriceMonitor:
    def __init__(self, agentsim_api_key: str):
        self.sim = AgentSIM(api_key=agentsim_api_key)
        self.setup_database()
        self.load_monitored_sites()
        
    def setup_database(self):
        """Initialize SQLite database for price tracking"""
        self.conn = sqlite3.connect('price_monitoring.db')
        self.cursor = self.conn.cursor()
        
        # Create tables
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS accounts (
                id INTEGER PRIMARY KEY,
                site_name TEXT,
                email TEXT,
                password TEXT,
                phone TEXT,
                account_type TEXT,
                created_at TIMESTAMP,
                last_login TIMESTAMP,
                status TEXT
            )
        ''')
        
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS price_history (
                id INTEGER PRIMARY KEY,
                site_name TEXT,
                product_id TEXT,
                product_name TEXT,
                price REAL,
                currency TEXT,
                availability TEXT,
                timestamp TIMESTAMP,
                screenshot_path TEXT
            )
        ''')
        
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS price_alerts (
                id INTEGER PRIMARY KEY,
                product_id TEXT,
                alert_type TEXT,
                old_price REAL,
                new_price REAL,
                change_percent REAL,
                timestamp TIMESTAMP,
                notified BOOLEAN
            )
        ''')
        
        self.conn.commit()
    
    def load_monitored_sites(self):
        """Load sites to monitor from config"""
        try:
            with open('monitored_sites.json', 'r') as f:
                self.sites = json.load(f)
        except FileNotFoundError:
            # Default sites structure
            self.sites = {
                "shopify_stores": [
                    {
                        "name": "Competitor Store 1",
                        "url": "https://competitor1.myshopify.com",
                        "requires_account": True,
                        "account_type": "wholesale"
                    }
                ],
                "wholesale_portals": [
                    {
                        "name": "Industry Wholesale Portal",
                        "url": "https://wholesale.example.com",
                        "requires_phone_verification": True
                    }
                ]
            }
    
    async def create_wholesale_account(self, site_config: dict):
        """Create account on wholesale site with phone verification"""
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)
            context = await browser.new_context()
            page = await context.new_page()
            
            try:
                # Navigate to registration
                await page.goto(site_config['url'] + '/register')
                await page.wait_for_load_state('networkidle')
                
                # Fill business information
                await page.fill('input[name="business_name"]', 'Price Analytics Corp')
                await page.fill('input[name="tax_id"]', '12-3456789')  # Use valid format
                await page.fill('input[name="email"]', f"buyer{datetime.now().timestamp()}@example.com")
                await page.fill('input[name="password"]', 'SecureWholesale2024!')
                
                # Phone verification step
                if site_config.get('requires_phone_verification'):
                    print("📱 Starting phone verification for wholesale account...")
                    
                    # Provision real number
                    session = self.sim.provision(country="US")
                    phone_number = session.number
                    print(f"✅ Got number: {phone_number}")
                    
                    # Enter phone
                    await page.fill('input[name="phone"]', phone_number)
                    await page.click('button[type="submit"]')
                    
                    # Wait for SMS
                    print("⏳ Waiting for wholesale verification code...")
                    otp_response = session.wait_for_otp(timeout=120)
                    print(f"✅ Received code: {otp_response.code}")
                    
                    # Enter code
                    await page.fill('input[name="verification_code"]', otp_response.code)
                    await page.click('button:has-text("Verify")')
                    
                    # Clean up
                    session.release()
                
                # Save account
                account_email = f"buyer{datetime.now().timestamp()}@example.com"
                self.cursor.execute('''
                    INSERT INTO accounts (site_name, email, password, phone, account_type, created_at, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (site_config['name'], account_email, 'SecureWholesale2024!', 
                      phone_number if 'phone_number' in locals() else None,
                      'wholesale', datetime.now(), 'active'))
                self.conn.commit()
                
                print(f"✅ Wholesale account created for {site_config['name']}")
                
                return {
                    'email': account_email,
                    'password': 'SecureWholesale2024!',
                    'site': site_config['name']
                }
                
            except Exception as e:
                print(f"❌ Error creating account: {str(e)}")
                if 'session' in locals():
                    session.release()
                raise
            finally:
                await browser.close()
    
    async def monitor_prices(self, site_config: dict, products_to_monitor: List[Dict]):
        """Monitor prices on a specific site"""
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context()
            page = await context.new_page()
            
            try:
                # Login if required
                if site_config.get('requires_account'):
                    await self.login_to_site(page, site_config)
                
                # Monitor each product
                for product in products_to_monitor:
                    try:
                        # Navigate to product
                        await page.goto(product['url'])
                        await page.wait_for_load_state('networkidle')
                        
                        # Extract price based on site structure
                        price_data = await self.extract_price_data(page, site_config)
                        
                        # Take screenshot
                        screenshot_path = f"screenshots/{site_config['name']}_{product['id']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                        await page.screenshot(path=screenshot_path)
                        
                        # Save to database
                        self.cursor.execute('''
                            INSERT INTO price_history 
                            (site_name, product_id, product_name, price, currency, availability, timestamp, screenshot_path)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        ''', (site_config['name'], product['id'], product['name'], 
                              price_data['price'], price_data['currency'], 
                              price_data['availability'], datetime.now(), screenshot_path))
                        
                        # Check for price changes
                        await self.check_price_alerts(site_config['name'], product['id'], price_data['price'])
                        
                        print(f"✅ Monitored {product['name']}: {price_data['currency']}{price_data['price']}")
                        
                        # Rate limiting
                        await asyncio.sleep(5)
                        
                    except Exception as e:
                        print(f"❌ Error monitoring {product['name']}: {str(e)}")
                        continue
                
                self.conn.commit()
                
            finally:
                await browser.close()
    
    async def extract_price_data(self, page, site_config: dict) -> dict:
        """Extract price data based on site structure"""
        price_data = {
            'price': None,
            'currency': 'USD',
            'availability': 'unknown'
        }
        
        # Common selectors for different platforms
        price_selectors = [
            'span.price',
            'div.product-price',
            'meta[property="product:price:amount"]',
            '[data-product-price]',
            '.wholesale-price',
            '.tier-pricing'
        ]
        
        for selector in price_selectors:
            try:
                if await page.is_visible(selector):
                    if selector.startswith('meta'):
                        price_text = await page.get_attribute(selector, 'content')
                    else:
                        price_text = await page.text_content(selector)
                    
                    # Extract numeric price
                    import re
                    price_match = re.search(r'[\d,]+\.?\d*', price_text)
                    if price_match:
                        price_data['price'] = float(price_match.group().replace(',', ''))
                        break
            except:
                continue
        
        # Check availability
        if await page.is_visible('button:has-text("Add to cart")'):
            price_data['availability'] = 'in_stock'
        elif await page.is_visible('text=/out of stock/i'):
            price_data['availability'] = 'out_of_stock'
        
        return price_data
    
    async def check_price_alerts(self, site_name: str, product_id: str, new_price: float):
        """Check if price change triggers an alert"""
        # Get last price
        self.cursor.execute('''
            SELECT price FROM price_history 
            WHERE site_name = ? AND product_id = ?
            ORDER BY timestamp DESC LIMIT 2
        ''', (site_name, product_id))
        
        prices = self.cursor.fetchall()
        if len(prices) >= 2:
            old_price = prices[1][0]
            if old_price != new_price:
                change_percent = ((new_price - old_price) / old_price) * 100
                
                # Create alert if significant change (>5%)
                if abs(change_percent) > 5:
                    self.cursor.execute('''
                        INSERT INTO price_alerts 
                        (product_id, alert_type, old_price, new_price, change_percent, timestamp, notified)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (product_id, 'price_change', old_price, new_price, 
                          change_percent, datetime.now(), False))
                    
                    # Send notification
                    await self.send_price_alert(product_id, old_price, new_price, change_percent)
    
    async def send_price_alert(self, product_id: str, old_price: float, new_price: float, change_percent: float):
        """Send price change alert via email/Slack/webhook"""
        alert_message = f"""
        🚨 Price Alert!
        
        Product: {product_id}
        Old Price: ${old_price:.2f}
        New Price: ${new_price:.2f}
        Change: {change_percent:+.1f}%
        
        Check the dashboard for details.
        """
        
        print(alert_message)
        # TODO: Integrate with notification service
    
    async def generate_price_report(self):
        """Generate competitive pricing report"""
        # Get all products with price history
        self.cursor.execute('''
            SELECT DISTINCT product_id, product_name, site_name 
            FROM price_history
        ''')
        products = self.cursor.fetchall()
        
        report = "# Competitive Price Report\n\n"
        report += f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        
        for product_id, product_name, site_name in products:
            # Get price trend
            self.cursor.execute('''
                SELECT price, timestamp 
                FROM price_history 
                WHERE product_id = ? 
                ORDER BY timestamp DESC 
                LIMIT 30
            ''', (product_id,))
            
            prices = self.cursor.fetchall()
            if prices:
                current_price = prices[0][0]
                avg_price = sum(p[0] for p in prices) / len(prices)
                min_price = min(p[0] for p in prices)
                max_price = max(p[0] for p in prices)
                
                report += f"## {product_name} ({site_name})\n"
                report += f"- Current: ${current_price:.2f}\n"
                report += f"- Average (30 days): ${avg_price:.2f}\n"
                report += f"- Range: ${min_price:.2f} - ${max_price:.2f}\n\n"
        
        # Save report
        with open(f"reports/price_report_{datetime.now().strftime('%Y%m%d')}.md", 'w') as f:
            f.write(report)
        
        return report


async def main():
    # Initialize monitor
    monitor = EcommercePriceMonitor(agentsim_api_key="YOUR_AGENTSIM_API_KEY")
    
    # Create wholesale accounts if needed
    wholesale_site = {
        "name": "Premium Wholesale Hub",
        "url": "https://wholesale.example.com",
        "requires_phone_verification": True
    }
    
    # account = await monitor.create_wholesale_account(wholesale_site)
    
    # Products to monitor
    products = [
        {
            "id": "WIDGET-001",
            "name": "Premium Widget",
            "url": "https://competitor.com/products/premium-widget"
        },
        {
            "id": "GADGET-002", 
            "name": "Smart Gadget Pro",
            "url": "https://competitor.com/products/smart-gadget-pro"
        }
    ]
    
    # Monitor prices
    site_config = {
        "name": "Competitor Store",
        "url": "https://competitor.com",
        "requires_account": True
    }
    
    await monitor.monitor_prices(site_config, products)
    
    # Generate report
    report = await monitor.generate_price_report()
    print(f"\n📊 Report generated: {report[:200]}...")


if __name__ == "__main__":
    import os
    os.makedirs('screenshots', exist_ok=True)
    os.makedirs('reports', exist_ok=True)
    
    asyncio.run(main())