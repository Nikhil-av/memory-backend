from pymongo import MongoClient
import logging

class DatabaseHelper:
    def __init__(self, mongo_uri, db_name):
        self.client = MongoClient(mongo_uri)
        self.db = self.client[db_name]
        print(f"✅ Connected to MongoDB: {db_name}")

    def get_collection(self, collection_name):
        return self.db[collection_name]

    def create_indexes(self):
        # Users indexes
        self.db.users.create_index("email", unique=True)
        self.db.users.create_index("username", unique=True)

        # Files indexes
        self.db.files.create_index("user_id")
        self.db.files.create_index([("user_id", 1), ("is_deleted", 1)])
        self.db.files.create_index([
            ("display_name", "text"),
            ("description", "text"),
            ("full_text_content.text", "text"),
            ("tags", "text")
        ])

        # Reminders indexes
        self.db.reminders.create_index("user_id")
        self.db.reminders.create_index("due_date")

        print("✅ Database indexes created")

    def health_check(self):
        try:
            self.client.admin.command('ismaster')
            return {'status': 'healthy'}
        except Exception as e:
            return {'status': 'unhealthy', 'error': str(e)}