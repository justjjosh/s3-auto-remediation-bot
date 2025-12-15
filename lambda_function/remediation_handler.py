"""
AWS Lambda Function: S3 Auto-Remediation Security Bot
Author: Raji Olatubosun Joshua
Description: Automatically secures S3 buckets by blocking public access when detected.
"""
import json
import boto3
import logging
import os

# Set up logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize AWS clients
s3_client = boto3.client("s3")
sns_client = boto3.client("sns")

# SNS TOPIC ARN - Get from environment variable or use default
# Set this in Lambda Environment Variables in AWS Console
SNS_TOPIC_ARN = os.environ.get('SNS_TOPIC_ARN', 'arn:aws:sns:REGION:ACCOUNT_ID:security-alerts')


def lambda_handler(event, context):
    """
    Main handler for S3 bucket creation events from EventBridge.
    Automatically blocks public access on newly created buckets.
    
    Args:
        event: EventBridge event containing S3 bucket creation details
        context: Lambda context object
        
    Returns:
        dict: Response with status code and message
    """
    try:
        # Extract bucket name from the EventBridge event
        bucket_name = event['detail']['requestParameters']['bucketName']
        logger.info(f"Bucket Detected: {bucket_name}")

        # Check for public access
        if check_public_access(bucket_name):
            # Remediate by blocking public access
            block_public_access(bucket_name)

            # Send notification
            send_alert(bucket_name)

            return {
                "statusCode": 200,
                "body": json.dumps(f"Public access blocked for {bucket_name}")
            }
        
        else:
            logger.info(f"No public access detected, {bucket_name} is secure.")
            return {
                "statusCode": 200,
                "body": json.dumps(f"No public access detected for {bucket_name}")
            }
        
    except Exception as e:
        logger.error(f"Error processing bucket: {str(e)}")
        raise e
    

def check_public_access(bucket_name):
    """
    Check if the S3 bucket has public access settings enabled.
    
    Args:
        bucket_name: Name of the S3 bucket to check
        
    Returns:
        bool: True if bucket needs remediation (is public), False if secure
    """
    try:
        response = s3_client.get_public_access_block(Bucket=bucket_name)
        config = response['PublicAccessBlockConfiguration']

        # Check through public access settings
        is_secure = (
            config.get('BlockPublicAcls', False) and
            config.get('IgnorePublicAcls', False) and
            config.get('BlockPublicPolicy', False) and
            config.get('RestrictPublicBuckets', False)
        )

        return not is_secure  # Return True if remediation is needed
    
    except Exception as e:
        # Check if it's the NoSuchPublicAccessBlockConfiguration error
        if 'NoSuchPublicAccessBlockConfiguration' in str(e):
            logger.warning(f"No Public Access Block configuration found for bucket {bucket_name}.")
            return True  # No config means public access is possible, remediation needed
        else:
            logger.error(f"Error checking public access: {str(e)}")
            return True


def block_public_access(bucket_name):
    """
    Apply public access block to the S3 bucket.
    
    Args:
        bucket_name: Name of the S3 bucket to secure
    """
    logger.info(f"Blocking public access for bucket: {bucket_name}")
    s3_client.put_public_access_block(
        Bucket=bucket_name,
        PublicAccessBlockConfiguration={
            'BlockPublicAcls': True,
            'IgnorePublicAcls': True,
            'BlockPublicPolicy': True,
            'RestrictPublicBuckets': True
        }
    )
    
    logger.info(f"Public access successfully blocked for bucket: {bucket_name}")


def send_alert(bucket_name):
    """
    Send an SNS alert about the remediation action taken.
    
    Args:
        bucket_name: Name of the S3 bucket that was remediated
    """
    message = f"""
🔒 AUTO-REMEDIATION ALERT 🔒

Bucket: {bucket_name}
Action Taken: Public access has been BLOCKED
Time: Event received and processed

This bucket was created without proper public access restrictions.
The Auto-Remediation Bot has automatically secured it.

No further action required.
"""
    
    sns_client.publish(
        TopicArn=SNS_TOPIC_ARN,
        Subject="🚨 S3 Bucket Auto-Remediated 🚨",
        Message=message
    )

    logger.info(f"Alert sent for bucket: {bucket_name}")
