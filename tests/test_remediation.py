"""
Unit tests for S3 Auto-Remediation Security Bot
Author: Raji Olatubosun Joshua
"""
import unittest
from unittest.mock import patch
import sys
import os

# Add parent directory to path so we can import from lambda_function/
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Import from the lambda_function directory
from lambda_function import remediation_handler


class TestAutoRemediation(unittest.TestCase):
    """Test cases for the auto-remediation bot"""
    
    @patch('lambda_function.remediation_handler.s3_client')
    def test_check_public_access_secure_bucket(self, mock_s3):
        """Test that a secure bucket returns False (no remediation needed)"""
        # Mock a secure bucket response
        mock_s3.get_public_access_block.return_value = {
            'PublicAccessBlockConfiguration': {
                'BlockPublicAcls': True,
                'IgnorePublicAcls': True,
                'BlockPublicPolicy': True,
                'RestrictPublicBuckets': True
            }
        }
        
        result = remediation_handler.check_public_access('secure-bucket')
        
        # Should return False because bucket is already secure
        self.assertFalse(result, "Secure bucket should return False (no remediation needed)")
        print("✅ Test 1 PASSED: Secure bucket correctly identified")
    
    @patch('lambda_function.remediation_handler.s3_client')
    def test_check_public_access_insecure_bucket(self, mock_s3):
        """Test that an insecure bucket returns True (needs remediation)"""
        # Mock an insecure bucket response
        mock_s3.get_public_access_block.return_value = {
            'PublicAccessBlockConfiguration': {
                'BlockPublicAcls': False,  # 🚨 PUBLIC!
                'IgnorePublicAcls': False,
                'BlockPublicPolicy': False,
                'RestrictPublicBuckets': False
            }
        }
        
        result = remediation_handler.check_public_access('insecure-bucket')
        
        # Should return True because bucket needs remediation
        self.assertTrue(result, "Insecure bucket should return True (needs remediation)")
        print("✅ Test 2 PASSED: Insecure bucket correctly identified")
    
    @patch('lambda_function.remediation_handler.s3_client')
    def test_check_public_access_no_config(self, mock_s3):
        """Test bucket with no public access block configuration"""
        # Create a mock exception class
        class NoSuchPublicAccessBlockConfiguration(Exception):
            pass
        
        # Add the exception to the mock client
        mock_s3.exceptions.NoSuchPublicAccessBlockConfiguration = NoSuchPublicAccessBlockConfiguration
        
        # Mock the exception being raised
        mock_s3.get_public_access_block.side_effect = NoSuchPublicAccessBlockConfiguration("No config")
        
        result = remediation_handler.check_public_access('new-bucket')
        
        # Should return True (needs remediation)
        self.assertTrue(result, "Bucket with no config should need remediation")
        print("✅ Test 3 PASSED: New bucket without config needs remediation")
    
    @patch('lambda_function.remediation_handler.sns_client')
    @patch('lambda_function.remediation_handler.s3_client')
    def test_lambda_handler_remediates_public_bucket(self, mock_s3, mock_sns):
        """Test full lambda handler flow"""
        # Mock event from EventBridge
        event = {
            'detail': {
                'requestParameters': {
                    'bucketName': 'test-public-bucket'
                }
            }
        }
        
        # Mock insecure bucket
        mock_s3.get_public_access_block.return_value = {
            'PublicAccessBlockConfiguration': {
                'BlockPublicAcls': False,
                'IgnorePublicAcls': False,
                'BlockPublicPolicy': False,
                'RestrictPublicBuckets': False
            }
        }
        
        # Execute handler
        response = remediation_handler.lambda_handler(event, None)
        
        # Verify remediation was called
        mock_s3.put_public_access_block.assert_called_once()
        
        # Verify SNS alert was sent
        mock_sns.publish.assert_called_once()
        
        # Verify response
        self.assertEqual(response['statusCode'], 200)
        print("✅ Test 4 PASSED: Full remediation flow works!")
    
    @patch('lambda_function.remediation_handler.s3_client')
    def test_block_public_access(self, mock_s3):
        """Test that block_public_access calls correct boto3 method"""
        remediation_handler.block_public_access('test-bucket')
        
        # Verify the correct method was called with correct parameters
        mock_s3.put_public_access_block.assert_called_once_with(
            Bucket='test-bucket',
            PublicAccessBlockConfiguration={
                'BlockPublicAcls': True,
                'IgnorePublicAcls': True,
                'BlockPublicPolicy': True,
                'RestrictPublicBuckets': True
            }
        )
        print("✅ Test 5 PASSED: Block public access called correctly")


if __name__ == '__main__':
    print("\n🧪 Running Auto-Remediation Bot Tests...\n")
    unittest.main(verbosity=2)
