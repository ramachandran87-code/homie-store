
import os
import re
import json
import time
import html
import requests

from io import BytesIO
from PIL import Image, UnidentifiedImageError
from bs4 import BeautifulSoup
from dynamodb import table

API_URL = "https://commons.wikimedia.org/w/api.php"

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

IMAGE_FOLDER = os.path.join(
    PROJECT_ROOT,
    "product-images",
    "candidates"
)

TEST_PRODUCT_IDS = ["9", "10", "11"]

MAX_CANDIDATES = 5
MIN_IMAGE_SIZE = 300

HEADERS = {
    "User-Agent": (
        "HomieStoreProductImageResearch/1.0 "
        "(educational project)"
    )
}

session = requests.Session()
session.headers.update(HEADERS)

STYLE_WORDS = {
    "modern", "classic", "premium", "elegant",
    "minimalist", "stylish", "traditional", "compact",
    "luxury", "beautiful", "creative", "colorful",
    "contemporary", "vintage", "decorative", "smart"
}


def clean_product_name(name):
    words = re.findall(r"[a-zA-Z]+", name.lower())

    useful_words = [
        word for word in words
        if word not in STYLE_WORDS
    ]

    return " ".join(useful_words)


def metadata_value(value):
    if not value:
        return ""

    return BeautifulSoup(
        html.unescape(str(value)),
        "html.parser"
    ).get_text(" ", strip=True)


def search_images(product_name, category):
    search_term = clean_product_name(product_name)

    queries = [
        f"{search_term} product",
        search_term,
        f"{search_term} {category}"
    ]

    results = []
    seen_titles = set()

    for query in queries:

        print("Searching:", query)

        params = {
            "action": "query",
            "format": "json",
            "generator": "search",
            "gsrsearch": query,
            "gsrnamespace": 6,
            "gsrlimit": 30,
            "prop": "imageinfo",
            "iiprop": "url|extmetadata",
            "iiurlwidth": 600
        }

        try:
            response = session.get(
                API_URL,
                params=params,
                timeout=30
            )

            response.raise_for_status()

            data = response.json()

            pages = data.get(
                "query", {}
            ).get("pages", {})

            for page in pages.values():

                title = page.get("title", "")

                if title in seen_titles:
                    continue

                seen_titles.add(title)

                image_info = page.get(
                    "imageinfo", [{}]
                )[0]

                results.append({
                    "title": title,
                    "image_info": image_info,
                    "query": query
                })

            time.sleep(0.5)

        except requests.RequestException as error:
            print("Search error:", error)

    return results


def calculate_relevance(title, product_name):
    title_words = set(
        re.findall(r"[a-zA-Z]+", title.lower())
    )

    product_words = set(
        clean_product_name(product_name).split()
    )

    if not product_words:
        return 0

    matching_words = product_words.intersection(title_words)

    return len(matching_words) / len(product_words)


def download_candidate(product, candidate, candidate_number):

    image_info = candidate["image_info"]

    image_url = (
        image_info.get("thumburl")
        or image_info.get("url")
    )

    if not image_url:
        print("Skipped: No image URL:", candidate["title"])
        return None

    try:
        response = session.get(
            image_url,
            timeout=40
        )

        response.raise_for_status()

        image_bytes = BytesIO(response.content)

        # Validate the actual downloaded file.
        with Image.open(image_bytes) as check_image:
            check_image.verify()

        image_bytes.seek(0)

        with Image.open(image_bytes) as opened_image:
            image = opened_image.convert("RGB")

        width, height = image.size

        if width < MIN_IMAGE_SIZE or height < MIN_IMAGE_SIZE:
            print("Skipped low-resolution image:", candidate["title"])
            return None

        safe_id = re.sub(
            r"[^a-zA-Z0-9_-]",
            "_",
            str(product["id"])
        )

        filename = (
            f"product_{safe_id}_candidate_{candidate_number}.jpg"
        )

        filepath = os.path.join(
            IMAGE_FOLDER,
            filename
        )

        image.save(
            filepath,
            "JPEG",
            quality=88,
            optimize=True
        )

        metadata = image_info.get(
            "extmetadata", {}
        )

        license_name = metadata_value(
            metadata.get(
                "LicenseShortName", {}
            ).get("value")
        )

        license_url = metadata_value(
            metadata.get(
                "LicenseUrl", {}
            ).get("value")
        )

        artist = metadata_value(
            metadata.get(
                "Artist", {}
            ).get("value")
        )

        credit = metadata_value(
            metadata.get(
                "Credit", {}
            ).get("value")
        )

        page_url = (
            "https://commons.wikimedia.org/wiki/"
            + requests.utils.quote(
                candidate["title"].replace(" ", "_"),
                safe=":/"
            )
        )

        return {
            "product_id": str(product["id"]),
            "product_name": product["name"],
            "category": product.get("category", ""),
            "candidate_number": candidate_number,
            "relevance_score": calculate_relevance(
                candidate["title"],
                product["name"]
            ),
            "local_path": filepath,
            "commons_title": candidate["title"],
            "commons_page_url": page_url,
            "image_url": image_info.get("url", ""),
            "mime": image_info.get("mime", ""),
            "width": width,
            "height": height,
            "license": license_name,
            "license_url": license_url,
            "artist": artist,
            "credit": credit,
            "approved": False
        }

    except (
        requests.RequestException,
        UnidentifiedImageError,
        OSError,
        ValueError
    ) as error:

        print(
            "Invalid or failed image:",
            candidate["title"],
            error
        )

        return None

    except Exception as error:

        print(
            "Unexpected image error:",
            candidate["title"],
            error
        )

        return None


def main():

    os.makedirs(
        IMAGE_FOLDER,
        exist_ok=True
    )

    manifest = []

    for product_id in TEST_PRODUCT_IDS:

        response = table.get_item(
            Key={"id": str(product_id)}
        )

        product = response.get("Item")

        if not product:
            print("Product not found:", product_id)
            continue

        print("\n" + "=" * 60)
        print("Product:", product["name"])
        print("Category:", product.get("category", ""))

        candidates = search_images(
            product["name"],
            product.get("category", "")
        )

        candidates.sort(
            key=lambda item: calculate_relevance(
                item["title"],
                product["name"]
            ),
            reverse=True
        )

        downloaded = 0

        for candidate in candidates:

            if downloaded >= MAX_CANDIDATES:
                break

            result = download_candidate(
                product,
                candidate,
                downloaded + 1
            )

            if result:

                manifest.append(result)
                downloaded += 1

                print(
                    "Downloaded:",
                    result["commons_title"]
                )

                print(
                    "Relevance:",
                    round(result["relevance_score"], 2)
                )

        print(
            "Candidates downloaded:",
            downloaded
        )

    manifest_path = os.path.join(
        IMAGE_FOLDER,
        "image_manifest.json"
    )

    with open(
        manifest_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            manifest,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\n" + "=" * 60)
    print("IMAGE TEST COMPLETED")
    print("Total candidates:", len(manifest))
    print("Manifest:", manifest_path)
    print("Manual image and licence review is required.")


if __name__ == "__main__":
    main()
