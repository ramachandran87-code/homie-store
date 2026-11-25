
from dynamodb import table

# Keep the original 8 products.
# Generate products with IDs 9 to 1000.

categories = {
    "Home Decor": [
        "Ceramic Vase", "Decorative Bowl", "Wall Hanging",
        "Photo Frame", "Artificial Bonsai", "Decorative Tray",
        "Table Centerpiece", "Candle Holder", "Showpiece",
        "Decorative Sculpture", "Indoor Planter", "Wooden Figurine",
        "Decorative Clock", "Flower Pot", "Miniature House",
        "Decorative Basket"
    ],
    "Living Room": [
        "Sofa Cushion", "Throw Pillow", "Blanket",
        "Sofa Cover", "Coffee Table Mat", "Curtain Panel",
        "Floor Cushion", "Footstool Cover", "Door Mat",
        "Living Room Rug", "Armrest Cover", "Table Runner",
        "Storage Basket", "Magazine Holder", "Ottoman Cover",
        "Decorative Pillow"
    ],
    "Kitchen": [
        "Storage Container", "Spice Rack", "Kitchen Jar",
        "Dish Rack", "Cutlery Holder", "Food Storage Box",
        "Water Bottle", "Lunch Box", "Serving Tray",
        "Kitchen Towel", "Fruit Basket", "Utensil Holder",
        "Measuring Cup", "Cooking Spoon", "Plate Set",
        "Kitchen Organizer Box"
    ],
    "Wall Decor": [
        "Wall Art", "Canvas Print", "Wall Sticker",
        "Photo Collage", "Wall Panel", "Decorative Sign",
        "Metal Wall Art", "Wooden Wall Art", "Wall Shelf",
        "Wall Poster", "Wall Frame", "Wall Mirror",
        "Decorative Plaque", "Wall Decoration Set",
        "Wall Accent", "Wall Sculpture"
    ],
    "Lighting": [
        "Table Lamp", "Bedside Lamp", "LED Night Light",
        "Decorative Lantern", "Pendant Light", "Desk Lamp",
        "Floor Lamp", "LED Strip Light", "Night Lamp",
        "Reading Light", "Decorative Light", "Wall Light",
        "Ambient Lamp", "Mini Lamp", "LED Candle",
        "Decorative Lantern Set"
    ],
    "Furniture": [
        "Side Table", "Storage Stool", "Wooden Shelf",
        "Small Bookshelf", "Folding Table", "Shoe Rack",
        "Storage Cabinet", "Bedside Table", "Wall Shelf Unit",
        "Display Stand", "Compact Organizer", "Wooden Bench",
        "Storage Rack", "Corner Shelf", "Plant Stand",
        "Multipurpose Stand"
    ],
    "Garden": [
        "Garden Planter", "Plant Pot", "Watering Can",
        "Garden Decor", "Plant Stand", "Hanging Planter",
        "Garden Basket", "Seed Storage Box", "Garden Ornament",
        "Decorative Pebbles", "Garden Tool Set", "Plant Support",
        "Outdoor Lantern", "Garden Sign", "Mini Garden Pot",
        "Decorative Planter"
    ],
    "Storage": [
        "Storage Box", "Clothes Organizer", "Drawer Organizer",
        "Laundry Basket", "Storage Bin", "Shoe Organizer",
        "Desk Organizer", "Closet Organizer", "Foldable Basket",
        "Storage Tray", "Multi-purpose Box", "Shelf Organizer",
        "Plastic Container", "Fabric Storage Bag",
        "Underbed Organizer", "Stackable Storage Box"
    ]
}

styles = [
    "Modern", "Classic", "Premium", "Elegant",
    "Minimalist", "Stylish", "Traditional", "Compact",
    "Luxury", "Beautiful", "Creative", "Colorful",
    "Contemporary", "Vintage", "Decorative", "Smart"
]

products = []
category_names = list(categories.keys())
category_counts = {category: 0 for category in category_names}

for product_id in range(9, 1001):
    category_index = (product_id - 9) % len(category_names)
    category = category_names[category_index]

    position = category_counts[category]
    category_counts[category] += 1

    product_types = categories[category]
    product_type = product_types[position % len(product_types)]
    style = styles[(position // len(product_types)) % len(styles)]

    product = {
        "id": str(product_id),
        "name": f"{style} {product_type}",
        "category": category,
        "description": (
            f"{style} {product_type.lower()} "
            f"designed to enhance your {category.lower()}."
        ),
        "price": 100
    }

    products.append(product)

print(f"Preparing {len(products)} new products...")

# Insert products into DynamoDB in batches.
with table.batch_writer() as batch:
    for product in products:
        batch.put_item(Item=product)

print("Successfully inserted products with IDs 9 to 1000!")
print("Original products with IDs 1 to 8 are preserved.")
print("All products have a price of Rs. 100.")
