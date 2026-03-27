"""
QA Signup Flow Tester with AgentSIM
Test your signup flows with real phone verification at scale
"""

import asyncio
from playwright.async_api import async_playwright
from agentsim import AgentSIM
import json
import time
from datetime import datetime
from typing import Dict, List
import pytest
import allure
from dataclasses import dataclass
import yaml
import pandas as pd


@dataclass
class TestResult:
    test_name: str
    status: str
    duration_ms: int
    phone_number: str = None
    error_message: str = None
    screenshots: List[str] = None
    verification_time_ms: int = None


class SignupFlowTester:
    def __init__(self, agentsim_api_key: str, config_file: str = 'test_config.yaml'):
        self.sim = AgentSIM(api_key=agentsim_api_key)
        self.load_test_config(config_file)
        self.test_results = []
        self.setup_reporting()
        
    def load_test_config(self, config_file: str):
        """Load test configuration from YAML"""
        try:
            with open(config_file, 'r') as f:
                self.config = yaml.safe_load(f)
        except FileNotFoundError:
            # Default configuration
            self.config = {
                'base_url': 'https://your-app.com',
                'signup_path': '/signup',
                'test_environments': ['staging', 'production'],
                'parallel_tests': 5,
                'phone_verification': {
                    'enabled': True,
                    'timeout_seconds': 120,
                    'retry_attempts': 3
                },
                'load_test': {
                    'enabled': False,
                    'concurrent_users': 10,
                    'duration_minutes': 30
                }
            }
    
    def setup_reporting(self):
        """Setup test reporting directories"""
        import os
        os.makedirs('reports', exist_ok=True)
        os.makedirs('reports/screenshots', exist_ok=True)
        os.makedirs('reports/videos', exist_ok=True)
        os.makedirs('reports/logs', exist_ok=True)
    
    @allure.feature('Signup Flow')
    @allure.story('Basic Signup with Phone Verification')
    async def test_basic_signup_flow(self, environment: str = 'staging'):
        """Test basic signup flow with phone verification"""
        test_start = time.time()
        result = TestResult(
            test_name=f"basic_signup_{environment}",
            status='started',
            duration_ms=0
        )
        
        async with async_playwright() as p:
            # Launch browser with video recording
            browser = await p.chromium.launch(
                headless=self.config.get('headless', True)
            )
            
            context = await browser.new_context(
                record_video_dir="reports/videos",
                viewport={'width': 1280, 'height': 720}
            )
            
            page = await context.new_page()
            
            try:
                # Navigate to signup page
                url = f"{self.config['base_url']}{self.config['signup_path']}"
                await page.goto(url)
                await page.wait_for_load_state('networkidle')
                
                # Take screenshot of signup page
                await page.screenshot(path='reports/screenshots/signup_page.png')
                
                # Fill signup form
                test_data = self.generate_test_data()
                await self.fill_signup_form(page, test_data)
                
                # Handle phone verification
                if self.config['phone_verification']['enabled']:
                    verification_result = await self.handle_phone_verification(page)
                    result.phone_number = verification_result['phone_number']
                    result.verification_time_ms = verification_result['duration_ms']
                
                # Verify successful signup
                await self.verify_signup_success(page)
                
                # Take success screenshot
                await page.screenshot(path='reports/screenshots/signup_success.png')
                
                result.status = 'passed'
                
            except Exception as e:
                result.status = 'failed'
                result.error_message = str(e)
                
                # Take error screenshot
                await page.screenshot(path='reports/screenshots/signup_error.png')
                
                raise
                
            finally:
                # Calculate duration
                result.duration_ms = int((time.time() - test_start) * 1000)
                self.test_results.append(result)
                
                await context.close()
                await browser.close()
        
        return result
    
    def generate_test_data(self) -> Dict:
        """Generate test user data"""
        import random
        import string
        
        timestamp = int(time.time())
        random_suffix = ''.join(random.choices(string.ascii_lowercase, k=6))
        
        return {
            'email': f'test_{timestamp}_{random_suffix}@example.com',
            'password': 'Test@Password123!',
            'first_name': 'Test',
            'last_name': 'User',
            'username': f'testuser_{timestamp}',
            'date_of_birth': '01/01/1990'
        }
    
    async def fill_signup_form(self, page, test_data: Dict):
        """Fill signup form with test data"""
        # Common form field selectors
        field_mappings = {
            'email': ['input[type="email"]', 'input[name="email"]', '#email'],
            'password': ['input[type="password"]', 'input[name="password"]', '#password'],
            'first_name': ['input[name="firstName"]', 'input[name="first_name"]', '#firstName'],
            'last_name': ['input[name="lastName"]', 'input[name="last_name"]', '#lastName'],
            'username': ['input[name="username"]', '#username'],
        }
        
        # Fill each field
        for field, selectors in field_mappings.items():
            if field in test_data:
                for selector in selectors:
                    try:
                        if await page.is_visible(selector):
                            await page.fill(selector, test_data[field])
                            break
                    except:
                        continue
        
        # Submit form
        submit_button = await page.query_selector('button[type="submit"]')
        if submit_button:
            await submit_button.click()
        else:
            # Try common submit button texts
            for text in ['Sign Up', 'Register', 'Create Account', 'Continue']:
                try:
                    await page.click(f'button:has-text("{text}")')
                    break
                except:
                    continue
    
    async def handle_phone_verification(self, page) -> Dict:
        """Handle phone verification step"""
        verification_start = time.time()
        
        # Wait for phone input field
        phone_selectors = [
            'input[type="tel"]',
            'input[name="phone"]',
            'input[name="phoneNumber"]',
            '#phone'
        ]
        
        phone_input = None
        for selector in phone_selectors:
            try:
                await page.wait_for_selector(selector, timeout=5000)
                phone_input = selector
                break
            except:
                continue
        
        if not phone_input:
            raise Exception("Phone input field not found")
        
        # Provision real phone number
        print("📱 Provisioning phone number for testing...")
        session = self.sim.provision(country="US")
        phone_number = session.number
        print(f"✅ Got test number: {phone_number}")
        
        # Enter phone number
        await page.fill(phone_input, phone_number)
        
        # Submit phone number
        await self.submit_phone_number(page)
        
        # Wait for OTP input
        await page.wait_for_selector('input[name="code"], input[name="otp"], input[name="verification_code"]')
        
        # Wait for SMS
        print("⏳ Waiting for verification code...")
        otp_response = session.wait_for_otp(
            timeout=self.config['phone_verification']['timeout_seconds']
        )
        print(f"✅ Received code: {otp_response.code}")
        
        # Enter OTP
        otp_selectors = [
            'input[name="code"]',
            'input[name="otp"]',
            'input[name="verification_code"]',
            'input[type="number"]'
        ]
        
        for selector in otp_selectors:
            try:
                if await page.is_visible(selector):
                    await page.fill(selector, otp_response.code)
                    break
            except:
                continue
        
        # Submit OTP
        await self.submit_verification_code(page)
        
        # Clean up
        session.release()
        
        return {
            'phone_number': phone_number,
            'verification_code': otp_response.code,
            'duration_ms': int((time.time() - verification_start) * 1000)
        }
    
    async def submit_phone_number(self, page):
        """Submit phone number form"""
        for button_text in ['Send Code', 'Send SMS', 'Verify', 'Continue', 'Next']:
            try:
                await page.click(f'button:has-text("{button_text}")', timeout=2000)
                return
            except:
                continue
        
        # Try submitting form
        await page.press('input[type="tel"]', 'Enter')
    
    async def submit_verification_code(self, page):
        """Submit verification code"""
        for button_text in ['Verify', 'Submit', 'Confirm', 'Continue']:
            try:
                await page.click(f'button:has-text("{button_text}")', timeout=2000)
                return
            except:
                continue
    
    async def verify_signup_success(self, page):
        """Verify successful signup"""
        # Common success indicators
        success_indicators = [
            'Welcome',
            'Dashboard',
            'Profile',
            'Account created',
            'Success',
            'Congratulations'
        ]
        
        # Wait for any success indicator
        for indicator in success_indicators:
            try:
                await page.wait_for_selector(f'text=/{indicator}/i', timeout=5000)
                return
            except:
                continue
        
        # Check if we're on a different page (successful redirect)
        current_url = page.url
        if 'dashboard' in current_url or 'home' in current_url or 'profile' in current_url:
            return
        
        raise Exception("Could not verify successful signup")
    
    async def run_load_test(self, concurrent_users: int = 10, duration_minutes: int = 30):
        """Run load test with multiple concurrent signups"""
        print(f"🚀 Starting load test: {concurrent_users} users for {duration_minutes} minutes")
        
        start_time = time.time()
        end_time = start_time + (duration_minutes * 60)
        
        completed_signups = 0
        failed_signups = 0
        
        async def signup_worker(worker_id: int):
            nonlocal completed_signups, failed_signups
            
            while time.time() < end_time:
                try:
                    result = await self.test_basic_signup_flow(f'load_test_{worker_id}')
                    if result.status == 'passed':
                        completed_signups += 1
                    else:
                        failed_signups += 1
                    
                    # Random delay between signups
                    await asyncio.sleep(random.randint(5, 15))
                    
                except Exception as e:
                    failed_signups += 1
                    print(f"Worker {worker_id} error: {str(e)}")
        
        # Start concurrent workers
        workers = [signup_worker(i) for i in range(concurrent_users)]
        await asyncio.gather(*workers)
        
        # Generate load test report
        self.generate_load_test_report(completed_signups, failed_signups, duration_minutes)
    
    def generate_test_report(self):
        """Generate comprehensive test report"""
        # Convert results to DataFrame
        results_data = []
        for result in self.test_results:
            results_data.append({
                'Test Name': result.test_name,
                'Status': result.status,
                'Duration (ms)': result.duration_ms,
                'Phone Number': result.phone_number,
                'Verification Time (ms)': result.verification_time_ms,
                'Error': result.error_message
            })
        
        df = pd.DataFrame(results_data)
        
        # Generate statistics
        total_tests = len(self.test_results)
        passed_tests = len([r for r in self.test_results if r.status == 'passed'])
        failed_tests = len([r for r in self.test_results if r.status == 'failed'])
        
        avg_duration = df['Duration (ms)'].mean()
        avg_verification_time = df['Verification Time (ms)'].dropna().mean()
        
        # Create HTML report
        html_report = f"""
        <html>
        <head>
            <title>Signup Flow Test Report</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .summary {{ background: #f0f0f0; padding: 20px; border-radius: 5px; }}
                .passed {{ color: green; }}
                .failed {{ color: red; }}
                table {{ border-collapse: collapse; width: 100%; margin-top: 20px; }}
                th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
                th {{ background-color: #4CAF50; color: white; }}
            </style>
        </head>
        <body>
            <h1>Signup Flow Test Report</h1>
            <div class="summary">
                <h2>Summary</h2>
                <p>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                <p>Total Tests: {total_tests}</p>
                <p class="passed">Passed: {passed_tests}</p>
                <p class="failed">Failed: {failed_tests}</p>
                <p>Pass Rate: {(passed_tests/total_tests*100):.1f}%</p>
                <p>Average Duration: {avg_duration:.0f}ms</p>
                <p>Average Verification Time: {avg_verification_time:.0f}ms</p>
            </div>
            
            <h2>Test Results</h2>
            {df.to_html(index=False)}
        </body>
        </html>
        """
        
        # Save report
        report_path = f"reports/test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        with open(report_path, 'w') as f:
            f.write(html_report)
        
        # Also save as CSV
        csv_path = report_path.replace('.html', '.csv')
        df.to_csv(csv_path, index=False)
        
        print(f"📊 Test report generated: {report_path}")
        
        return report_path
    
    def generate_load_test_report(self, completed: int, failed: int, duration: int):
        """Generate load test specific report"""
        success_rate = (completed / (completed + failed)) * 100 if (completed + failed) > 0 else 0
        signups_per_minute = completed / duration
        
        report = f"""
        # Load Test Report
        
        Duration: {duration} minutes
        Total Signups Attempted: {completed + failed}
        Successful Signups: {completed}
        Failed Signups: {failed}
        Success Rate: {success_rate:.1f}%
        Signups per Minute: {signups_per_minute:.1f}
        
        ## Performance Metrics
        - Average signup time: {self.get_avg_signup_time()}ms
        - 95th percentile: {self.get_percentile_time(95)}ms
        - 99th percentile: {self.get_percentile_time(99)}ms
        """
        
        with open('reports/load_test_report.md', 'w') as f:
            f.write(report)
    
    def get_avg_signup_time(self) -> float:
        """Calculate average signup time"""
        times = [r.duration_ms for r in self.test_results if r.status == 'passed']
        return sum(times) / len(times) if times else 0
    
    def get_percentile_time(self, percentile: int) -> float:
        """Calculate percentile signup time"""
        times = sorted([r.duration_ms for r in self.test_results if r.status == 'passed'])
        if not times:
            return 0
        index = int(len(times) * percentile / 100)
        return times[min(index, len(times) - 1)]


async def main():
    # Initialize tester
    tester = SignupFlowTester(agentsim_api_key="YOUR_AGENTSIM_API_KEY")
    
    # Run single test
    result = await tester.test_basic_signup_flow('staging')
    print(f"Test result: {result.status}")
    
    # Run load test
    # await tester.run_load_test(concurrent_users=5, duration_minutes=10)
    
    # Generate report
    tester.generate_test_report()


if __name__ == "__main__":
    import random
    asyncio.run(main())