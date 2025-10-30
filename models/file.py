from datetime import datetime, timezone
from bson import ObjectId

class File:
    def __init__(self, db):
        self.collection = db.files
        self.collection.create_index("user_id")