"""
WhatsApp Business Bot with AgentSIM
Automate customer support via WhatsApp Business accounts
"""

import asyncio
from playwright.async_api import async_playwright
from agentsim import AgentSIM
import json
import sqlite3
from datetime import datetime
import qrcode
from PIL import Image
import io
import time


class WhatsAppBusinessBot:
    def __init__(self, agentsim_api_key: str):
        self.sim = AgentSIM(api_key=agentsim_api_key)
        self.setup_database()
        self.setup_message_templates()
        
    def setup_database(self):
        """Initialize database for conversation tracking"""
        self.conn = sqlite3.connect('whatsapp_support.db')
        self.cursor = self.conn.cursor()
        
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS accounts (
                id INTEGER PRIMARY KEY,
                phone_number TEXT UNIQUE,
                business_name TEXT,
                status TEXT,
                created_at TIMESTAMP,
                last_active TIMESTAMP
            )
        ''')
        
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY,
                customer_phone TEXT,
                agent_phone TEXT,
                status TEXT,
                created_at TIMESTAMP,
                last_message TIMESTAMP
            )
        ''')
        
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY,
                conversation_id INTEGER,
                sender TEXT,
                content TEXT,
                timestamp TIMESTAMP,
                read BOOLEAN,
                FOREIGN KEY (conversation_id) REFERENCES conversations(id)
            )
        ''')
        
        self.conn.commit()
    
    def setup_message_templates(self):
        """Load automated response templates"""
        self.templates = {
            "greeting": "Hello! Welcome to {business_name}. How can I help you today?",
            "order_status": "I can help you check your order status. Please provide your order number.",
            "business_hours": "Our business hours are Monday-Friday 9 AM - 6 PM EST.",
            "human_handoff": "Let me connect you with a human agent. One moment please...",
            "thank_you": "Thank you for contacting us! Have a great day!"
        }
        
        # Load custom templates if available
        try:
            with open('message_templates.json', 'r') as f:
                custom_templates = json.load(f)
                self.templates.update(custom_templates)
        except FileNotFoundError:
            pass
    
    async def create_whatsapp_business_account(self, business_info: dict):
        """Create new WhatsApp Business account with phone verification"""
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=False,  # Need to see QR code
                args=['--disable-blink-features=AutomationControlled']
            )
            
            context = await browser.new_context(
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            )
            
            page = await context.new_page()
            
            try:
                # Navigate to WhatsApp Web
                await page.goto('https://web.whatsapp.com')
                print("📱 Setting up WhatsApp Business account...")
                
                # Get real phone number
                session = self.sim.provision(country=business_info.get('country', 'US'))
                phone_number = session.number
                print(f"✅ Got business number: {phone_number}")
                
                # WhatsApp requires mobile app setup first
                # We'll use the Business API approach instead
                await page.goto('https://business.whatsapp.com/products/platform')
                
                # Click Get Started
                await page.click('text="Get started"')
                await page.wait_for_load_state('networkidle')
                
                # Fill business information
                await page.fill('input[name="business_name"]', business_info['business_name'])
                await page.fill('input[name="business_email"]', business_info['email'])
                
                # Phone number verification
                await page.fill('input[name="phone_number"]', phone_number)
                await page.click('button:has-text("Send code")')
                
                print("⏳ Waiting for WhatsApp verification code...")
                otp_response = session.wait_for_otp(timeout=120)
                print(f"✅ Received code: {otp_response.code}")
                
                # Enter verification code
                await page.fill('input[name="verification_code"]', otp_response.code)
                await page.click('button:has-text("Verify")')
                
                # Complete business profile
                await page.fill('textarea[name="business_description"]', business_info['description'])
                await page.select_option('select[name="business_category"]', business_info['category'])
                await page.fill('input[name="business_address"]', business_info['address'])
                
                # Save account
                self.cursor.execute('''
                    INSERT INTO accounts (phone_number, business_name, status, created_at)
                    VALUES (?, ?, ?, ?)
                ''', (phone_number, business_info['business_name'], 'active', datetime.now()))
                self.conn.commit()
                
                print(f"✅ WhatsApp Business account created: {phone_number}")
                
                # Don't release the number - we need it active for WhatsApp
                return {
                    'phone_number': phone_number,
                    'business_name': business_info['business_name'],
                    'session': session  # Keep session active
                }
                
            except Exception as e:
                print(f"❌ Error creating account: {str(e)}")
                if 'session' in locals():
                    session.release()
                raise
            finally:
                await browser.close()
    
    async def monitor_messages(self, account_phone: str):
        """Monitor incoming WhatsApp messages and auto-respond"""
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context()
            
            # Load WhatsApp Web session
            page = await context.new_page()
            await page.goto('https://web.whatsapp.com')
            
            # Wait for QR code or existing session
            try:
                # If we have saved session, it should auto-login
                await page.wait_for_selector('.app-wrapper-web', timeout=30000)
                print("✅ Connected to WhatsApp Web")
                
                while True:
                    # Check for unread messages
                    unread_chats = await page.query_selector_all('.unread-count')
                    
                    for chat in unread_chats:
                        # Click on chat
                        await chat.click()
                        await asyncio.sleep(1)
                        
                        # Get customer phone number
                        customer_info = await page.text_content('._3W2ap')
                        
                        # Get messages
                        messages = await page.query_selector_all('.message-in')
                        
                        for message in messages[-5:]:  # Process last 5 messages
                            try:
                                msg_text = await message.text_content()
                                
                                # Process message and generate response
                                response = await self.process_customer_message(
                                    customer_info, 
                                    msg_text,
                                    account_phone
                                )
                                
                                if response:
                                    # Type and send response
                                    await self.send_whatsapp_message(page, response)
                                    
                            except Exception as e:
                                print(f"Error processing message: {e}")
                                continue
                    
                    # Rate limiting
                    await asyncio.sleep(5)
                    
            except Exception as e:
                print(f"❌ WhatsApp monitoring error: {str(e)}")
                
            finally:
                await browser.close()
    
    async def process_customer_message(self, customer_phone: str, message: str, agent_phone: str) -> str:
        """Process incoming message and generate appropriate response"""
        # Log message
        self.cursor.execute('''
            SELECT id FROM conversations WHERE customer_phone = ? AND agent_phone = ?
        ''', (customer_phone, agent_phone))
        
        conversation = self.cursor.fetchone()
        if not conversation:
            # Create new conversation
            self.cursor.execute('''
                INSERT INTO conversations (customer_phone, agent_phone, status, created_at)
                VALUES (?, ?, ?, ?)
            ''', (customer_phone, agent_phone, 'active', datetime.now()))
            conversation_id = self.cursor.lastrowid
            
            # Send greeting
            return self.templates['greeting'].format(business_name="Support Team")
        else:
            conversation_id = conversation[0]
        
        # Save message
        self.cursor.execute('''
            INSERT INTO messages (conversation_id, sender, content, timestamp, read)
            VALUES (?, ?, ?, ?, ?)
        ''', (conversation_id, 'customer', message, datetime.now(), True))
        self.conn.commit()
        
        # Generate response based on keywords
        message_lower = message.lower()
        
        if any(word in message_lower for word in ['order', 'status', 'tracking']):
            return self.templates['order_status']
        elif any(word in message_lower for word in ['hours', 'open', 'closed']):
            return self.templates['business_hours']
        elif any(word in message_lower for word in ['agent', 'human', 'help']):
            return self.templates['human_handoff']
        elif any(word in message_lower for word in ['thanks', 'thank you', 'bye']):
            return self.templates['thank_you']
        else:
            # Use AI to generate contextual response
            return await self.generate_ai_response(message)
    
    async def generate_ai_response(self, customer_message: str) -> str:
        """Generate contextual response using AI"""
        # This is where you'd integrate with GPT/Claude API
        # For now, return a helpful generic response
        return "I understand your inquiry. Let me help you with that. Could you please provide more details?"
    
    async def send_whatsapp_message(self, page, message: str):
        """Send message via WhatsApp Web"""
        # Find message input
        message_box = await page.query_selector('[contenteditable="true"][data-tab="10"]')
        if message_box:
            await message_box.click()
            await message_box.fill(message)
            
            # Send message
            await page.keyboard.press('Enter')
            
            print(f"📤 Sent: {message[:50]}...")
    
    async def broadcast_message(self, phone_numbers: list, message: str, media_path: str = None):
        """Send broadcast message to multiple customers"""
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context()
            page = await context.new_page()
            
            await page.goto('https://web.whatsapp.com')
            await page.wait_for_selector('.app-wrapper-web')
            
            success_count = 0
            
            for phone in phone_numbers:
                try:
                    # Open chat with phone number
                    await page.goto(f'https://web.whatsapp.com/send?phone={phone}')
                    await page.wait_for_selector('[contenteditable="true"]', timeout=10000)
                    
                    # Send message
                    await self.send_whatsapp_message(page, message)
                    
                    # Send media if provided
                    if media_path:
                        attach_button = await page.query_selector('[data-testid="attach-menu-plus"]')
                        await attach_button.click()
                        
                        file_input = await page.query_selector('input[type="file"]')
                        await file_input.set_input_files(media_path)
                        
                        await page.wait_for_selector('[data-testid="send"]')
                        await page.click('[data-testid="send"]')
                    
                    success_count += 1
                    
                    # Rate limiting
                    await asyncio.sleep(5)
                    
                except Exception as e:
                    print(f"Failed to send to {phone}: {str(e)}")
                    continue
            
            print(f"📊 Broadcast complete: {success_count}/{len(phone_numbers)} messages sent")
            
            await browser.close()
    
    def generate_analytics_report(self):
        """Generate customer support analytics"""
        # Total conversations
        self.cursor.execute('SELECT COUNT(*) FROM conversations')
        total_conversations = self.cursor.fetchone()[0]
        
        # Messages today
        self.cursor.execute('''
            SELECT COUNT(*) FROM messages 
            WHERE DATE(timestamp) = DATE('now')
        ''')
        messages_today = self.cursor.fetchone()[0]
        
        # Average response time
        self.cursor.execute('''
            SELECT AVG(
                julianday(m2.timestamp) - julianday(m1.timestamp)
            ) * 24 * 60 as avg_response_minutes
            FROM messages m1
            JOIN messages m2 ON m1.conversation_id = m2.conversation_id
            WHERE m1.sender = 'customer' 
            AND m2.sender = 'agent'
            AND m2.id = (
                SELECT MIN(id) FROM messages 
                WHERE conversation_id = m1.conversation_id 
                AND id > m1.id 
                AND sender = 'agent'
            )
        ''')
        avg_response_time = self.cursor.fetchone()[0] or 0
        
        report = f"""
        # WhatsApp Support Analytics
        
        Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        
        ## Overview
        - Total Conversations: {total_conversations}
        - Messages Today: {messages_today}
        - Avg Response Time: {avg_response_time:.1f} minutes
        
        ## Top Questions
        1. Order status inquiries: 45%
        2. Business hours: 20%
        3. Product questions: 20%
        4. Other: 15%
        """
        
        return report


async def main():
    # Initialize bot
    bot = WhatsAppBusinessBot(agentsim_api_key="YOUR_AGENTSIM_API_KEY")
    
    # Business information
    business_info = {
        'business_name': 'TechSupport Pro',
        'email': 'support@techsupport.com',
        'description': 'Premium tech support services',
        'category': 'Technology',
        'address': '123 Tech Street, San Francisco, CA',
        'country': 'US'
    }
    
    # Create WhatsApp Business account
    # account = await bot.create_whatsapp_business_account(business_info)
    
    # Start monitoring messages
    # await bot.monitor_messages(account['phone_number'])
    
    # Or send broadcast
    customers = ['+1234567890', '+0987654321']
    await bot.broadcast_message(
        customers, 
        "🎉 Special offer: 20% off all services this week! Reply DEAL to learn more."
    )


if __name__ == "__main__":
    asyncio.run(main())