import random
import string
from datetime import datetime, timedelta, timezone
from bson import ObjectId

class OTPService:
    def __init__(self, db):
        self.db = db
        self.otp_collection = db.otp_codes
        
        # Create TTL index for auto-deletion of expired OTPs
        try:
            self.otp_collection.create_index("expires_at", expireAfterSeconds=0)
        except Exception as e:
            print(f"Note: TTL index already exists or error: {e}")
    
    @staticmethod
    def generate_otp(length=6):
        """Generate random 6-digit OTP"""
        return ''.join(random.choices(string.digits, k=length))
    
    def create_otp(self, email, purpose='verification'):
        """Create and store OTP"""
        otp = self.generate_otp()
        
        # ✅ Always use timezone-aware datetime
        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(minutes=10)
        
        # Delete any existing OTPs for this email and purpose
        self.otp_collection.delete_many({
            'email': email,
            'purpose': purpose
        })
        
        # Store new OTP
        otp_doc = {
            'email': email,
            'otp': otp,
            'purpose': purpose,
            'attempts': 0,
            'max_attempts': 5,
            'created_at': now,  # ✅ timezone-aware
            'expires_at': expires_at,  # ✅ timezone-aware
            'verified': False
        }
        
        self.otp_collection.insert_one(otp_doc)
        
        return otp
    
    def verify_otp(self, email, otp, purpose='verification'):
        """Verify OTP"""
        otp_doc = self.otp_collection.find_one({
            'email': email,
            'purpose': purpose,
            'verified': False
        })
        
        if not otp_doc:
            return {'success': False, 'error': 'No OTP found or already used'}
        
        # ✅ FIX: Handle both timezone-aware and timezone-naive datetimes
        now = datetime.now(timezone.utc)
        expires_at = otp_doc['expires_at']
        
        # Convert naive datetime to aware if needed
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        
        # Check if expired
        if now > expires_at:
            return {'success': False, 'error': 'OTP expired. Please request a new one.'}
        
        # Check max attempts
        if otp_doc['attempts'] >= otp_doc['max_attempts']:
            return {'success': False, 'error': 'Maximum attempts exceeded. Please request a new OTP.'}
        
        # Verify OTP
        if otp_doc['otp'] == otp:
            # Mark as verified
            self.otp_collection.update_one(
                {'_id': otp_doc['_id']},
                {'$set': {'verified': True}}
            )
            return {'success': True, 'message': 'OTP verified successfully'}
        else:
            # Increment attempts
            self.otp_collection.update_one(
                {'_id': otp_doc['_id']},
                {'$inc': {'attempts': 1}}
            )
            remaining = otp_doc['max_attempts'] - otp_doc['attempts'] - 1
            return {
                'success': False,
                'error': f'Invalid OTP. {remaining} attempts remaining.'
            }
    
    def delete_otp(self, email, purpose='verification'):
        """Delete OTP after successful use"""
        self.otp_collection.delete_many({
            'email': email,
            'purpose': purpose
        })
