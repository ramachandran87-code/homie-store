
import os
import json
import time
import base64
import argparse
from pathlib import Path
from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError
from openai import (
    OpenAI,
    APIConnectionError,
    APITimeoutError,
    APIStatusError,
    RateLimitError,
)

# ==================================================
# CONFIGURATION
# ==================================================

REGION = "ap-south-1"
TABLE_NAME = "HomieStoreProducts"
BUCKET_NAME = "homie-store-product-images-ram-2026"

MODEL = "gpt-image-2.5-flare"
IMAGE_SIZE = "1024x1024"
IMAGE_QUALITY = "medium"

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_FOLDER = ROOT / "product-images" / "generated"

PROGRESS_FILE = OUTPUT_FOLDER / "generation_progress.json"

OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

# ==================================================
# CLIENTS
# ==================================================

api_key = os.getenv("OPENAI_API_KEY")

if not api_key:
    raise RuntimeError(
        "OPENAI_API_KEY is missing. Set it in PowerShell first."
    )

client = OpenAI(
    api_key=api_key,
    max_retries=0,
    timeout=180.0
)

dynamodb = boto3.resource(
    "dynamodb",
    region_name=REGION
)

table = dynamodb.Table(TABLE_NAME)

s3 = boto3.client(
    "s3",
    region_name=REGION
)

# ==================================================
# PROGRESS
# ==================================================

def load_progress():
    if PROGRESS_FILE.exists():
        try:
            with open(PROGRESS_FILE, encoding="utf-8") as file:
                return json.load(file)
        except (OSError, json.JSONDecodeError):
            print("Progress file could not be read.")

    return {}


progress = load_progress()


def save_progress():
    temporary = PROGRESS_FILE.with_suffix(".tmp")

    with open(temporary, "w", encoding="utf-8") as file:
        json.dump(progress, file, indent=4)

    temporary.replace(PROGRESS_FILE)


# ==================================================
# DYNAMODB
# ==================================================

def get_all_products():
    products = []
    scan_kwargs = {}

    while True:
        response = table.scan(**scan_kwargs)

        products.extend(response.get("Items", []))

        last_key = response.get("LastEvaluatedKey")

        if not last_key:
            break

        scan_kwargs["ExclusiveStartKey"] = last_key

    return products


def update_product_image(product_id, image_key):
    table.update_item(
        Key={"id": str(product_id)},
        UpdateExpression=(
            "SET image_key = :key, "
            "image_status = :status, "
            "image_model = :model, "
            "image_generated_at = :generated"
        ),
        ExpressionAttributeValues={
            ":key": image_key,
            ":status": "completed",
            ":model": MODEL,
            ":generated": datetime.now(
                timezone.utc
            ).isoformat()
        }
    )


# ==================================================
# PRODUCT PROMPTS
# ==================================================

CATEGORY_STYLES = {
    "Home Decor": "premium home decoration product",
    "Living Room": "modern living room product",
    "Kitchen": "modern kitchen product",
    "Wall Decor": "stylish wall decoration product",
    "Lighting": "premium lighting product",
    "Furniture": "modern furniture product",
    "Garden": "garden and outdoor living product",
    "Storage": "practical home storage product"
}


def create_prompt(product):
    name = str(product.get("name", "Home product"))
    category = str(product.get("category", "Home Decor"))

    category_style = CATEGORY_STYLES.get(
        category,
        "premium home lifestyle product"
    )

    description = str(
        product.get("description", "")
    )

    return f"""
Create a photorealistic commercial e-commerce product photograph.

PRODUCT NAME: {name}
CATEGORY: {category}
PRODUCT DESCRIPTION: {description}

PRODUCT PRESENTATION:
Show one clearly recognizable {name}.
The product must be the main subject.
Use realistic materials, accurate proportions,
natural shadows and detailed textures.

VISUAL STYLE:
Professional premium online shopping catalogue.
Clean warm off-white studio background.
Soft professional studio lighting.
Front three-quarter product view.
Balanced composition.
Product centered in the image.
Realistic commercial product photography.

STRICT REQUIREMENTS:
No people.
No hands.
No packaging.
No price labels.
No text.
No watermark.
No logos.
No brand names.
No collage.
No multiple unrelated products.
No decorative elements that hide the product.

Create a square 1:1 product image suitable for
a professional e-commerce product listing.
"""


# ==================================================
# IMAGE GENERATION WITH RETRIES
# ==================================================

def generate_image(product):
    prompt = create_prompt(product)

    for attempt in range(6):
        try:
            response = client.images.generate(
                model=MODEL,
                prompt=prompt,
                size=IMAGE_SIZE,
                quality=IMAGE_QUALITY,
                output_format="jpeg",
                output_compression=85,
                n=1
            )

            image_data = response.data[0].b64_json

            if not image_data:
                raise RuntimeError(
                    "Image API returned no image data."
                )

            return base64.b64decode(image_data)

        except RateLimitError as error:
            wait = min(30 * (2 ** attempt), 300)

            print("API rate limit:", error)
            print(f"Waiting {wait} seconds...")
            time.sleep(wait)

        except (
            APIConnectionError,
            APITimeoutError
        ) as error:
            wait = min(10 * (2 ** attempt), 180)

            print("API connection error:", error)
            print(f"Retrying in {wait} seconds...")
            time.sleep(wait)

        except APIStatusError as error:
            if error.status_code not in (
                408, 429, 500, 502, 503, 504
            ):
                raise

            wait = min(30 * (2 ** attempt), 300)

            print("Temporary API error:", error)
            time.sleep(wait)

    raise RuntimeError(
        "Image generation failed after maximum retries."
    )


# ==================================================
# S3
# ==================================================

def s3_object_exists(image_key):
    try:
        s3.head_object(
            Bucket=BUCKET_NAME,
            Key=image_key
        )
        return True

    except ClientError as error:
        status = error.response.get(
            "ResponseMetadata", {}
        ).get("HTTPStatusCode")

        if status == 404:
            return False

        raise


def upload_image(image_bytes, image_key, product):
    s3.put_object(
        Bucket=BUCKET_NAME,
        Key=image_key,
        Body=image_bytes,
        ContentType="image/jpeg",
        Metadata={
            "product-id": str(product["id"]),
            "generated-by": MODEL
        }
    )


# ==================================================
# MAIN PIPELINE
# ==================================================

def run_pipeline(limit=None):
    products = get_all_products()

    print("=" * 60)
    print("HOMIE STORE AI IMAGE GENERATION")
    print("=" * 60)
    print("Products found:", len(products))
    print("AI model:", MODEL)
    print("S3 bucket:", BUCKET_NAME)

    completed = 0
    skipped = 0
    failed = 0
    attempted = 0

    for position, product in enumerate(products, 1):
        product_id = str(product["id"])
        product_name = product.get("name", "Unknown")

        image_key = f"products/{product_id}.jpg"

        # Respect existing product images.
        existing_key = product.get("image_key")

        if existing_key:
            try:
                if s3_object_exists(existing_key):
                    skipped += 1
                    print(
                        f"[{position}/{len(products)}] "
                        f"{product_name} - Already completed"
                    )
                    continue
            except ClientError as error:
                print("Could not check existing S3 image:", error)
                failed += 1
                continue

        if limit is not None and attempted >= limit:
            break

        attempted += 1

        print("\n" + "-" * 60)
        print(
            f"[{position}/{len(products)}] "
            f"Generating: {product_name}"
        )

        # Recover if an upload succeeded but DynamoDB update failed.
        try:
            if s3_object_exists(image_key):
                update_product_image(product_id, image_key)

                progress[product_id] = {
                    "status": "completed",
                    "image_key": image_key,
                    "recovered": True
                }

                save_progress()
                completed += 1

                print("Existing S3 image linked to DynamoDB.")
                continue

        except ClientError as error:
            print("S3 check failed:", error)
            failed += 1
            continue

        progress[product_id] = {
            "status": "generating",
            "product_name": product_name
        }
        save_progress()

        try:
            image_bytes = generate_image(product)

            if not image_bytes:
                raise RuntimeError("Empty image.")

            # Save a local backup.
            local_file = OUTPUT_FOLDER / (
                f"product_{product_id}.jpg"
            )

            with open(local_file, "wb") as file:
                file.write(image_bytes)

            # Upload to private S3 bucket.
            upload_image(
                image_bytes,
                image_key,
                product
            )

            # Update DynamoDB only after successful upload.
            update_product_image(
                product_id,
                image_key
            )

            progress[product_id] = {
                "status": "completed",
                "image_key": image_key,
                "local_path": str(local_file),
                "completed_at": datetime.now(
                    timezone.utc
                ).isoformat()
            }

            save_progress()

            completed += 1

            print("Image generated successfully.")
            print("S3 key:", image_key)
            print("DynamoDB updated.")

        except Exception as error:
            failed += 1

            progress[product_id] = {
                "status": "failed",
                "error": str(error),
                "failed_at": datetime.now(
                    timezone.utc
                ).isoformat()
            }

            save_progress()

            print("Product failed:", error)
            print("Moving to the next product.")

        # Avoid sending requests too aggressively.
        time.sleep(2)

    print("\n" + "=" * 60)
    print("PIPELINE SUMMARY")
    print("=" * 60)
    print("Products in DynamoDB:", len(products))
    print("Processed this run:", attempted)
    print("Completed this run:", completed)
    print("Already existing:", skipped)
    print("Failed this run:", failed)
    print("Progress file:", PROGRESS_FILE)


# ==================================================
# ENTRY POINT
# ==================================================

if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum eligible products to process"
    )

    args = parser.parse_args()

    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be at least 1")

    run_pipeline(limit=args.limit)
