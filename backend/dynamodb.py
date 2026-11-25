import boto3

REGION = "ap-south-1"
BUCKET_NAME = "homie-store-product-images-ram-2026"

s3 = boto3.client("s3", region_name=REGION)

def generate_image_url(image_key):
    try:
        return s3.generate_presigned_url(
            "get_object",
            Params={
                "Bucket": BUCKET_NAME,
                "Key": image_key
            },
            ExpiresIn=3600
        )
    except Exception as error:
        print("S3 image URL error:", error)
        return None
import boto3
from botocore.exceptions import ClientError

REGION = "ap-south-1"
TABLE_NAME = "HomieStoreProducts"

dynamodb = boto3.resource(
    "dynamodb",
    region_name=REGION
)

table = dynamodb.Table(TABLE_NAME)


def test_connection():
    try:
        response = table.table_status
        print(f"DynamoDB connected successfully: {response}")
        return True
    except ClientError as error:
        print("DynamoDB connection failed:", error)
        return False
