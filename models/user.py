from datetime import datetime, timezone
from bson import ObjectId
import bcrypt

class User:
    def __init__(self, db):
        self.collection = db.users
        self.create_indexes()
    
    def create_indexes(self):
        """Create indexes for better performance"""
        try:
            self.collection.create_index('email', unique=True)
            self.collection.create_index('username', unique=True)
            self.collection.create_index('created_at')
        except Exception as e:
            print(f"Note: Indexes already exist or error: {e}")
    
    def create_user(self, user_data):
        """Create new user (unverified initially)"""
        now = datetime.now(timezone.utc)  # ✅ timezone-aware
        
        user_doc = {
            'username': user_data.get('username'),
            'email': user_data.get('email').lower(),
            'password': user_data.get('password'),  # Already hashed
            'first_name': user_data.get('first_name', ''),
            'last_name': user_data.get('last_name', ''),
            'phone': user_data.get('phone', ''),
            
            # Email verification
            'email_verified': False,
            'email_verified_at': None,
            
            'features': ['basic_reminders', 'file_storage'],
            'subscription': {
                'type': 'free',
                'started_at': now,  # ✅ timezone-aware
                'expires_at': None,
                'features_limit': {
                    'reminders': 50,
                    'file_storage_mb': 100,
                    'files_count': 20
                }
            },
            'settings': {
                'theme': 'light',
                'language': 'en',
                'notifications': True,
                'timezone': 'UTC'
            },
            'stats': {
                'total_reminders': 0,
                'total_files': 0,
                'storage_used_mb': 0,
                'last_login': None
            },
            'created_at': now,  # ✅ timezone-aware
            'updated_at': now   # ✅ timezone-aware
        }
        
        result = self.collection.insert_one(user_doc)
        user_doc['_id'] = result.inserted_id
        return user_doc
    
    def verify_email(self, email):
        """Mark email as verified"""
        now = datetime.now(timezone.utc)  # ✅ timezone-aware
        
        result = self.collection.update_one(
            {'email': email.lower()},
            {
                '$set': {
                    'email_verified': True,
                    'email_verified_at': now,  # ✅ timezone-aware
                    'updated_at': now  # ✅ timezone-aware
                }
            }
        )
        return result.modified_count > 0
    
    def update_password(self, email, new_password_hash):
        """Update user password"""
        now = datetime.now(timezone.utc)  # ✅ timezone-aware
        
        result = self.collection.update_one(
            {'email': email.lower()},
            {
                '$set': {
                    'password': new_password_hash,
                    'updated_at': now  # ✅ timezone-aware
                }
            }
        )
        return result.modified_count > 0
    
    def find_by_email(self, email):
        """Find user by email"""
        return self.collection.find_one({'email': email.lower()})
    
    def find_by_username(self, username):
        """Find user by username"""
        return self.collection.find_one({'username': username})
    
    def find_by_id(self, user_id):
        """Find user by ID"""
        return self.collection.find_one({'_id': ObjectId(user_id)})
