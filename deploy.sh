#!/bin/bash

# S3 Auto-Remediation Bot Deployment Script
# Author: Raji Olatubosun Joshua

set -e  # Exit on error

echo "🚀 S3 Auto-Remediation Bot Deployment Script"
echo "=============================================="
echo ""

# Configuration
AWS_REGION="eu-north-1"
FUNCTION_NAME="S3AutoRemediationBot"
ROLE_NAME="AutoRemediationBotRole"
SNS_TOPIC_NAME="security-alerts"

# Get AWS Account ID
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo "📋 AWS Account ID: $ACCOUNT_ID"
echo ""

# Step 1: Create SNS Topic
echo "📧 Step 1: Creating SNS Topic..."
SNS_ARN=$(aws sns create-topic \
  --name $SNS_TOPIC_NAME \
  --region $AWS_REGION \
  --query TopicArn \
  --output text 2>/dev/null || echo "")

if [ -z "$SNS_ARN" ]; then
  # Topic already exists, get ARN
  SNS_ARN="arn:aws:sns:$AWS_REGION:$ACCOUNT_ID:$SNS_TOPIC_NAME"
  echo "   ℹ️  Topic already exists: $SNS_ARN"
else
  echo "   ✅ Created: $SNS_ARN"
fi
echo ""

# Step 2: Subscribe email
echo "📬 Step 2: SNS Email Subscription"
read -p "   Enter your email address: " EMAIL
aws sns subscribe \
  --topic-arn $SNS_ARN \
  --protocol email \
  --notification-endpoint $EMAIL \
  --region $AWS_REGION > /dev/null
echo "   ✅ Subscription request sent. Check your email to confirm!"
echo ""

# Step 3: Update Lambda code with SNS ARN
echo "🔧 Step 3: Updating Lambda code with SNS ARN..."
sed -i.bak "s|SNS_TOPIC_ARN = \".*\"|SNS_TOPIC_ARN = \"$SNS_ARN\"|" lambda_function/remediation_handler.py
echo "   ✅ Updated remediation_handler.py"
echo ""

# Step 4: Package Lambda
echo "📦 Step 4: Packaging Lambda function..."
cd lambda_function
zip -r ../lambda_function.zip . > /dev/null
cd ..
echo "   ✅ Created lambda_function.zip"
echo ""

# Step 5: Create IAM Role
echo "🔐 Step 5: Creating IAM Role..."
ROLE_ARN=$(aws iam create-role \
  --role-name $ROLE_NAME \
  --assume-role-policy-document '{
    "Version": "2012-10-17",
    "Statement": [{
      "Effect": "Allow",
      "Principal": {"Service": "lambda.amazonaws.com"},
      "Action": "sts:AssumeRole"
    }]
  }' \
  --query Role.Arn \
  --output text 2>/dev/null || echo "")

if [ -z "$ROLE_ARN" ]; then
  ROLE_ARN="arn:aws:iam::$ACCOUNT_ID:role/$ROLE_NAME"
  echo "   ℹ️  Role already exists: $ROLE_ARN"
else
  echo "   ✅ Created: $ROLE_ARN"
fi
echo ""

# Step 6: Attach policy
echo "📜 Step 6: Attaching IAM policy..."
# Update policy with correct SNS ARN
sed "s|arn:aws:sns:eu-north-1:146813842759:security-alerts|$SNS_ARN|" infrastructure/lambda_policy.json > /tmp/lambda_policy.json
aws iam put-role-policy \
  --role-name $ROLE_NAME \
  --policy-name AutoRemediationPolicy \
  --policy-document file:///tmp/lambda_policy.json
echo "   ✅ Policy attached"
echo ""

# Step 7: Wait for IAM propagation
echo "⏳ Step 7: Waiting for IAM role propagation (10 seconds)..."
sleep 10
echo "   ✅ Done"
echo ""

# Step 8: Create Lambda function
echo "⚡ Step 8: Creating Lambda function..."
LAMBDA_ARN=$(aws lambda create-function \
  --function-name $FUNCTION_NAME \
  --runtime python3.11 \
  --role $ROLE_ARN \
  --handler remediation_handler.lambda_handler \
  --zip-file fileb://lambda_function.zip \
  --timeout 60 \
  --memory-size 256 \
  --region $AWS_REGION \
  --description "Automatically blocks public access on S3 buckets" \
  --query FunctionArn \
  --output text 2>/dev/null || echo "")

if [ -z "$LAMBDA_ARN" ]; then
  # Update existing function
  echo "   ℹ️  Function exists. Updating code..."
  aws lambda update-function-code \
    --function-name $FUNCTION_NAME \
    --zip-file fileb://lambda_function.zip \
    --region $AWS_REGION > /dev/null
  LAMBDA_ARN="arn:aws:lambda:$AWS_REGION:$ACCOUNT_ID:function:$FUNCTION_NAME"
  echo "   ✅ Updated: $LAMBDA_ARN"
else
  echo "   ✅ Created: $LAMBDA_ARN"
fi
echo ""

# Step 9: Create EventBridge rule
echo "📅 Step 9: Creating EventBridge rule..."
aws events put-rule \
  --name S3CreateBucketRule \
  --event-pattern file://infrastructure/eventbridge_rule.json \
  --state ENABLED \
  --description "Trigger Lambda on S3 CreateBucket events" \
  --region $AWS_REGION > /dev/null
echo "   ✅ Rule created"
echo ""

# Step 10: Grant EventBridge permission to invoke Lambda
echo "🔓 Step 10: Granting EventBridge permissions..."
aws lambda add-permission \
  --function-name $FUNCTION_NAME \
  --statement-id EventBridgeInvoke \
  --action lambda:InvokeFunction \
  --principal events.amazonaws.com \
  --source-arn arn:aws:events:$AWS_REGION:$ACCOUNT_ID:rule/S3CreateBucketRule \
  --region $AWS_REGION 2>/dev/null || echo "   ℹ️  Permission already exists"
echo "   ✅ Permission granted"
echo ""

# Step 11: Set Lambda as EventBridge target
echo "🎯 Step 11: Setting Lambda as EventBridge target..."
aws events put-targets \
  --rule S3CreateBucketRule \
  --targets "Id"="1","Arn"="$LAMBDA_ARN" \
  --region $AWS_REGION > /dev/null
echo "   ✅ Target configured"
echo ""

# Final summary
echo "=============================================="
echo "✅ DEPLOYMENT COMPLETE!"
echo "=============================================="
echo ""
echo "📊 Summary:"
echo "   • Lambda Function: $FUNCTION_NAME"
echo "   • SNS Topic: $SNS_TOPIC_NAME"
echo "   • EventBridge Rule: S3CreateBucketRule"
echo "   • Region: $AWS_REGION"
echo ""
echo "🧪 To test, create an S3 bucket:"
echo "   aws s3api create-bucket \\"
echo "     --bucket test-auto-remediation-\$(date +%s) \\"
echo "     --region $AWS_REGION \\"
echo "     --create-bucket-configuration LocationConstraint=$AWS_REGION"
echo ""
echo "📧 Don't forget to confirm your SNS email subscription!"
echo ""
echo "🎉 Happy automating!"
