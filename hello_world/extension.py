import boto3
import os
from botocore.config import Config


TABLE_NAME = os.environ.get('TABLE_NAME')
BUCKET_NAME = os.environ.get('BUCKET_NAME')
REGION = os.environ.get('AWS_REGION')
print(f"Using DynamoDB Table: {TABLE_NAME} in Bucket: {BUCKET_NAME} at Region: {REGION}")

# Clients AWS
dynamodb = boto3.resource('dynamodb')
table  = dynamodb.Table(TABLE_NAME)
s3_client = boto3.client(
    's3', 
    region_name=REGION, 
    endpoint_url=f'https://s3.{REGION}.amazonaws.com',
    config=Config(signature_version='s3v4')
)