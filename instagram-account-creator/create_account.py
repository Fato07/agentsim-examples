"""
Instagram Account Creator with AgentSIM
Create verified Instagram accounts for social media management
"""

import asyncio
from playwright.async_api import async_playwright
from agentsim import AgentSIM
import random
import string
import csv
from datetime import datetime


class InstagramAccountCreator:
    def __init__(self, agentsim_api_key: str):
        self.sim = AgentSIM(api_key=agentsim_api_key)
        
    async def generate_username(self, base_name: str) -> str:
        """Generate unique username"""
        suffix = ''.join(random.choices(string.digits, k=4))
        return f"{base_name}{suffix}"
    
    async def generate_password(self) -> str:
        """Generate strong password"""
        chars = string.ascii_letters + string.digits + "!@#$%"
        return ''.join(random.choices(chars, k=16))
    
    async def create_account(self, account_info: dict):
        """Create a single Instagram account"""
        async with async_playwright() as p:
            # Launch browser
            browser = await p.chromium.launch(
                headless=False,  # Set True for production
                args=['--disable-blink-features=AutomationControlled']
            )
            
            context = await browser.new_context(
                viewport={'width': 390, 'height': 844},  # Mobile viewport
                user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 14_7_1 like Mac OS X)'
            )
            
            page = await context.new_page()
            
            try:
                # Navigate to Instagram
                await page.goto('https://www.instagram.com/accounts/emailsignup/')
                await page.wait_for_load_state('networkidle')
                
                # Click "Sign up with phone number"
                await page.click('text="Sign up with phone number"')
                await asyncio.sleep(2)
                
                # Get real phone number from AgentSIM
                print("📱 Provisioning real mobile number...")
                session = self.sim.provision(country="US")
                phone_number = session.number
                print(f"✅ Got number: {phone_number}")
                
                # Fill phone number
                await page.fill('input[name="phoneNumber"]', phone_number)
                
                # Fill other details
                await page.fill('input[name="fullName"]', account_info['full_name'])
                await page.fill('input[name="username"]', account_info['username'])
                await page.fill('input[name="password"]', account_info['password'])
                
                # Submit form
                await page.click('button[type="submit"]')
                
                # Wait for SMS verification
                print("⏳ Waiting for verification code...")
                otp_response = session.wait_for_otp(timeout=60)
                verification_code = otp_response.code
                print(f"✅ Received code: {verification_code}")
                
                # Enter verification code
                await page.fill('input[name="confirmationCode"]', verification_code)
                await page.click('button:has-text("Confirm")')
                
                # Handle birthday (required)
                await page.select_option('select[title="Month"]', str(random.randint(1, 12)))
                await page.select_option('select[title="Day"]', str(random.randint(1, 28)))
                await page.select_option('select[title="Year"]', str(random.randint(1990, 2005)))
                await page.click('button:has-text("Next")')
                
                # Wait for account creation
                await page.wait_for_url('**/accounts/registered/**', timeout=30000)
                
                # Save account details
                account_info['phone'] = phone_number
                account_info['created_at'] = datetime.now().isoformat()
                account_info['status'] = 'active'
                
                print(f"🎉 Account created successfully: @{account_info['username']}")
                
                # Clean up
                session.release()
                
                return account_info
                
            except Exception as e:
                print(f"❌ Error creating account: {str(e)}")
                if 'session' in locals():
                    session.release()
                raise
            finally:
                await browser.close()
    
    async def create_multiple_accounts(self, base_name: str, count: int):
        """Create multiple accounts with generated names"""
        accounts = []
        
        for i in range(count):
            account_info = {
                'username': await self.generate_username(base_name),
                'password': await self.generate_password(),
                'full_name': f"{base_name.title()} Account {i+1}",
                'email': f"{base_name}{i+1}@example.com"
            }
            
            try:
                result = await self.create_account(account_info)
                accounts.append(result)
                
                # Save to CSV
                with open('instagram_accounts.csv', 'a', newline='') as f:
                    writer = csv.DictWriter(f, fieldnames=result.keys())
                    if i == 0:
                        writer.writeheader()
                    writer.writerow(result)
                
                # Rate limiting
                if i < count - 1:
                    wait_time = random.randint(300, 600)  # 5-10 minutes
                    print(f"⏱️  Waiting {wait_time}s before next account...")
                    await asyncio.sleep(wait_time)
                    
            except Exception as e:
                print(f"Failed to create account {i+1}: {str(e)}")
                continue
        
        return accounts


async def main():
    # Example: Create accounts for a social media agency
    creator = InstagramAccountCreator(
        agentsim_api_key="YOUR_AGENTSIM_API_KEY"
    )
    
    # Single account
    single_account = await creator.create_account({
        'username': 'mybrand2024',
        'password': 'SecurePass123!',
        'full_name': 'My Brand Official',
        'email': 'contact@mybrand.com'
    })
    
    # Multiple accounts for different clients
    # accounts = await creator.create_multiple_accounts('clientbrand', 3)
    
    print("\n✅ Account creation complete!")
    print(f"📁 Details saved to: instagram_accounts.csv")


if __name__ == "__main__":
    asyncio.run(main())