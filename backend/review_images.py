
import json
import os
import webbrowser
from pathlib import Path
from html import escape

PROJECT_ROOT = Path(__file__).resolve().parent.parent
IMAGE_FOLDER = PROJECT_ROOT / "product-images" / "candidates"
MANIFEST = IMAGE_FOLDER / "image_manifest.json"
APPROVAL_FILE = IMAGE_FOLDER / "approved_images.json"
REVIEW_FILE = IMAGE_FOLDER / "review_images.html"

with open(MANIFEST, "r", encoding="utf-8") as file:
    images = json.load(file)

cards = []

for index, item in enumerate(images):
    image_path = Path(item["local_path"]).resolve()
    relative_image = os.path.relpath(image_path, IMAGE_FOLDER)
    relative_image = relative_image.replace("\\", "/")

    cards.append(f"""
    <div class="card">
        <img src="{escape(relative_image)}">
        <h3>{escape(item.get("product_name", ""))}</h3>
        <p><b>Product ID:</b> {escape(item.get("product_id", ""))}</p>
        <p><b>Image:</b> {escape(item.get("commons_title", ""))}</p>
        <p><b>Licence:</b> {escape(item.get("license", "Unknown"))}</p>
        <p><b>Artist:</b> {escape(item.get("artist", "Unknown"))}</p>
        <p><a href="{escape(item.get("commons_page_url", ""), quote=True)}"
        target="_blank">Original image source</a></p>
        <label>
            <input type="checkbox" class="approval" data-index="{index}">
            Approve image
        </label>
    </div>
    """)

page = """
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title>HOMIE STORE Image Approval</title>
<style>
body {font-family:Arial;margin:25px;background:#f4f5f7}
.grid {display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:20px}
.card {background:white;padding:15px;border-radius:12px;overflow-wrap:anywhere}
.card img {width:100%;height:230px;object-fit:contain;background:#eee}
button {padding:12px 20px;background:#176b45;color:white;border:0;cursor:pointer}
</style>
</head>
<body>
<h1>HOMIE STORE - Image Approval</h1>
<p>Approve only relevant images after checking the original source and licence.</p>
<button onclick="saveApprovals()">Save approved images</button>
<div class="grid">
""" + "\n".join(cards) + """
</div>
<script>
function saveApprovals() {
    const approved = [];

    document.querySelectorAll(".approval:checked").forEach(box => {
        approved.push(Number(box.dataset.index));
    });

    const data = {
        approved_indexes: approved,
        approved_count: approved.length
    };

    const blob = new Blob(
        [JSON.stringify(data, null, 4)],
        {type: "application/json"}
    );

    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = "approved_images.json";
    link.click();

    URL.revokeObjectURL(link.href);

    alert("Approval file downloaded. Place it inside product-images/candidates.");
}
</script>
</body>
</html>
"""

REVIEW_FILE.write_text(page, encoding="utf-8")
webbrowser.open(REVIEW_FILE.as_uri())

print("Review page created:", REVIEW_FILE)
