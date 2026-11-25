
import json
import re
import time
import html
from io import BytesIO
from pathlib import Path
from urllib.parse import quote

import boto3
import requests
from PIL import Image, UnidentifiedImageError
from bs4 import BeautifulSoup

# ---------------- CONFIGURATION ----------------

REGION = "ap-south-1"
TABLE_NAME = "HomieStoreProducts"
BUCKET_NAME = "homie-store-product-images-ram-2026"

API_URL = "https://commons.wikimedia.org/w/api.php"

ROOT = Path(__file__).resolve().parent.parent
IMAGE_FOLDER = ROOT / "product-images" / "bulk"

MANIFEST_FILE = IMAGE_FOLDER / "bulk_image_manifest.json"
PROGRESS_FILE = IMAGE_FOLDER / "bulk_progress.json"

MAX_CANDIDATES = 2
MIN_WIDTH = 400
MIN_HEIGHT = 400

REQUEST_DELAY = 3
MAX_RETRIES = 6

HEADERS = {
    "User-Agent": "HomieStoreImagePipeline/2.0 (educational project)"
}

session = requests.Session()
session.headers.update(HEADERS)

dynamodb = boto3.resource("dynamodb", region_name=REGION)
table = dynamodb.Table(TABLE_NAME)
s3 = boto3.client("s3", region_name=REGION)

IMAGE_FOLDER.mkdir(parents=True, exist_ok=True)

# ---------------- FILE HELPERS ----------------

def load_json(path, default):
    if path.exists():
        try:
            with open(path, encoding="utf-8") as file:
                return json.load(file)
        except (json.JSONDecodeError, OSError):
            print("Could not read:", path)

    return default


def save_json(path, data):
    temporary = path.with_suffix(".tmp")

    with open(temporary, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)

    temporary.replace(path)


manifest = load_json(MANIFEST_FILE, [])
progress = load_json(PROGRESS_FILE, {})

# ---------------- AWS PRODUCTS ----------------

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


# ---------------- TEXT HELPERS ----------------

def clean_name(name):
    ignored = {
        "modern", "classic", "premium", "elegant",
        "minimalist", "stylish", "traditional",
        "compact", "luxury", "beautiful", "creative",
        "colorful", "contemporary", "vintage",
        "decorative", "smart"
    }

    words = re.findall(r"[a-zA-Z]+", name.lower())

    return " ".join(
        word for word in words if word not in ignored
    )


def metadata_value(metadata, key):
    value = metadata.get(key, {}).get("value", "")

    return BeautifulSoup(
        html.unescape(str(value)),
        "html.parser"
    ).get_text(" ", strip=True)


def relevance(title, product_name):
    title_words = set(
        re.findall(r"[a-zA-Z]+", title.lower())
    )

    product_words = set(
        clean_name(product_name).split()
    )

    if not product_words:
        return 0

    return len(title_words & product_words) / len(product_words)


# ---------------- RATE-LIMIT SAFE REQUEST ----------------

def commons_request(params):
    for attempt in range(MAX_RETRIES):

        try:
            response = session.get(
                API_URL,
                params=params,
                timeout=45
            )

            if response.status_code == 429:
                retry_after = response.headers.get("Retry-After")

                try:
                    wait = float(retry_after)
                except (TypeError, ValueError):
                    wait = min(30 * (2 ** attempt), 600)

                print(
                    f"Wikimedia rate limit. Waiting {wait:.0f} seconds..."
                )

                time.sleep(wait)
                continue

            response.raise_for_status()
            return response.json()

        except requests.RequestException as error:

            if attempt == MAX_RETRIES - 1:
                raise

            wait = min(10 * (2 ** attempt), 300)

            print("Network error:", error)
            print(f"Retrying in {wait} seconds...")
            time.sleep(wait)

    raise RuntimeError(
        "Wikimedia rate limit or network retries exhausted. "
        "Run the script again later."
    )


# ---------------- IMAGE SEARCH ----------------

def search_images(product):

    product_name = product.get("name", "")
    query = clean_name(product_name)

    if not query:
        return []

    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": query,
        "gsrnamespace": 6,
        "gsrlimit": 10,
        "prop": "imageinfo",
        "iiprop": "url|extmetadata",
        "iiurlwidth": 800
    }

    data = commons_request(params)

    pages = data.get(
        "query", {}
    ).get("pages", {})

    results = []

    for page in pages.values():

        title = page.get("title", "")
        info_list = page.get("imageinfo", [])

        if not info_list:
            continue

        info = info_list[0]

        image_url = (
            info.get("thumburl")
            or info.get("url")
        )

        if not image_url:
            continue

        # Reject known video and audio files.
        if re.search(
            r"\.(webm|ogv|ogg|mp4|mp3|wav|pdf)$",
            title,
            re.IGNORECASE
        ):
            continue

        results.append({
            "title": title,
            "info": info
        })

    results.sort(
        key=lambda item: relevance(
            item["title"],
            product_name
        ),
        reverse=True
    )

    return results


# ---------------- IMAGE DOWNLOAD ----------------

def download_image(product, candidate, number):

    info = candidate["info"]

    try:
        response = session.get(
            info.get("thumburl") or info["url"],
            timeout=60
        )

        response.raise_for_status()

        raw = BytesIO(response.content)

        with Image.open(raw) as check:
            check.verify()

        raw.seek(0)

        with Image.open(raw) as opened:
            image = opened.convert("RGB")

        width, height = image.size

        if width < MIN_WIDTH or height < MIN_HEIGHT:
            print("Low resolution:", candidate["title"])
            return None

        product_id = str(product["id"])

        filename = (
            f"product_{product_id}_candidate_{number}.jpg"
        )

        filepath = IMAGE_FOLDER / filename

        image.save(
            filepath,
            "JPEG",
            quality=90,
            optimize=True
        )

        info_metadata = info.get("extmetadata", {})

        title = candidate["title"]

        return {
            "product_id": product_id,
            "product_name": product.get("name", ""),
            "category": product.get("category", ""),
            "candidate_number": number,
            "relevance_score": relevance(
                title,
                product.get("name", "")
            ),
            "local_path": str(filepath),
            "commons_title": title,
            "commons_page_url": (
                "https://commons.wikimedia.org/wiki/"
                + quote(title.replace(" ", "_"), safe=":")
            ),
            "source_image_url": info.get("url", ""),
            "width": width,
            "height": height,
            "license": metadata_value(
                info_metadata, "LicenseShortName"
            ),
            "license_url": metadata_value(
                info_metadata, "LicenseUrl"
            ),
            "artist": metadata_value(
                info_metadata, "Artist"
            ),
            "credit": metadata_value(
                info_metadata, "Credit"
            ),
            "approved": False
        }

    except (
        requests.RequestException,
        UnidentifiedImageError,
        OSError,
        ValueError,
        KeyError
    ) as error:

        print("Image download failed:", error)
        return None


# ---------------- DISCOVERY ----------------

def discover():

    products = get_all_products()

    print("Products found:", len(products))

    existing_ids = {
        str(item["product_id"])
        for item in manifest
    }

    for position, product in enumerate(products, 1):

        product_id = str(product["id"])

        # Preserve existing S3 images.
        if product.get("image_key"):
            print(
                f"[{position}/{len(products)}] "
                f"{product.get('name')} - Already uploaded"
            )
            continue

        # Skip products with existing candidate images.
        if product_id in existing_ids:
            print(
                f"[{position}/{len(products)}] "
                f"{product.get('name')} - Candidates already saved"
            )
            continue

        print(
            f"\n[{position}/{len(products)}] "
            f"{product.get('name')}"
        )

        try:

            candidates = search_images(product)

            downloaded = 0

            for candidate in candidates:

                if downloaded >= MAX_CANDIDATES:
                    break

                result = download_image(
                    product,
                    candidate,
                    downloaded + 1
                )

                if result:
                    manifest.append(result)
                    downloaded += 1

                    save_json(MANIFEST_FILE, manifest)

                    print(
                        "Downloaded:",
                        result["commons_title"]
                    )

                time.sleep(1)

            if downloaded > 0:
                progress[product_id] = "candidates_found"
            else:
                progress[product_id] = "no_candidates"

            save_json(PROGRESS_FILE, progress)

            print("Candidates:", downloaded)

            time.sleep(REQUEST_DELAY)

        except Exception as error:

            print("Discovery stopped:", error)
            print("Progress has been saved.")
            print("Run the script again later to resume.")
            break

    print("\nDISCOVERY SUMMARY")
    print("Total candidate images:", len(manifest))
    print("Progress file:", PROGRESS_FILE)
    print("Manifest file:", MANIFEST_FILE)


# ---------------- MAIN ----------------

if __name__ == "__main__":

    import sys

    if len(sys.argv) != 2:
        print("Usage: python bulk_product_images.py discover")
        sys.exit(1)

    if sys.argv[1] == "discover":
        discover()
    else:
        print("Unknown command.")
