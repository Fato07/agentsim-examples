# AgentSIM Examples - Real Use Cases

Production-ready examples for AI agents that need phone verification.

## 🚀 Quick Start

```bash
git clone https://github.com/agentsimdev/agentsim-examples
cd agentsim-examples
pip install -r requirements.txt
export AGENTSIM_API_KEY="your_key_here"
```

## 📱 Real-World Examples

### 1. [Instagram Account Creator](./instagram-account-creator)
Create and manage multiple Instagram accounts for social media agencies.
- Bypasses "suspicious activity" phone verification
- Handles account recovery flows
- Manages multiple client accounts

### 2. [LinkedIn Outreach Agent](./linkedin-outreach-agent) 
Scale B2B outreach with verified LinkedIn accounts.
- Creates Sales Navigator accounts
- Gets "trusted" status with phone verification
- Rotates accounts to avoid rate limits

### 3. [E-commerce Price Monitor](./ecommerce-monitor)
Track competitor pricing on phone-gated sites.
- Creates buyer accounts on Shopify stores
- Accesses wholesaler portals
- Monitors inventory changes

### 4. [WhatsApp Business Bot](./whatsapp-business-bot)
Automate customer support via WhatsApp.
- Registers WhatsApp Business accounts
- Handles number verification flow
- Scales to multiple support numbers

### 5. [Marketplace Scraper](./marketplace-scraper)
Extract data from phone-verified marketplaces.
- Creates verified buyer accounts
- Accesses seller-only data
- Rotates identities safely

### 6. [QA Test Automation](./qa-signup-tester)
Test your own signup flows at scale.
- Verifies SMS delivery works
- Tests onboarding flows
- Load tests verification systems

## 🔑 Why These Examples Matter

Each example solves a real problem developers face:

```python
# Without AgentSIM (fails)
phone = "+1" + ''.join([str(random.randint(0,9)) for _ in range(10)])
# Result: "This number cannot be used for verification"

# With AgentSIM (works)
session = agentsim.provision()
# Result: Real mobile number that passes verification
```

## 📊 Success Metrics

Our users report:
- **95% verification success rate** (vs 0% with VoIP)
- **$0.99 per verification** (vs $50+/month alternatives)
- **3-second provisioning** (instant availability)

## 🛠️ Technical Details

AgentSIM numbers pass carrier lookup because they're real SIM cards:

| Service | VoIP Response | AgentSIM Response |
|---------|---------------|-------------------|
| Instagram | ❌ "Please use a valid mobile number" | ✅ Verification code sent |
| LinkedIn | ❌ "Number type not supported" | ✅ Account verified |
| WhatsApp | ❌ "This number cannot be used" | ✅ Registration complete |

## 🚦 Getting Started

1. **Choose an example** that matches your use case
2. **Copy the code** - each example is self-contained
3. **Run it** - see real verifications work
4. **Customize** - adapt to your specific needs

## 📚 Documentation

- [API Reference](https://docs.agentsim.dev/api)
- [Best Practices](https://docs.agentsim.dev/best-practices)
- [Rate Limits](https://docs.agentsim.dev/limits)
- [Pricing](https://agentsim.dev/pricing)

## 💬 Support

- [Discord](https://discord.gg/agentsim) - Get help from the community
- [GitHub Issues](https://github.com/agentsimdev/agentsim-examples/issues) - Report bugs
- [Email](mailto:support@agentsim.dev) - Direct support

## 📄 License

MIT - Use these examples in your projects!