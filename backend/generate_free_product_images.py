
import boto3
import random
import io
from pathlib import Path
from datetime import datetime, timezone
from PIL import Image, ImageDraw, ImageFilter

# ==========================================
# HOMIE STORE - FREE PRODUCT IMAGE GENERATOR
# ==========================================

REGION = "ap-south-1"
TABLE_NAME = "HomieStoreProducts"
BUCKET_NAME = "homie-store-product-images-ram-2026"

MAX_PRODUCTS = 1000
IMAGE_SIZE = 1024

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_FOLDER = ROOT / "product-images" / "free-generated"
OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

dynamodb = boto3.resource("dynamodb", region_name=REGION)
table = dynamodb.Table(TABLE_NAME)

s3 = boto3.client("s3", region_name=REGION)

# ==========================================
# COLOUR PALETTES
# ==========================================

PALETTES = [
    ("#E8DCCB", "#A97855", "#6B8E75"),
    ("#E5E8E0", "#758C78", "#C69B70"),
    ("#F0E2D2", "#B77C62", "#687B91"),
    ("#E4E0D8", "#8C806D", "#B69A72"),
    ("#E9E3D7", "#788B82", "#A77C69"),
    ("#E8E5DE", "#9B8069", "#6E8792"),
]


def rgb(value):
    value = value.replace("#", "")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


# ==========================================
# IMAGE BACKGROUND
# ==========================================

def create_canvas(product_id):
    random.seed(int(product_id))

    background, primary, secondary = random.choice(PALETTES)

    image = Image.new(
        "RGB",
        (IMAGE_SIZE, IMAGE_SIZE),
        rgb(background)
    )

    draw = ImageDraw.Draw(image)

    # Soft decorative background circles
    draw.ellipse(
        (680, 70, 1050, 440),
        fill=rgb("#F4EDE2")
    )

    draw.ellipse(
        (-160, 650, 300, 1110),
        fill=rgb("#DAD4C8")
    )

    # Product display floor
    draw.rectangle(
        (0, 790, IMAGE_SIZE, IMAGE_SIZE),
        fill=rgb("#D8CCBC")
    )

    # Pedestal shadow
    shadow = Image.new("RGBA", image.size, (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow)

    shadow_draw.ellipse(
        (190, 755, 830, 850),
        fill=(55, 45, 35, 65)
    )

    shadow = shadow.filter(ImageFilter.GaussianBlur(28))

    image = Image.alpha_composite(
        image.convert("RGBA"),
        shadow
    )

    draw = ImageDraw.Draw(image)

    # Display pedestal
    draw.rounded_rectangle(
        (220, 690, 800, 815),
        radius=35,
        fill=rgb("#F4EEE4")
    )

    draw.line(
        (240, 710, 780, 710),
        fill=rgb("#FFFFFF"),
        width=5
    )

    return image, primary, secondary


# ==========================================
# DRAWING HELPERS
# ==========================================

def draw_plant(draw, primary, secondary):
    p = rgb(primary)
    green = rgb("#55785C")
    light_green = rgb("#83A17B")

    draw.rounded_rectangle(
        (390, 570, 635, 760),
        radius=35,
        fill=p
    )

    draw.ellipse(
        (390, 545, 635, 610),
        fill=rgb(secondary)
    )

    for x, y, angle in [
        (510, 590, 0),
        (440, 470, 1),
        (570, 440, 2),
        (375, 390, 3),
        (650, 365, 4),
        (490, 300, 5),
        (570, 230, 6),
    ]:
        draw.line(
            (510, 570, x, y + 70),
            fill=green,
            width=9
        )

        draw.ellipse(
            (x - 55, y - 25, x + 55, y + 75),
            fill=light_green if angle % 2 else green
        )


def draw_vase(draw, primary, secondary):
    p = rgb(primary)
    s = rgb(secondary)

    draw.rounded_rectangle(
        (455, 245, 565, 380),
        radius=20,
        fill=s
    )

    draw.polygon(
        [
            (455, 340),
            (565, 340),
            (650, 650),
            (370, 650)
        ],
        fill=p
    )

    draw.ellipse(
        (370, 610, 650, 690),
        fill=p
    )

    draw.ellipse(
        (455, 320, 565, 375),
        fill=s
    )


def draw_lamp(draw, primary, secondary):
    p = rgb(primary)
    s = rgb(secondary)

    # Lampshade
    draw.polygon(
        [
            (340, 260),
            (680, 260),
            (610, 490),
            (410, 490)
        ],
        fill=p
    )

    draw.ellipse(
        (340, 235, 680, 290),
        fill=s
    )

    # Lamp stem
    draw.rounded_rectangle(
        (480, 475, 540, 650),
        radius=15,
        fill=s
    )

    # Lamp base
    draw.ellipse(
        (390, 625, 630, 700),
        fill=p
    )


def draw_mirror(draw, primary, secondary):
    p = rgb(primary)

    draw.rounded_rectangle(
        (280, 120, 745, 690),
        radius=110,
        fill=p
    )

    draw.rounded_rectangle(
        (320, 160, 705, 650),
        radius=85,
        fill=rgb("#D7E0DF")
    )

    draw.polygon(
        [
            (350, 210),
            (450, 180),
            (610, 500),
            (520, 560)
        ],
        fill=rgb("#EDF3F0")
    )

    draw.line(
        (330, 600, 690, 600),
        fill=rgb("#B6C5C1"),
        width=7
    )


def draw_basket(draw, primary, secondary):
    p = rgb(primary)
    s = rgb(secondary)

    # Handle
    draw.arc(
        (355, 240, 665, 540),
        180,
        360,
        fill=s,
        width=28
    )

    # Basket body
    draw.polygon(
        [
            (340, 430),
            (680, 430),
            (620, 720),
            (400, 720)
        ],
        fill=p
    )

    # Weaving pattern
    for y in range(465, 700, 38):
        draw.line(
            (375, y, 645, y),
            fill=s,
            width=9
        )

    for x in range(410, 650, 45):
        draw.line(
            (x, 440, x - 20, 700),
            fill=s,
            width=7
        )


def draw_shelf(draw, primary, secondary):
    p = rgb(primary)
    s = rgb(secondary)

    draw.rounded_rectangle(
        (300, 180, 720, 730),
        radius=22,
        fill=p
    )

    for y in (350, 530):
        draw.rounded_rectangle(
            (315, y, 705, y + 24),
            radius=8,
            fill=s
        )

    for x in (400, 520, 630):
        draw.rounded_rectangle(
            (x, 205, x + 20, 710),
            radius=8,
            fill=s
        )

    # Decorative objects on shelves
    draw.rounded_rectangle(
        (350, 265, 430, 340),
        radius=12,
        fill=rgb("#D9B994")
    )

    draw.ellipse(
        (550, 250, 660, 345),
        fill=rgb("#718A78")
    )

    draw.rounded_rectangle(
        (460, 440, 590, 520),
        radius=15,
        fill=rgb("#C69B70")
    )


def draw_furniture(draw, primary, secondary):
    p = rgb(primary)
    s = rgb(secondary)

    # Tabletop / seat
    draw.rounded_rectangle(
        (260, 390, 760, 490),
        radius=35,
        fill=p
    )

    # Legs
    for x in (320, 680):
        draw.rounded_rectangle(
            (x, 470, x + 45, 740),
            radius=12,
            fill=s
        )

    # Cushion-like central feature
    draw.rounded_rectangle(
        (390, 290, 630, 410),
        radius=35,
        fill=rgb("#C8AA8C")
    )


def draw_container(draw, primary, secondary):
    p = rgb(primary)
    s = rgb(secondary)

    draw.rounded_rectangle(
        (350, 300, 670, 710),
        radius=55,
        fill=p
    )

    draw.rounded_rectangle(
        (370, 255, 650, 330),
        radius=18,
        fill=s
    )

    draw.rounded_rectangle(
        (400, 370, 620, 625),
        radius=25,
        outline=rgb("#FFFFFF"),
        width=8
    )

    draw.line(
        (420, 450, 600, 450),
        fill=s,
        width=7
    )


# ==========================================
# PRODUCT IMAGE SELECTOR
# ==========================================

def render_product(product):
    product_id = str(product["id"])
    name = str(product.get("name", "Home Product"))
    category = str(product.get("category", "Home Decor"))

    image, primary, secondary = create_canvas(product_id)

    draw = ImageDraw.Draw(image)

    text = (name + " " + category).lower()

    if any(word in text for word in [
        "plant", "flower", "garden"
    ]):
        draw_plant(draw, primary, secondary)

    elif any(word in text for word in [
        "mirror"
    ]):
        draw_mirror(draw, primary, secondary)

    elif any(word in text for word in [
        "lamp", "light", "lighting"
    ]):
        draw_lamp(draw, primary, secondary)

    elif any(word in text for word in [
        "basket"
    ]):
        draw_basket(draw, primary, secondary)

    elif any(word in text for word in [
        "shelf", "bookcase", "bookshelf", "rack"
    ]):
        draw_shelf(draw, primary, secondary)

    elif any(word in text for word in [
        "vase", "pot", "flower"
    ]):
        draw_vase(draw, primary, secondary)

    elif any(word in text for word in [
        "sofa", "chair", "table", "furniture", "stool"
    ]):
        draw_furniture(draw, primary, secondary)

    elif any(word in text for word in [
        "container", "organizer", "storage", "box"
    ]):
        draw_container(draw, primary, secondary)

    elif category.lower() in [
        "furniture", "living room"
    ]:
        draw_furniture(draw, primary, secondary)

    elif category.lower() == "lighting":
        draw_lamp(draw, primary, secondary)

    elif category.lower() == "garden":
        draw_plant(draw, primary, secondary)

    elif category.lower() == "storage":
        draw_container(draw, primary, secondary)

    elif category.lower() == "kitchen":
        draw_container(draw, primary, secondary)

    elif category.lower() == "wall decor":
        draw_mirror(draw, primary, secondary)

    else:
        draw_vase(draw, primary, secondary)

    # Save as JPEG
    image = image.convert("RGB")

    output = io.BytesIO()

    image.save(
        output,
        format="JPEG",
        quality=92,
        optimize=True
    )

    return output.getvalue()


# ==========================================
# AWS HELPERS
# ==========================================

def object_exists(key):
    try:
        s3.head_object(
            Bucket=BUCKET_NAME,
            Key=key
        )
        return True

    except s3.exceptions.ClientError as error:
        status = error.response.get(
            "ResponseMetadata", {}
        ).get("HTTPStatusCode")

        if status == 404:
            return False

        raise


def get_products():
    products = []
    kwargs = {}

    while True:
        response = table.scan(**kwargs)

        products.extend(response.get("Items", []))

        last_key = response.get("LastEvaluatedKey")

        if not last_key:
            break

        kwargs["ExclusiveStartKey"] = last_key

    # Process products in ID order
    products.sort(
        key=lambda item: int(item["id"])
    )

    return products


def update_database(product_id, image_key):
    table.update_item(
        Key={"id": str(product_id)},
        UpdateExpression=(
            "SET image_key = :key, "
            "image_status = :status, "
            "image_model = :model, "
            "image_generated_at = :date"
        ),
        ExpressionAttributeValues={
            ":key": image_key,
            ":status": "completed",
            ":model": "Python Pillow",
            ":date": datetime.now(
                timezone.utc
            ).isoformat()
        }
    )


# ==========================================
# MAIN PIPELINE
# ==========================================

def main():
    products = get_products()

    completed = 0
    skipped = 0
    failed = 0

    print("=" * 60)
    print("HOMIE STORE - FREE IMAGE GENERATION")
    print("=" * 60)
    print("Products in database:", len(products))
    print("Maximum new images:", MAX_PRODUCTS)
    print("Image engine: Python Pillow")
    print("No paid API required")
    print("=" * 60)

    for position, product in enumerate(products, 1):

        if completed + failed >= MAX_PRODUCTS:
            break

        product_id = str(product["id"])
        name = product.get("name", "Unknown")

        image_key = f"products/{product_id}.jpg"

        print(
            f"\n[{position}/{len(products)}] {name}"
        )

        try:
            existing_key = product.get("image_key")

            if existing_key and object_exists(existing_key):
                skipped += 1
                print("Existing image found. Skipping.")
                continue

            image_bytes = render_product(product)

            # Save local backup
            local_file = (
                OUTPUT_FOLDER /
                f"product_{product_id}.jpg"
            )

            with open(local_file, "wb") as file:
                file.write(image_bytes)

            # Upload to private S3 bucket
            s3.put_object(
                Bucket=BUCKET_NAME,
                Key=image_key,
                Body=image_bytes,
                ContentType="image/jpeg"
            )

            # Update DynamoDB
            update_database(product_id, image_key)

            completed += 1

            print("Image generated successfully.")
            print("Local:", local_file)
            print("S3:", image_key)
            print("DynamoDB updated.")

        except Exception as error:
            failed += 1
            print("Product failed:", error)

    print("\n" + "=" * 60)
    print("GENERATION SUMMARY")
    print("=" * 60)
    print("New images generated:", completed)
    print("Existing images skipped:", skipped)
    print("Failed products:", failed)
    print("Local folder:", OUTPUT_FOLDER)
    print("=" * 60)


if __name__ == "__main__":
    main()
