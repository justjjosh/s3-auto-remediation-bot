# 🤖 S3 Auto-Remediation Security Bot

**Author:** Raji Olatubosun Joshua  
**Project Type:** DevSecOps Automation  
**Status:** Production Ready ✅

![AWS](https://img.shields.io/badge/AWS-%23FF9900.svg?style=for-the-badge&logo=amazon-aws&logoColor=white)
![Python](https://img.shields.io/badge/python-3670A0?style=for-the-badge&logo=python&logoColor=ffdd54)
![Security](https://img.shields.io/badge/Security-Critical-red?style=for-the-badge)

---

## 📖 Overview

An **event-driven security automation bot** that automatically detects and remediates S3 buckets with public access enabled. When someone accidentally creates an S3 bucket with public access, this Lambda function:

1. **Detects** the security vulnerability in real-time via EventBridge
2. **Remediates** by automatically blocking public access
3. **Notifies** the security team via SNS email

This demonstrates **reactive security infrastructure** - going beyond monitoring to automatic threat mitigation.

---

## 🏗️ Architecture

```
┌─────────────────────┐
│  Developer Creates  │
│   Public S3 Bucket  │ ⚠️ Security Risk!
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│   AWS CloudTrail    │ Records API call
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  Amazon EventBridge │ Triggers on CreateBucket event
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│   AWS Lambda        │
│ (Python + boto3)    │ ✅ Runs check_public_access()
│                     │ ✅ Runs block_public_access()
└──────────┬──────────┘
           │
           ├────────────────────┐
           ▼                    ▼
┌─────────────────┐   ┌──────────────────┐
│  S3 Bucket      │   │   Amazon SNS     │
│  NOW SECURED 🔒 │   │  Email Alert 📧  │
└─────────────────┘   └──────────────────┘
```

---

## 🚀 Features

- ✅ **Real-Time Detection** - EventBridge captures S3 CreateBucket API calls instantly
- ✅ **Automatic Remediation** - Blocks public access without manual intervention
- ✅ **SNS Notifications** - Sends detailed email alerts to security team
- ✅ **Comprehensive Logging** - CloudWatch Logs for audit trail
- ✅ **Unit Tested** - 5 test cases with mocked AWS services
- ✅ **Production Ready** - Proper error handling and IAM permissions

---

## 📂 Project Structure

```
auto_remediation_bot/
├── lambda_function/
│   ├── remediation_handler.py    # Main Lambda function
│   ├── requirements.txt           # Python dependencies
│   └── __init__.py
├── tests/
│   ├── test_remediation.py       # Unit tests
│   └── __init__.py
├── infrastructure/
│   ├── lambda_policy.json        # IAM policy for Lambda
│   └── eventbridge_rule.json     # EventBridge event pattern
├── deploy.sh                      # Automated deployment script
├── README.md                      # You are here!
└── requirements.txt               # Dev dependencies
```

---

## 🛠️ Technology Stack

| Component        | Technology           | Purpose                       |
| ---------------- | -------------------- | ----------------------------- |
| **Compute**      | AWS Lambda           | Serverless function execution |
| **Language**     | Python 3.11          | Lambda runtime                |
| **SDK**          | boto3                | AWS API interactions          |
| **Event Bus**    | Amazon EventBridge   | Event-driven trigger          |
| **Monitoring**   | CloudWatch Logs      | Logging and debugging         |
| **Notification** | Amazon SNS           | Email alerts                  |
| **Security**     | IAM Roles & Policies | Least privilege access        |
| **Testing**      | unittest + mocks     | Unit testing                  |

---

## 🧪 Testing

### Run Unit Tests

```bash
# From project root
python3 -m unittest discover tests -v
```

### Test Output

```
🧪 Running Auto-Remediation Bot Tests...

test_block_public_access ... ✅ Test 5 PASSED: Block public access called correctly
ok
test_check_public_access_insecure_bucket ... ✅ Test 2 PASSED: Insecure bucket correctly identified
ok
test_check_public_access_no_config ... ✅ Test 3 PASSED: New bucket without config needs remediation
ok
test_check_public_access_secure_bucket ... ✅ Test 1 PASSED: Secure bucket correctly identified
ok
test_lambda_handler_remediates_public_bucket ... ✅ Test 4 PASSED: Full remediation flow works!
ok

----------------------------------------------------------------------
Ran 5 tests in 0.004s

OK
```

---

## 📦 Deployment

### Prerequisites

1. **AWS Account** with appropriate permissions
2. **AWS CLI** installed and configured
3. **Python 3.11+** installed locally
4. **SNS Topic** created for alerts

### Step 1: Create SNS Topic

```bash
# Create SNS topic
aws sns create-topic \
  --name security-alerts \
  --region eu-north-1

# Subscribe your email
aws sns subscribe \
  --topic-arn arn:aws:sns:eu-north-1:YOUR_ACCOUNT_ID:security-alerts \
  --protocol email \
  --notification-endpoint your-email@example.com \
  --region eu-north-1

# Confirm subscription via email
```

### Step 2: Update Configuration

Edit `lambda_function/remediation_handler.py` and replace:

```python
SNS_TOPIC_ARN = "arn:aws:sns:eu-north-1:YOUR_ACCOUNT_ID:security-alerts"
```

### Step 3: Package Lambda Function

```bash
cd lambda_function
zip -r ../lambda_function.zip .
cd ..
```

### Step 4: Create IAM Role

```bash
# Create execution role
aws iam create-role \
  --role-name AutoRemediationBotRole \
  --assume-role-policy-document '{
    "Version": "2012-10-17",
    "Statement": [{
      "Effect": "Allow",
      "Principal": {"Service": "lambda.amazonaws.com"},
      "Action": "sts:AssumeRole"
    }]
  }'

# Attach policy
aws iam put-role-policy \
  --role-name AutoRemediationBotRole \
  --policy-name AutoRemediationPolicy \
  --policy-document file://infrastructure/lambda_policy.json

# Wait for IAM role propagation (important!)
sleep 10
```

### Step 5: Create Lambda Function

```bash
aws lambda create-function \
  --function-name S3AutoRemediationBot \
  --runtime python3.11 \
  --role arn:aws:iam::YOUR_ACCOUNT_ID:role/AutoRemediationBotRole \
  --handler remediation_handler.lambda_handler \
  --zip-file fileb://lambda_function.zip \
  --timeout 60 \
  --memory-size 256 \
  --region eu-north-1 \
  --description "Automatically blocks public access on S3 buckets"
```

### Step 6: Create EventBridge Rule

```bash
# Create rule
aws events put-rule \
  --name S3CreateBucketRule \
  --event-pattern file://infrastructure/eventbridge_rule.json \
  --state ENABLED \
  --description "Trigger Lambda on S3 CreateBucket events" \
  --region eu-north-1

# Add Lambda permission
aws lambda add-permission \
  --function-name S3AutoRemediationBot \
  --statement-id EventBridgeInvoke \
  --action lambda:InvokeFunction \
  --principal events.amazonaws.com \
  --source-arn arn:aws:events:eu-north-1:YOUR_ACCOUNT_ID:rule/S3CreateBucketRule \
  --region eu-north-1

# Set Lambda as target
aws events put-targets \
  --rule S3CreateBucketRule \
  --targets "Id"="1","Arn"="arn:aws:lambda:eu-north-1:YOUR_ACCOUNT_ID:function:S3AutoRemediationBot" \
  --region eu-north-1
```

### Step 7: Enable CloudTrail (Required for EventBridge)

EventBridge needs CloudTrail to capture S3 API calls:

```bash
# Create S3 bucket for CloudTrail logs
aws s3 mb s3://cloudtrail-logs-YOUR_ACCOUNT_ID --region eu-north-1

# Create CloudTrail
aws cloudtrail create-trail \
  --name s3-api-trail \
  --s3-bucket-name cloudtrail-logs-YOUR_ACCOUNT_ID \
  --region eu-north-1

# Start logging
aws cloudtrail start-logging --name s3-api-trail
```

---

## 🧪 End-to-End Testing

### Test the Bot

```bash
# Create a test bucket (this will trigger the bot!)
aws s3api create-bucket \
  --bucket test-auto-remediation-$(date +%s) \
  --region eu-north-1 \
  --create-bucket-configuration LocationConstraint=eu-north-1
```

### Verify Remediation

```bash
# Check CloudWatch Logs
aws logs tail /aws/lambda/S3AutoRemediationBot --follow --region eu-north-1

# Check if public access was blocked
aws s3api get-public-access-block \
  --bucket YOUR_BUCKET_NAME \
  --region eu-north-1
```

**Expected Output:**

```json
{
  "PublicAccessBlockConfiguration": {
    "BlockPublicAcls": true,
    "IgnorePublicAcls": true,
    "BlockPublicPolicy": true,
    "RestrictPublicBuckets": true
  }
}
```

### Check Your Email

You should receive an SNS email:

```
🔒 AUTO-REMEDIATION ALERT 🔒

Bucket: test-auto-remediation-1702650000
Action Taken: Public access has been BLOCKED
Time: Event received and processed

This bucket was created without proper public access restrictions.
The Auto-Remediation Bot has automatically secured it.

No further action required.
```

---

## 🐛 Troubleshooting

### Lambda Not Triggering?

1. **Check CloudTrail is enabled** - EventBridge relies on CloudTrail

   ```bash
   aws cloudtrail get-trail-status --name s3-api-trail
   ```

2. **Verify EventBridge rule** - Ensure it's ENABLED

   ```bash
   aws events describe-rule --name S3CreateBucketRule
   ```

3. **Check Lambda permissions** - EventBridge needs invoke permission
   ```bash
   aws lambda get-policy --function-name S3AutoRemediationBot
   ```

### IAM Role Issues?

**Error:** `The role defined for the function cannot be assumed by Lambda`

**Solution:** Wait 10-15 seconds after creating the IAM role before creating the Lambda function (AWS eventual consistency).

### SNS Not Sending Emails?

1. **Confirm subscription** - Check your email for confirmation link
2. **Check SNS topic ARN** - Must match in Lambda code
3. **Verify IAM permissions** - Lambda needs `sns:Publish`

---

## 🔒 Security Best Practices

- ✅ **Least Privilege IAM** - Lambda only has permissions it needs
- ✅ **Encrypted Logs** - CloudWatch Logs encrypted at rest
- ✅ **No Hardcoded Secrets** - Uses environment variables for config
- ✅ **Audit Trail** - All actions logged to CloudWatch
- ✅ **Error Handling** - Graceful failure with detailed error messages

---

## 📊 Cost Estimation

| Service         | Free Tier          | Expected Cost                 |
| --------------- | ------------------ | ----------------------------- |
| Lambda          | 1M requests/month  | ~$0.00 (well under free tier) |
| CloudWatch Logs | 5GB storage        | ~$0.50/month                  |
| SNS             | 1,000 emails/month | ~$0.00 (free tier)            |
| EventBridge     | 14M events/month   | ~$0.00 (free tier)            |
| **Total**       |                    | **< $1/month**                |

---

## 🎓 What I Learned

1. **Event-Driven Architecture** - Building reactive systems with EventBridge
2. **Infrastructure as Code** - JSON policy documents and event patterns
3. **Security Automation** - Moving from detection to remediation
4. **AWS Integration** - Connecting Lambda, S3, SNS, EventBridge, CloudTrail
5. **Python Testing** - Unit testing with mocks for AWS services
6. **DevSecOps Mindset** - Automating security controls

---

## 🚀 Future Enhancements

- [ ] **Slack/Teams Integration** - Send alerts to chat platforms
- [ ] **DynamoDB Logging** - Store remediation history
- [ ] **Multi-Region Support** - Deploy to all AWS regions
- [ ] **Terraform/CloudFormation** - IaC deployment templates
- [ ] **Metrics Dashboard** - Visualize remediation stats
- [ ] **Custom SNS Formatting** - HTML email templates
- [ ] **S3 Bucket Tagging** - Tag remediated buckets for tracking

---

## 📝 License

This project is created for educational and portfolio purposes.

---

## 🤝 Connect

**Raji Olatubosun Joshua**  
Building the future of DevSecOps.

---

## 🙏 Acknowledgments

- AWS Documentation for boto3 and Lambda best practices
- DevSecOps community for security automation patterns
- The principle of "shift left" - fixing issues before they become problems

---

**⭐ If this helped you learn DevSecOps, star this repo!**
