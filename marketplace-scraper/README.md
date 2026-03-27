# Marketplace Scraper

Extract valuable data from phone-gated marketplaces at scale.

## Use Case

Data analysts and businesses need to:
- Monitor competitor pricing across marketplaces
- Track product availability and demand
- Identify arbitrage opportunities
- Analyze market trends
- Build price comparison tools
- Extract seller contact information

Many marketplaces require phone verification to prevent scraping.

## How It Works

```python
# 1. Create verified marketplace account
session = agentsim.provision(country="US")
await page.fill('input[type="tel"]', session.number)

# 2. Receive marketplace verification
otp = session.wait_for_otp(timeout=120)
await page.fill('input[name="code"]', otp.code)

# 3. Access restricted data:
# - Full seller details
# - Contact information
# - Historical pricing
# - Private listings
```

## Features

- ✅ Creates phone-verified accounts
- ✅ Rotates between multiple identities
- ✅ Proxy support for scaling
- ✅ Deduplication with Redis
- ✅ Price drop monitoring
- ✅ Exports to CSV/Excel/JSON
- ✅ Rate limiting protection

## Supported Marketplaces

- Facebook Marketplace
- Mercari
- OfferUp
- Depop
- Poshmark
- Craigslist (phone-verified posts)

## Setup

1. Install dependencies:
```bash
pip install playwright agentsim pandas redis fake-useragent
playwright install chromium

# Start Redis (for deduplication)
redis-server
```

2. Configure marketplaces in the script:
```python
marketplace_configs = {
    "your_marketplace": {
        "base_url": "https://marketplace.com",
        "selectors": {
            "price": ".price-class",
            "title": ".title-class"
        }
    }
}
```

3. Run the scraper:
```bash
python marketplace_scraper.py
```

## Data Extraction

### Basic Listing Data
```json
{
  "title": "MacBook Pro 2021",
  "price": "$1,200",
  "condition": "Like New",
  "location": "San Francisco, CA",
  "seller": "john_seller",
  "images": ["url1.jpg", "url2.jpg"],
  "url": "https://marketplace.com/item/12345"
}
```

### Seller Intelligence
```json
{
  "name": "John's Electronics",
  "rating": 4.8,
  "reviews": 127,
  "member_since": "2019",
  "response_time": "< 1 hour",
  "listings_count": 45
}
```

## Price Monitoring

Set up automated price tracking:

```python
# Monitor specific searches
saved_searches = [
    {
        'query': 'PS5',
        'filters': {'price_max': 600},
        'alert_threshold': 10  # Alert on 10% drop
    }
]

# Runs continuously
await scraper.monitor_price_drops('mercari', saved_searches)
```

Alerts sent when prices drop:
```
🚨 Price Drop Alert!
Item: PlayStation 5 Console
Old Price: $599.99
New Price: $499.99
Drop: 16.7%
```

## Scaling Strategy

### Account Rotation
```python
accounts = scraper.get_verified_accounts()
for i, batch in enumerate(search_batches):
    account = accounts[i % len(accounts)]
    await scraper.scrape_with_account(account, batch)
```

### Proxy Rotation
- Residential proxies for authenticity
- Rotate every 50-100 requests
- Geographic distribution

### Rate Limiting
- 2-5 second delays between requests
- Respect robots.txt
- Monitor for captchas

## Data Export Options

```python
# CSV for spreadsheets
scraper.export_data(listings, format='csv')

# Excel with multiple sheets
scraper.export_to_excel({
    'Electronics': electronics_data,
    'Furniture': furniture_data
})

# JSON for APIs
scraper.export_data(listings, format='json')
```

## Analytics & Insights

Generate market reports:
- Average prices by category
- Price trends over time
- Seller concentration
- Geographic pricing differences
- Condition vs price correlation

## Best Practices

1. **Respect Privacy**: Don't extract personal information
2. **Rate Limits**: Stay under marketplace thresholds
3. **Data Quality**: Validate and clean scraped data
4. **Legal Compliance**: Check marketplace ToS
5. **Ethical Use**: Use data responsibly

## Common Patterns

**Arbitrage Detection**:
```python
# Find items priced below market
market_average = scraper.get_category_average('iphone 13')
deals = [l for l in listings if parse_price(l['price']) < market_average * 0.7]
```

**Seller Analysis**:
```python
# Identify power sellers
top_sellers = scraper.analyze_sellers()
for seller in top_sellers:
    print(f"{seller['name']}: {seller['listings_count']} items")
```

## Troubleshooting

**"Too many requests"**: Slow down scraping rate, add proxies

**"Account suspended"**: Rotate accounts, appear more human

**"Captcha required"**: Reduce automation, solve manually

## Legal Notice

- Respect marketplace Terms of Service
- Don't use for price manipulation
- Follow data protection laws
- Only scrape public information