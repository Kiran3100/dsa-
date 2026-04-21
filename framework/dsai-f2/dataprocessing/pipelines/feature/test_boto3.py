import boto3
from botocore.client import Config
import sys

def test_keys(access, secret):
    print(f"Testing {access} / {secret}")
    s3 = boto3.client(
        's3',
        endpoint_url='http://localhost:9878',
        aws_access_key_id=access,
        aws_secret_access_key=secret,
        config=Config(signature_version='s3v4'),
        region_name='us-east-1'
    )

    try:
        response = s3.list_buckets()
        print("  ✅ Success! Buckets found:")
        for bucket in response['Buckets']:
            print(f"   - {bucket['Name']}")
        return True
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False

# Try what the ETL pipeline used
success = test_keys('ozone', 'ozone')
if not success:
    test_keys('ozone_access', 'ozone_secret')
