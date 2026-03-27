# QA Signup Flow Tester

Test your signup flows with real phone verification at scale.

## Use Case

QA teams and developers need to:
- Test signup flows with real phone numbers
- Verify SMS delivery actually works
- Load test verification systems
- Test across different regions
- Catch verification edge cases
- Generate test reports

Most phone verification can't be tested with fake numbers.

## How It Works

```python
# 1. Provision real test number
session = agentsim.provision(country="US")
await page.fill('input[type="tel"]', session.number)

# 2. Receive actual SMS
otp = session.wait_for_otp(timeout=120)
await page.fill('input[name="code"]', otp.code)

# 3. Verify signup completes
# Real number = real test
# No mocking needed
```

## Features

- ✅ Tests with real phone numbers
- ✅ Parallel test execution
- ✅ Load testing capabilities
- ✅ Video recording of tests
- ✅ Detailed test reports
- ✅ Multiple region testing
- ✅ Retry logic for flaky SMS

## Setup

1. Install dependencies:
```bash
pip install playwright agentsim pytest allure-pytest pyyaml pandas
playwright install chromium
```

2. Configure your app in `test_config.yaml`:
```yaml
base_url: https://staging.yourapp.com
signup_path: /signup
test_environments:
  - staging
  - production
phone_verification:
  enabled: true
  timeout_seconds: 120
  retry_attempts: 3
load_test:
  concurrent_users: 10
  duration_minutes: 30
```

3. Run tests:
```bash
# Single test
python signup_tester.py

# Full test suite
pytest test_signup.py --alluredir=./allure-results

# Load test
python signup_tester.py --load-test
```

## Test Scenarios

### Basic Signup Test
```python
@pytest.mark.signup
async def test_basic_signup():
    tester = SignupFlowTester()
    result = await tester.test_basic_signup_flow()
    assert result.status == 'passed'
    assert result.verification_time_ms < 30000  # Under 30 seconds
```

### Region-Specific Testing
```python
@pytest.mark.parametrize("country", ["US", "GB", "CA", "AU"])
async def test_signup_by_region(country):
    # Test with numbers from different countries
    session = agentsim.provision(country=country)
    # Verify regional phone formats work
```

### Edge Case Testing
```python
# Test verification retry
async def test_verification_retry():
    # Simulate user requesting code multiple times
    
# Test expired codes
async def test_expired_verification_code():
    # Wait > 5 minutes before entering code
    
# Test invalid format
async def test_invalid_phone_format():
    # Enter number with wrong country code
```

## Load Testing

Run concurrent signup tests:

```python
# 10 users signing up simultaneously for 30 minutes
await tester.run_load_test(
    concurrent_users=10,
    duration_minutes=30
)
```

Results show:
- Signups per minute
- Success rate under load
- SMS delivery times
- System bottlenecks

## Test Reports

### HTML Report
Generated after each test run:
- Summary statistics
- Individual test results
- Screenshots of failures
- Performance metrics

### Metrics Tracked
- Total test duration
- Phone provisioning time
- SMS delivery time
- Verification success rate
- Error types and frequency

## CI/CD Integration

### GitHub Actions
```yaml
- name: Run Signup Tests
  run: |
    python signup_tester.py
    
- name: Upload Test Report
  uses: actions/upload-artifact@v2
  with:
    name: test-report
    path: reports/
```

### Jenkins
```groovy
stage('Signup Flow Tests') {
    steps {
        sh 'python signup_tester.py'
    }
    post {
        always {
            publishHTML([
                reportDir: 'reports',
                reportFiles: 'test_report*.html'
            ])
        }
    }
}
```

## Best Practices

1. **Test Data Cleanup**: Delete test accounts after runs
2. **Rate Limiting**: Space out tests to avoid SMS limits
3. **Region Variety**: Test numbers from multiple countries
4. **Error Scenarios**: Test failed verifications too
5. **Monitoring**: Track SMS delivery rates

## Common Test Failures

**"SMS not received"**: Check if number format matches region

**"Code expired"**: Reduce wait time or increase timeout

**"Too many attempts"**: Add delays between tests

**"Number already used"**: Each test needs fresh number

## Advanced Testing

### A/B Test Verification Flows
```python
# Test different verification UX
await test_single_step_verification()  # Phone + code on one page
await test_multi_step_verification()  # Separate pages
```

### Security Testing
```python
# Test rate limiting
for i in range(10):
    await request_verification_code()
# Should block after X attempts

# Test code reuse
code = get_verification_code()
await use_code_twice(code)  # Should fail
```

## Cost Optimization

- Run smoke tests frequently (5-10/day)
- Run full suite nightly
- Load tests weekly
- Use test results to find optimal verification timeout
- Release numbers immediately after use