import requests

API = "https://commons.wikimedia.org/w/api.php"

products = ["ceramic vase", "sofa cushion", "storage container"]

for product in products:
    print(f"\nSearching: {product}")

    params = {
        "action": "query",
        "generator": "search",
        "gsrsearch": product,
        "gsrnamespace": 6,
        "gsrlimit": 5,
        "prop": "imageinfo",
        "iiprop": "url|extmetadata",
        "iiurlwidth": 600,
        "format": "json"
    }

    response = requests.get(
        API,
        params=params,
        headers={"User-Agent": "HomieStoreDevOpsProject/1.0"},
        timeout=30
    )
    response.raise_for_status()

    pages = response.json().get("query", {}).get("pages", {})

    for page in pages.values():
        info = page.get("imageinfo", [{}])[0]
        metadata = info.get("extmetadata", {})

        print("Title:", page.get("title"))
        print("Image:", info.get("thumburl", info.get("url", "Not available")))
        print("License:", metadata.get("LicenseShortName", {}).get("value", "Unknown"))
        print("Artist:", metadata.get("Artist", {}).get("value", "Unknown"))
        print("-" * 50)
