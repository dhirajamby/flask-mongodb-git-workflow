from flask import Flask, render_template
from flask import Flask, jsonify, render_template, request, redirect, url_for
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from dotenv import load_dotenv
from pathlib import Path
import os
import json

# Load environment variables
load_dotenv(Path(__file__).parent / ".env")

app = Flask(__name__)

# Connect to MongoDB Atlas
mongo_uri = os.getenv("MONGO_URI")

client = None
collection = None
todo_collection = None

try:
    client = MongoClient(
        mongo_uri,
        serverSelectionTimeoutMS=10000
    )

    client.admin.command("ping")

    db = client["flask_database"]
    collection = db["form_submissions"]
    todo_collection = db["todo_items"]

    print("MongoDB Atlas connected successfully!")


except Exception as error:
    print("MongoDB connection failed:", error)

    if client:
        client.close()

    client = None
    collection = None
    todo_collection = None


# TASK 1: JSON API
@app.route("/api", methods=["GET"])
def api():

    try:
        file_path = Path(__file__).parent / "data.json"

        with open(file_path, "r") as file:
            data = json.load(file)

        return jsonify(data), 200

    except (OSError, json.JSONDecodeError) as error:

        return jsonify({
            "error": str(error)
        }), 500


# FRONTEND FORM
@app.route("/", methods=["GET"])
def home():

    return render_template("index.html")


# TASK 2: SUBMIT FORM DATA TO MONGODB
@app.route("/submit", methods=["POST"])
def submit():

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    message = request.form.get("message", "").strip()

    # Validate form fields
    if not name or not email or not message:

        return render_template(
            "index.html",
            error="All fields are required.",
            name=name,
            email=email,
            message=message
        ), 400

    # Check database connection
    if collection is None:

        return render_template(
            "index.html",
            error="Database connection unavailable. Please try again.",
            name=name,
            email=email,
            message=message
        ), 503

    try:

        form_data = {
            "name": name,
            "email": email,
            "message": message
        }

        # Insert document into MongoDB
        collection.insert_one(form_data)

        # Redirect after successful insertion
        return redirect(url_for("success"))

    except PyMongoError:

        return render_template(
            "index.html",
            error="Unable to save data. Please try again.",
            name=name,
            email=email,
            message=message
        ), 500


# SUCCESS PAGE
@app.route("/success", methods=["GET"])
def success():

    return render_template("success.html")

@app.route("/todo", methods=["GET"])
def todo():
    return render_template("todo.html")

@app.route("/records")
def records():
    if collection is None:
        return render_template(
            "records.html",
            records=[],
            db_error="Unable to connect to MongoDB Atlas."
        )

    records = list(collection.find().sort("_id", -1))

    for record in records:
        record["submitted_at"] = record["_id"].generation_time

    return render_template(
        "records.html",
        records=records,
        db_error=None
    )


@app.route("/submittodoitem", methods=["POST"])
def submittodoitem():

    item_name = request.form.get("itemName", "").strip()
    item_description = request.form.get("itemDescription", "").strip()

    # Validate submitted information
    if not item_name or not item_description:
        return jsonify({
            "error": "Both Item Name and Item Description are required."
        }), 400

    # Check MongoDB connection
    if todo_collection is None:
        return jsonify({
            "error": "MongoDB connection is unavailable."
        }), 503

    try:
        todo_collection.insert_one({
            "itemName": item_name,
            "itemDescription": item_description
        })

        return jsonify({
            "message": "To-Do item saved successfully!"
        }), 201

    except PyMongoError:
        app.logger.exception("Unable to save To-Do item")
        return jsonify({
            "error": "Unable to save To-Do item."
        }), 500

if __name__ == "__main__":
    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000
    )

