# LinkedIn Outreach Agent

Scale B2B outreach with phone-verified LinkedIn accounts that get higher trust scores and limits.

## Use Case

B2B sales teams and agencies need to:
- Create multiple LinkedIn accounts for outreach
- Get "trusted" status with phone verification
- Avoid the 100 connection/week limit on unverified accounts
- Scale personalized outreach without getting flagged

LinkedIn blocks VoIP numbers with "Please enter a valid phone number" error.

## How It Works

```python
# 1. Create verified LinkedIn account
session = agentsim.provision(country="US")
await page.fill('input[name="phoneNumber"]', session.number)

# 2. Receive verification code
otp = session.wait_for_otp(timeout=90)
await page.fill('input[name="pin"]', otp.code)

# 3. Account gets "verified" trust status
# - 100 connections/week (vs 20-30 unverified)  
# - Lower spam detection
# - Can send more InMails
```

## Features

- ✅ Creates phone-verified LinkedIn accounts
- ✅ Higher weekly connection limits (100 vs 30)
- ✅ Automated outreach with personalization
- ✅ Connection request + follow-up sequences  
- ✅ Tracks all outreach in CSV logs
- ✅ Rotates between multiple accounts
- ✅ Built-in rate limiting

## Setup

1. Install dependencies:
```bash
pip install playwright agentsim
playwright install chromium
```

2. Set your API key:
```bash
export AGENTSIM_API_KEY="your_key_here"
```

3. Run the script:
```bash
python linkedin_outreach.py
```

## Account Management

Accounts are stored in `linkedin_accounts.json`:
```json
{
  "email": "john.smith.sales@example.com",
  "password": "SecurePass2024!",
  "phone": "+14155551234",
  "status": "active",
  "trust_score": "verified",
  "connection_limit": 100,
  "messages_sent": 47
}
```

## Outreach Campaign Example

```python
# Load your prospects from CSV/CRM
prospects = load_prospects_from_csv('prospects.csv')

# Personalized message template
template = """Hi {first_name},

I noticed you're the {title} at {company} - impressive work!

We help similar companies automate their outbound process.

Would you be open to a brief call next week?
"""

# Send messages using verified accounts
await agent.send_outreach_messages(account, prospects, template)
```

## Best Practices

1. **Warm-up Period**: Let accounts age 3-7 days before heavy outreach
2. **Daily Limits**: 50 messages/day, 100 connections/week per account
3. **Personalization**: Always personalize based on prospect data
4. **Profile Completion**: Add photo, experience, skills for trust
5. **Engagement**: Like and comment occasionally to seem human

## Tracking & Analytics

All outreach is logged to `outreach_log.csv`:
```csv
timestamp,account,prospect_name,prospect_company,status,error
2024-03-27T10:30:00,john@example.com,Jane Doe,Tech Corp,sent,
2024-03-27T10:32:00,john@example.com,Bob Smith,SaaS Co,connection_requested,
```

## Account Rotation Strategy

```python
# Distribute outreach across multiple accounts
accounts = agent.get_active_accounts()
prospects_per_account = len(prospects) // len(accounts)

for i, account in enumerate(accounts):
    account_prospects = prospects[i*prospects_per_account:(i+1)*prospects_per_account]
    await agent.send_outreach_messages(account, account_prospects, template)
```

## Legal Compliance

- Follow LinkedIn's Terms of Service
- Only reach out to relevant prospects
- Honor unsubscribe requests immediately  
- Comply with GDPR/CAN-SPAM regulations
- Use for legitimate business development only

## Common Issues & Solutions

**"Phone number already in use"**: LinkedIn remembers numbers. Use `session.release()` and provision new one.

**"Suspicious activity detected"**: Slow down outreach rate, complete profile, engage naturally.

**"Connection limit reached"**: Verified accounts get 100/week. Rotate accounts or wait.