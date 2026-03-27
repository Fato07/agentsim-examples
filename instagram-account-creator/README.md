# Instagram Account Creator

Create and manage Instagram accounts at scale for social media agencies.

## Use Case

Social media agencies need to create multiple Instagram accounts for:
- Client brand management
- Influencer campaigns
- A/B testing strategies
- Regional marketing

Instagram blocks VoIP numbers with "Please use a valid mobile number" error.

## How It Works

```python
# 1. Provision real mobile number
session = agentsim.provision(country="US")

# 2. Fill signup form with the number
await page.fill('input[name="phoneNumber"]', session.number)

# 3. Receive and enter verification code
otp = session.wait_for_otp()
await page.fill('input[name="confirmationCode"]', otp.code)

# 4. Account created successfully!
```

## Features

- ✅ Bypasses "suspicious activity" detection
- ✅ Handles SMS verification automatically
- ✅ Saves account credentials to CSV
- ✅ Rate limiting to avoid detection
- ✅ Mobile user-agent simulation
- ✅ Error handling and retry logic

## Setup

1. Install dependencies:
```bash
pip install playwright agentsim pandas
playwright install chromium
```

2. Set your API key:
```bash
export AGENTSIM_API_KEY="your_key_here"
```

3. Run the script:
```bash
python create_account.py
```

## Configuration

Edit `create_account.py` to customize:
- Account naming patterns
- Profile information
- Rate limiting delays
- Headless/headed mode

## Output

Accounts are saved to `instagram_accounts.csv`:
```csv
username,password,full_name,email,phone,created_at,status
mybrand2024,SecurePass123!,My Brand Official,contact@mybrand.com,+14155551234,2024-03-27T10:30:00,active
```

## Best Practices

1. **Rate Limiting**: Wait 5-10 minutes between account creations
2. **Proxy Rotation**: Use residential proxies for different accounts
3. **Profile Completion**: Add profile pics and bio after creation
4. **Warm-up Period**: Let accounts age before heavy activity

## Legal Notice

This tool is for legitimate business use only. Ensure compliance with Instagram's Terms of Service and local regulations. Using this for spam, fraud, or unauthorized purposes is prohibited.