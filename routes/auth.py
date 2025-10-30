from flask import Blueprint, request, jsonify, current_app
from models.user import User
from utils.auth_helper import AuthHelper
from utils.email_service import EmailService
from utils.otp_service import OTPService
import bcrypt
from datetime import datetime, timedelta, timezone

auth_bp = Blueprint('auth', __name__)

def get_user_model():
    return User(current_app.db)

def get_otp_service():
    return OTPService(current_app.db)
@auth_bp.before_request
def log_request():
    print(f"🔵 AUTH Request: {request.method} {request.path}")
    print(f"🔵 Headers: {dict(request.headers)}")
    print(f"🔵 Body: {request.get_data(as_text=True)}")
# ============================================
# 1. SEND OTP (Registration - Step 1)
# ============================================
@auth_bp.route('/send-otp', methods=['POST'])
def send_otp():
    """Send OTP for email verification (before registration)"""
    try:
        print("calling request ")
        data = request.get_json()
        print(data)
        email = data.get('email', '').strip().lower()
        print(email)
        
        if not email:
            return jsonify({'error': 'Email is required'}), 400
        
        # Check if email already exists and is verified
        user_model = get_user_model()
        existing_user = user_model.find_by_email(email)
        
        if existing_user and existing_user.get('email_verified'):
            return jsonify({'error': 'Email already registered'}), 400
        
        # Generate and send OTP
        otp_service = get_otp_service()
        otp = otp_service.create_otp(email, purpose='verification')
        
        email_result = EmailService.send_otp_email(email, otp, purpose='verification')
        
        if email_result['success']:
            return jsonify({
                'message': 'OTP sent successfully to your email',
                'email': email
            }), 200
        else:
            return jsonify({'error': 'Failed to send OTP email'}), 500
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ============================================
# 2. VERIFY OTP & REGISTER (Registration - Step 2)
# ============================================
@auth_bp.route('/register', methods=['POST'])
def register():
    """Verify OTP and register user"""
    try:
        data = request.get_json()
        
        # Get data
        email = data.get('email', '').strip().lower()
        otp = data.get('otp', '').strip()
        username = data.get('username', '').strip()
        password = data.get('password', '').strip()
        first_name = data.get('first_name', '').strip()
        last_name = data.get('last_name', '').strip()
        
        # Validate required fields
        if not all([email, otp, username, password]):
            return jsonify({'error': 'Email, OTP, username, and password are required'}), 400
        
        # Verify OTP
        otp_service = get_otp_service()
        otp_result = otp_service.verify_otp(email, otp, purpose='verification')
        
        if not otp_result['success']:
            return jsonify({'error': otp_result['error']}), 400
        
        # Check if user already exists
        user_model = get_user_model()
        
        if user_model.find_by_email(email):
            return jsonify({'error': 'Email already registered'}), 400
        
        if user_model.find_by_username(username):
            return jsonify({'error': 'Username already taken'}), 400
        
        # Hash password
        password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        
        # Create user
        user_data = {
            'username': username,
            'email': email,
            'password': password_hash,
            'first_name': first_name,
            'last_name': last_name
        }
        
        user = user_model.create_user(user_data)
        
        # Mark email as verified
        user_model.verify_email(email)
        
        # Delete used OTP
        otp_service.delete_otp(email, purpose='verification')
        
        # Send welcome email
        EmailService.send_welcome_email(email, username)
        
        # Generate tokens
        tokens = AuthHelper.generate_tokens(str(user['_id']))
        
        # Remove password from response
        user.pop('password', None)
        
        return jsonify({
            'message': 'Registration successful',
            'user': {
                '_id': str(user['_id']),
                'username': user['username'],
                'email': user['email'],
                'first_name': user.get('first_name', ''),
                'last_name': user.get('last_name', ''),
                'email_verified': True,
                'subscription': user.get('subscription', {})
            },
            'tokens': tokens
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ============================================
# 3. RESEND OTP
# ============================================
@auth_bp.route('/resend-otp', methods=['POST'])
def resend_otp():
    """Resend OTP"""
    try:
        data = request.get_json()
        email = data.get('email', '').strip().lower()
        purpose = data.get('purpose', 'verification')  # 'verification' or 'password_reset'
        
        if not email:
            return jsonify({'error': 'Email is required'}), 400
        
        # Generate new OTP
        otp_service = get_otp_service()
        otp = otp_service.create_otp(email, purpose=purpose)
        
        # Send email
        email_result = EmailService.send_otp_email(email, otp, purpose=purpose)
        
        if email_result['success']:
            return jsonify({
                'message': 'OTP resent successfully',
                'email': email
            }), 200
        else:
            return jsonify({'error': 'Failed to send OTP'}), 500
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ============================================
# 4. LOGIN
# ============================================
@auth_bp.route('/login', methods=['POST'])
def login():
    """Login user"""
    try:
        data = request.get_json()
        email_or_username = data.get('email') or data.get('username')
        password = data.get('password')
        
        if not email_or_username or not password:
            return jsonify({'error': 'Email/username and password are required'}), 400
        
        user_model = get_user_model()
        
        # Find user by email or username
        user = user_model.find_by_email(email_or_username)
        if not user:
            user = user_model.find_by_username(email_or_username)
        
        if not user:
            return jsonify({'error': 'Invalid credentials'}), 401
        
        # Check if email is verified
        if not user.get('email_verified', False):
            return jsonify({
                'error': 'Email not verified. Please verify your email first.',
                'email_verified': False
            }), 403
        
        # Verify password
        if not bcrypt.checkpw(password.encode('utf-8'), user['password']):
            return jsonify({'error': 'Invalid credentials'}), 401
        
        # Generate tokens
        tokens = AuthHelper.generate_tokens(str(user['_id']))
        
        # Update last login
        user_model.collection.update_one(
            {'_id': user['_id']},
            {'$set': {'stats.last_login': datetime.now(timezone.utc)}}
        )
        
        # Remove password from response
        user.pop('password', None)
        
        return jsonify({
            'message': 'Login successful',
            'user': {
                '_id': str(user['_id']),
                'username': user['username'],
                'email': user['email'],
                'first_name': user.get('first_name', ''),
                'last_name': user.get('last_name', ''),
                'email_verified': user.get('email_verified', False),
                'subscription': user.get('subscription', {}),
                'stats': user.get('stats', {})
            },
            'tokens': tokens
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ============================================
# 5. FORGOT PASSWORD - SEND OTP
# ============================================
@auth_bp.route('/forgot-password', methods=['POST'])
def forgot_password():
    """Send OTP for password reset"""
    try:
        data = request.get_json()
        email = data.get('email', '').strip().lower()
        
        if not email:
            return jsonify({'error': 'Email is required'}), 400
        
        # Check if user exists
        user_model = get_user_model()
        user = user_model.find_by_email(email)
        
        if not user:
            # Don't reveal if email exists or not (security)
            return jsonify({
                'message': 'If this email is registered, you will receive a password reset code.'
            }), 200
        
        # Generate and send OTP
        otp_service = get_otp_service()
        otp = otp_service.create_otp(email, purpose='password_reset')
        
        email_result = EmailService.send_otp_email(email, otp, purpose='password_reset')
        
        return jsonify({
            'message': 'Password reset code sent to your email',
            'email': email
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ============================================
# 6. VERIFY OTP FOR PASSWORD RESET
# ============================================
@auth_bp.route('/verify-reset-otp', methods=['POST'])
def verify_reset_otp():
    """Verify OTP for password reset"""
    try:
        data = request.get_json()
        email = data.get('email', '').strip().lower()
        otp = data.get('otp', '').strip()
        
        if not email or not otp:
            return jsonify({'error': 'Email and OTP are required'}), 400
        
        # Verify OTP
        otp_service = get_otp_service()
        otp_result = otp_service.verify_otp(email, otp, purpose='password_reset')
        
        if not otp_result['success']:
            return jsonify({'error': otp_result['error']}), 400
        
        return jsonify({
            'message': 'OTP verified successfully',
            'verified': True
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ============================================
# 7. RESET PASSWORD
# ============================================
@auth_bp.route('/reset-password', methods=['POST'])
def reset_password():
    """Reset password after OTP verification"""
    try:
        data = request.get_json()
        email = data.get('email', '').strip().lower()
        otp = data.get('otp', '').strip()
        new_password = data.get('new_password', '').strip()
        
        if not all([email, otp, new_password]):
            return jsonify({'error': 'Email, OTP, and new password are required'}), 400
        
        # Verify OTP again (for security)
        otp_service = get_otp_service()
        otp_doc = otp_service.otp_collection.find_one({
            'email': email,
            'otp': otp,
            'purpose': 'password_reset',
            'verified': True
        })
        
        if not otp_doc:
            return jsonify({'error': 'Invalid or unverified OTP'}), 400
        
        # Hash new password
        new_password_hash = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt())
        
        # Update password
        user_model = get_user_model()
        success = user_model.update_password(email, new_password_hash)
        
        if not success:
            return jsonify({'error': 'Failed to update password'}), 500
        
        # Delete used OTP
        otp_service.delete_otp(email, purpose='password_reset')
        
        # Send confirmation email
        user = user_model.find_by_email(email)
        EmailService.send_password_changed_email(email, user.get('username', ''))
        
        return jsonify({
            'message': 'Password reset successfully',
            'success': True
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ============================================
# 8. GET USER PROFILE (Protected)
# ============================================
from utils.auth_helper import token_required

@auth_bp.route('/profile', methods=['GET'])
@token_required
def get_profile():
    """Get current user profile"""
    try:
        user_model = get_user_model()
        user = user_model.find_by_id(request.user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        user.pop('password', None)
        
        return jsonify({
            'user': {
                '_id': str(user['_id']),
                'username': user['username'],
                'email': user['email'],
                'first_name': user.get('first_name', ''),
                'last_name': user.get('last_name', ''),
                'email_verified': user.get('email_verified', False),
                'subscription': user.get('subscription', {}),
                'stats': user.get('stats', {}),
                'created_at': user.get('created_at').isoformat() if user.get('created_at') else None
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
