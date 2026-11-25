
from flask import Flask, jsonify, request
from flask_cors import CORS
from botocore.exceptions import ClientError
from dynamodb import table, generate_image_url

app = Flask(__name__)
CORS(app)


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "status": "success",
        "message": "HOMIE STORE API is running"
    })


@app.route("/api/products", methods=["GET"])
def get_products():
    try:
        # Read pagination settings
        limit = request.args.get("limit", default=20, type=int)
        limit = max(1, min(limit, 100))

        last_key = request.args.get("last_key")

        # Read optional filters
        search = request.args.get("search", "").strip().lower()
        category = request.args.get("category", "").strip().lower()

        # Retrieve products from DynamoDB
        scan_arguments = {
            "Limit": limit
        }

        if last_key:
            scan_arguments["ExclusiveStartKey"] = {
                "id": last_key
            }

        response = table.scan(**scan_arguments)

        products = response.get("Items", [])

        # Apply search and category filters
        if search:
            products = [
                product for product in products
                if search in product.get("name", "").lower()
                or search in product.get("description", "").lower()
            ]

        if category:
            products = [
                product for product in products
                if product.get("category", "").lower() == category
            ]

        # Generate temporary private S3 image URLs
        for product in products:
            image_key = product.get("image_key")

            if image_key:
                product["image_url"] = generate_image_url(image_key)
            else:
                product["image_url"] = None

        # Get the next pagination key
        next_key = response.get("LastEvaluatedKey")

        return jsonify({
            "status": "success",
            "count": len(products),
            "products": products,
            "last_key": next_key.get("id") if next_key else None,
            "has_more": next_key is not None
        }), 200

    except ClientError as error:
        print("DynamoDB error:", error)

        return jsonify({
            "status": "error",
            "message": "Unable to retrieve products"
        }), 500

    except Exception as error:
        print("API error:", error)

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500


@app.route("/api/health", methods=["GET"])
def health():
    try:
        table.table_status

        return jsonify({
            "status": "healthy",
            "database": "connected",
            "service": "HOMIE STORE"
        }), 200

    except Exception as error:
        return jsonify({
            "status": "unhealthy",
            "database": "disconnected",
            "error": str(error)
        }), 500


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )
