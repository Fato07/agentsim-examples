# WhatsApp Business Bot

Automate customer support with phone-verified WhatsApp Business accounts.

## Use Case

Businesses need to:
- Handle customer inquiries 24/7
- Send order updates automatically
- Broadcast promotions to customers
- Scale support without hiring
- Maintain personal touch at scale

WhatsApp blocks VoIP numbers with "Unsupported phone numbers, such as VoIP, landlines..."

## How It Works

```python
# 1. Create WhatsApp Business account
session = agentsim.provision(country="US")
await page.fill('input[name="phone_number"]', session.number)

# 2. Verify with real mobile number
otp = session.wait_for_otp(timeout=120)
await page.fill('input[name="verification_code"]', otp.code)

# 3. Account approved for:
# - Broadcast messaging
# - Auto-responders
# - Business API access
# - Higher message limits
```

## Features

- ✅ Creates verified WhatsApp Business accounts
- ✅ Auto-responds to common questions
- ✅ Tracks all conversations in SQLite
- ✅ Broadcasts messages to customer lists
- ✅ Generates support analytics
- ✅ Human handoff when needed
- ✅ Multi-language support ready

## Setup

1. Install dependencies:
```bash
pip install playwright agentsim qrcode pillow
playwright install chromium
```

2. Configure message templates in `message_templates.json`:
```json
{
  "greeting": "Welcome to {business_name}! How can we help?",
  "order_status": "Your order #{order_id} is {status}",
  "faq_shipping": "We ship worldwide. Delivery takes 3-5 days.",
  "appointment": "Book your appointment at: {booking_link}"
}
```

3. Run the bot:
```bash
python whatsapp_bot.py
```

## Auto-Response System

The bot responds to keywords automatically:

| Customer Says | Bot Responds |
|--------------|--------------|
| "order", "tracking" | Order status template |
| "hours", "open" | Business hours |
| "agent", "human" | Escalate to human |
| "price", "cost" | Pricing information |

## Conversation Tracking

All messages stored in SQLite:

```sql
-- conversations table
customer_phone, agent_phone, status, created_at

-- messages table  
conversation_id, sender, content, timestamp, read
```

## Broadcast Campaigns

Send promotions to customer segments:

```python
# Segment customers
vip_customers = get_customers_by_tag('vip')

# Send personalized broadcast
await bot.broadcast_message(
    vip_customers,
    "🌟 VIP Early Access: 30% off starts tomorrow!",
    media_path="promo_image.jpg"
)
```

## Analytics Dashboard

Track support metrics:
- Response time: Average 1.5 minutes
- Resolution rate: 75% automated
- Customer satisfaction: 4.8/5
- Peak hours: 2-4 PM EST

## Integration Examples

### With CRM
```python
# Sync with your CRM
customer = crm.get_customer(phone_number)
bot.personalize_response(customer.name, customer.history)
```

### With Order System
```python
# Auto-update order status
order = get_order(order_id)
bot.send_message(
    customer_phone,
    f"Your order #{order.id} has shipped! Track: {order.tracking_url}"
)
```

## Best Practices

1. **Response Time**: Reply within 2 minutes for best engagement
2. **Personalization**: Use customer names and order details
3. **Media Usage**: Images/videos increase engagement 3x
4. **Broadcast Timing**: 10 AM and 7 PM local time work best
5. **Compliance**: Include opt-out in broadcasts

## Scaling Strategy

### Multiple Numbers
```python
# Rotate between multiple verified numbers
accounts = bot.get_active_accounts()
for i, customer_batch in enumerate(customers):
    account = accounts[i % len(accounts)]
    await bot.send_with_account(account, customer_batch)
```

### Load Balancing
- Account 1: North America customers
- Account 2: Europe customers  
- Account 3: Asia customers

## Legal Compliance

- Get explicit opt-in before messaging
- Honor opt-out requests immediately
- Follow WhatsApp Business Policy
- Store messages securely (GDPR)
- No promotional messages to non-customers

## Common Issues

**"QR Code expired"**: WhatsApp Web sessions expire. Re-scan QR code.

**"Number already registered"**: Each number can only have one WhatsApp account.

**"Message not delivered"**: Customer may have blocked business accounts.