
from dynamodb import table

products = [
    {
        "id": "1",
        "name": "Artificial Green Plant",
        "category": "Home Decor",
        "description": "Beautiful artificial green plant for home decoration.",
        "price": 100
    },
    {
        "id": "2",
        "name": "Decorative Vase",
        "category": "Home Decor",
        "description": "Elegant vase for your living space.",
        "price": 100
    },
    {
        "id": "3",
        "name": "Cushion Cover",
        "category": "Living Room",
        "description": "Stylish cushion cover for your sofa.",
        "price": 100
    },
    {
        "id": "4",
        "name": "Table Decoration",
        "category": "Living Room",
        "description": "Beautiful decorative item for your table.",
        "price": 100
    },
    {
        "id": "5",
        "name": "Kitchen Organizer",
        "category": "Kitchen",
        "description": "Useful organizer for kitchen storage.",
        "price": 100
    },
    {
        "id": "6",
        "name": "Wall Decoration",
        "category": "Wall Decor",
        "description": "Attractive decoration for your walls.",
        "price": 100
    },
    {
        "id": "7",
        "name": "Decorative Lamp",
        "category": "Lighting",
        "description": "Decorative lamp for a warm atmosphere.",
        "price": 100
    },
    {
        "id": "8",
        "name": "Flower Decoration",
        "category": "Home Decor",
        "description": "Colorful floral decoration.",
        "price": 100
    }
]

for product in products:
    table.put_item(Item=product)
    print(f"Inserted: {product['name']}")

print("\nAll 8 products inserted successfully!")
