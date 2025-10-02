#!/usr/bin/env python3
"""
Script to test S3 upload functionality.
"""
import os
import boto3
from botocore.exceptions import ClientError

def test_s3_connection():
    """Test S3 connection and bucket access."""
    try:
        # Get environment variables
        aws_access_key = os.getenv('AWS_ACCESS_KEY_ID')
        aws_secret_key = os.getenv('AWS_SECRET_ACCESS_KEY')
        aws_region = os.getenv('AWS_REGION', 'eu-west-3')
        bucket_name = os.getenv('S3_BUCKET_NAME')
        
        print(f"🔧 Testing S3 connection...")
        print(f"   AWS Access Key: {aws_access_key[:10]}..." if aws_access_key else "   AWS Access Key: NOT SET")
        print(f"   AWS Secret Key: {'*' * 10}..." if aws_secret_key else "   AWS Secret Key: NOT SET")
        print(f"   AWS Region: {aws_region}")
        print(f"   S3 Bucket: {bucket_name}")
        
        if not all([aws_access_key, aws_secret_key, bucket_name]):
            print("❌ Missing AWS credentials or bucket name")
            return False
        
        # Create S3 client
        s3_client = boto3.client(
            's3',
            aws_access_key_id=aws_access_key,
            aws_secret_access_key=aws_secret_key,
            region_name=aws_region
        )
        
        # Test bucket access
        print(f"🔍 Testing bucket access: {bucket_name}")
        try:
            response = s3_client.head_bucket(Bucket=bucket_name)
            print(f"✅ Bucket {bucket_name} is accessible")
        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == '404':
                print(f"❌ Bucket {bucket_name} does not exist")
                return False
            elif error_code == '403':
                print(f"❌ Access denied to bucket {bucket_name}")
                return False
            else:
                print(f"❌ Error accessing bucket: {e}")
                return False
        
        # Test upload permissions
        print(f"🔍 Testing upload permissions...")
        test_key = "test/test-upload.txt"
        test_content = b"Test upload from Myrador"
        
        try:
            s3_client.put_object(
                Bucket=bucket_name,
                Key=test_key,
                Body=test_content
            )
            print(f"✅ Upload test successful")
            
            # Clean up test file
            s3_client.delete_object(Bucket=bucket_name, Key=test_key)
            print(f"✅ Cleanup successful")
            
        except ClientError as e:
            print(f"❌ Upload test failed: {e}")
            return False
        
        print(f"🎉 S3 connection test passed!")
        return True
        
    except Exception as e:
        print(f"❌ S3 test failed: {e}")
        return False

if __name__ == "__main__":
    success = test_s3_connection()
    if success:
        print("✅ S3 is properly configured!")
    else:
        print("❌ S3 configuration has issues!")
