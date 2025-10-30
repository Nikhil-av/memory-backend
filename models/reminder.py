from datetime import datetime, timezone
from bson import ObjectId

class Reminder:
    def __init__(self, db):
        self.collection = db.reminders
        self.collection.create_index("user_id")
        self.collection.create_index("due_date")