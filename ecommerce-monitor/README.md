# E-commerce Price Monitor

Monitor competitor prices on phone-gated wholesale sites and Shopify stores.

## Use Case

E-commerce businesses need to:
- Track competitor pricing in real-time
- Access wholesale portals that require verification
- Monitor private/member-only pricing
- Get alerts on significant price changes
- Generate competitive intelligence reports

Many wholesale sites require phone verification to prevent automated access.

## How It Works

```python
# 1. Create verified wholesale account
session = agentsim.provision(country="US")
await page.fill('input[name="phone"]', session.number)

# 2. Receive business verification code  
otp = session.wait_for_otp(timeout=120)
await page.fill('input[name="verification_code"]', otp.code)

# 3. Access wholesale pricing tiers
# Now you can monitor:
# - Bulk pricing
# - Member-only deals
# - Inventory levels
# - Competitor costs
```

## Features

- ✅ Creates accounts on wholesale portals
- ✅ Bypasses phone verification gates
- ✅ Monitors unlimited products
- ✅ Takes screenshots of prices
- ✅ Tracks price history in SQLite
- ✅ Sends alerts on price changes >5%
- ✅ Generates competitive reports

## Setup

1. Install dependencies:
```bash
pip install playwright agentsim sqlite3
playwright install chromium
```

2. Configure monitored sites in `monitored_sites.json`:
```json
{
  "shopify_stores": [
    {
      "name": "Competitor Store",
      "url": "https://competitor.myshopify.com",
      "requires_account": true
    }
  ],
  "wholesale_portals": [
    {
      "name": "Industry Wholesale",
      "url": "https://wholesale.example.com",
      "requires_phone_verification": true
    }
  ]
}
```

3. Run the monitor:
```bash
python price_monitor.py
```

## Database Schema

Price history is stored in SQLite:

**accounts** - Stores created accounts
```sql
site_name, email, password, phone, account_type, status
```

**price_history** - Tracks all price points
```sql
site_name, product_id, price, currency, availability, timestamp
```

**price_alerts** - Triggered alerts
```sql
product_id, old_price, new_price, change_percent, timestamp
```

## Monitoring Strategy

### Continuous Monitoring
```python
# Run every hour via cron
while True:
    for site in monitored_sites:
        await monitor.monitor_prices(site, products)
    await asyncio.sleep(3600)  # 1 hour
```

### Stealth Techniques
- Randomized delays between requests
- Rotating user agents
- Screenshot evidence of prices
- Multiple account rotation

## Alert Configuration

```python
# Price drop alerts
if change_percent < -10:
    send_alert("Major price drop detected!")

# Out of stock alerts  
if availability == "out_of_stock":
    send_alert("Competitor out of stock!")

# New product alerts
if product_not_in_database:
    send_alert("New product detected!")
```

## Reports Generated

Daily competitive intelligence report:
```markdown
# Competitive Price Report
Generated: 2024-03-27 14:30:00

## Premium Widget (Competitor Store)
- Current: $49.99
- Average (30 days): $52.99
- Range: $45.99 - $59.99
- Trend: ↓ Decreasing

## Smart Gadget Pro (Wholesale Hub)  
- Current: $125.00 (bulk 50+)
- Average (30 days): $130.00
- Range: $120.00 - $135.00
- Trend: → Stable
```

## Best Practices

1. **Respect robots.txt** - Check site policies
2. **Rate limiting** - Don't overwhelm servers
3. **Data accuracy** - Verify prices with screenshots
4. **Account rotation** - Use multiple accounts
5. **Legal compliance** - Only public pricing data

## Common Issues

**"Business verification required"**: Some sites require tax ID. Use valid format: XX-XXXXXXX

**"Wholesale account pending"**: Manual approval needed. Check email for approval.

**Dynamic pricing**: Prices may vary by location/account. Use consistent monitoring.