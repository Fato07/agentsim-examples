"""
LinkedIn Outreach Agent with AgentSIM
Scale B2B outreach with verified LinkedIn accounts
"""

import asyncio
from playwright.async_api import async_playwright
from agentsim import AgentSIM
import json
import csv
from datetime import datetime
import random
from typing import List, Dict


class LinkedInOutreachAgent:
    def __init__(self, agentsim_api_key: str):
        self.sim = AgentSIM(api_key=agentsim_api_key)
        self.accounts = []
        self.load_accounts()
    
    def load_accounts(self):
        """Load existing LinkedIn accounts from storage"""
        try:
            with open('linkedin_accounts.json', 'r') as f:
                self.accounts = json.load(f)
        except FileNotFoundError:
            self.accounts = []
    
    def save_accounts(self):
        """Save accounts to storage"""
        with open('linkedin_accounts.json', 'w') as f:
            json.dump(self.accounts, f, indent=2)
    
    async def create_linkedin_account(self, profile_data: dict):
        """Create a new LinkedIn account with phone verification"""
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=False,  # Set True for production
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-features=IsolateOrigins,site-per-process'
                ]
            )
            
            context = await browser.new_context(
                viewport={'width': 1280, 'height': 800},
                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
            )
            
            # Block unnecessary resources for speed
            await context.route("**/*.{png,jpg,jpeg,gif,svg,mp4,avi,flv,mov,wmv}", 
                               lambda route: route.abort())
            
            page = await context.new_page()
            
            try:
                # Navigate to LinkedIn signup
                await page.goto('https://www.linkedin.com/signup')
                await page.wait_for_load_state('networkidle')
                
                # Fill initial signup form
                await page.fill('input[name="email-or-phone"]', profile_data['email'])
                await page.fill('input[name="password"]', profile_data['password'])
                await page.click('button[data-tracking-control-name="join-form-submit"]')
                
                # Fill profile details
                await page.wait_for_selector('input[name="first-name"]')
                await page.fill('input[name="first-name"]', profile_data['first_name'])
                await page.fill('input[name="last-name"]', profile_data['last_name'])
                await page.click('button[data-tracking-control-name="join-form-details-submit"]')
                
                # Phone verification step
                print("📱 Starting phone verification...")
                await page.wait_for_selector('input[name="phoneNumber"]')
                
                # Get real phone number
                session = self.sim.provision(country=profile_data.get('country', 'US'))
                phone_number = session.number
                print(f"✅ Got number: {phone_number}")
                
                # Enter phone number
                await page.fill('input[name="phoneNumber"]', phone_number)
                await page.click('button[data-tracking-control-name="phone-collection-submit"]')
                
                # Wait for verification code
                print("⏳ Waiting for verification code...")
                otp_response = session.wait_for_otp(timeout=90)
                print(f"✅ Received code: {otp_response.code}")
                
                # Enter verification code
                await page.fill('input[name="pin"]', otp_response.code)
                await page.click('button[data-tracking-control-name="pin-submit"]')
                
                # Complete profile setup
                await self.complete_profile_setup(page, profile_data)
                
                # Save account details
                account = {
                    'email': profile_data['email'],
                    'password': profile_data['password'],
                    'phone': phone_number,
                    'profile_url': page.url,
                    'created_at': datetime.now().isoformat(),
                    'status': 'active',
                    'trust_score': 'verified',
                    'connection_limit': 100,  # Weekly limit for new accounts
                    'messages_sent': 0
                }
                
                self.accounts.append(account)
                self.save_accounts()
                
                print(f"🎉 LinkedIn account created: {profile_data['email']}")
                
                # Clean up
                session.release()
                
                return account
                
            except Exception as e:
                print(f"❌ Error creating account: {str(e)}")
                if 'session' in locals():
                    session.release()
                raise
            finally:
                await browser.close()
    
    async def complete_profile_setup(self, page, profile_data):
        """Complete LinkedIn profile to increase trust score"""
        try:
            # Skip optional steps but fill required ones
            if await page.is_visible('input[name="locationName"]'):
                await page.fill('input[name="locationName"]', profile_data.get('location', 'San Francisco, CA'))
            
            if await page.is_visible('input[name="title"]'):
                await page.fill('input[name="title"]', profile_data.get('title', 'Business Development Manager'))
            
            if await page.is_visible('input[name="company"]'):
                await page.fill('input[name="company"]', profile_data.get('company', 'Growth Consulting'))
            
            # Skip photo upload for automation
            if await page.is_visible('button[aria-label="Skip"]'):
                await page.click('button[aria-label="Skip"]')
            
        except Exception as e:
            print(f"Profile setup warning: {str(e)}")
    
    async def send_outreach_messages(self, account: dict, prospects: List[Dict], message_template: str):
        """Send personalized outreach messages using a verified account"""
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context()
            
            # Load cookies if saved
            if 'cookies' in account:
                await context.add_cookies(account['cookies'])
            
            page = await context.new_page()
            
            try:
                # Login to LinkedIn
                await self.login_to_linkedin(page, account)
                
                messages_sent = 0
                daily_limit = 50  # LinkedIn's approximate daily limit
                
                for prospect in prospects[:daily_limit]:
                    try:
                        # Navigate to prospect profile
                        await page.goto(prospect['linkedin_url'])
                        await page.wait_for_load_state('networkidle')
                        
                        # Check if we can message (1st degree connection or InMail)
                        if await page.is_visible('button[aria-label*="Message"]'):
                            await page.click('button[aria-label*="Message"]')
                            
                            # Personalize message
                            personalized_message = message_template.format(
                                first_name=prospect['first_name'],
                                company=prospect['company'],
                                title=prospect['title']
                            )
                            
                            # Type message
                            await page.wait_for_selector('div[role="textbox"]')
                            await page.fill('div[role="textbox"]', personalized_message)
                            
                            # Send message
                            await page.click('button[type="submit"]')
                            
                            messages_sent += 1
                            account['messages_sent'] += 1
                            
                            print(f"✅ Message sent to {prospect['first_name']} at {prospect['company']}")
                            
                            # Log outreach
                            self.log_outreach(account['email'], prospect, 'sent')
                            
                            # Random delay between messages
                            await asyncio.sleep(random.randint(30, 90))
                            
                        else:
                            # Try to connect first
                            if await page.is_visible('button[aria-label*="Connect"]'):
                                await self.send_connection_request(page, prospect)
                                self.log_outreach(account['email'], prospect, 'connection_requested')
                        
                    except Exception as e:
                        print(f"Failed to message {prospect['first_name']}: {str(e)}")
                        self.log_outreach(account['email'], prospect, 'failed', str(e))
                        continue
                
                # Save updated account stats
                self.save_accounts()
                
                print(f"\n📊 Outreach complete: {messages_sent} messages sent")
                
            finally:
                await browser.close()
    
    async def login_to_linkedin(self, page, account: dict):
        """Login to LinkedIn account"""
        await page.goto('https://www.linkedin.com/login')
        await page.fill('input[name="session_key"]', account['email'])
        await page.fill('input[name="session_password"]', account['password'])
        await page.click('button[type="submit"]')
        
        # Handle potential verification
        if await page.is_visible('input[name="pin"]', timeout=5000):
            print("🔐 Additional verification required...")
            # This would trigger another AgentSIM verification if needed
    
    async def send_connection_request(self, page, prospect: dict):
        """Send connection request with note"""
        await page.click('button[aria-label*="Connect"]')
        
        if await page.is_visible('button[aria-label="Add a note"]'):
            await page.click('button[aria-label="Add a note"]')
            
            note = f"Hi {prospect['first_name']}, I noticed your work at {prospect['company']}. Would love to connect and share insights on {prospect.get('interest_area', 'industry trends')}."
            
            await page.fill('textarea[name="message"]', note)
        
        await page.click('button[aria-label="Send now"]')
    
    def log_outreach(self, account_email: str, prospect: dict, status: str, error: str = None):
        """Log all outreach attempts for tracking and optimization"""
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'account': account_email,
            'prospect': prospect,
            'status': status,
            'error': error
        }
        
        with open('outreach_log.csv', 'a', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=['timestamp', 'account', 'prospect_name', 
                                                    'prospect_company', 'status', 'error'])
            writer.writerow({
                'timestamp': log_entry['timestamp'],
                'account': log_entry['account'],
                'prospect_name': prospect['first_name'] + ' ' + prospect['last_name'],
                'prospect_company': prospect['company'],
                'status': log_entry['status'],
                'error': log_entry['error']
            })


async def main():
    # Initialize agent
    agent = LinkedInOutreachAgent(agentsim_api_key="YOUR_AGENTSIM_API_KEY")
    
    # Example: Create a new LinkedIn account
    profile = {
        'email': 'john.smith.sales@example.com',
        'password': 'SecurePass2024!',
        'first_name': 'John',
        'last_name': 'Smith',
        'location': 'New York, NY',
        'title': 'Business Development Manager',
        'company': 'Growth Solutions Inc'
    }
    
    # Create account (comment out if already created)
    # account = await agent.create_linkedin_account(profile)
    
    # Load prospects (you would get these from your CRM or spreadsheet)
    prospects = [
        {
            'linkedin_url': 'https://linkedin.com/in/example',
            'first_name': 'Jane',
            'last_name': 'Doe', 
            'company': 'Tech Corp',
            'title': 'VP of Sales',
            'interest_area': 'sales automation'
        }
        # Add more prospects here
    ]
    
    # Message template
    template = """Hi {first_name},

I noticed you're the {title} at {company} - impressive work on scaling the sales team!

We help similar companies automate their outbound process and typically see 3x improvement in qualified meetings.

Would you be open to a brief call next week to explore if this could help {company}?

Best,
John"""
    
    # Send outreach using first available account
    if agent.accounts:
        await agent.send_outreach_messages(
            account=agent.accounts[0],
            prospects=prospects,
            message_template=template
        )
    else:
        print("No LinkedIn accounts available. Please create one first.")


if __name__ == "__main__":
    asyncio.run(main())