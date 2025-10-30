from flask import Blueprint, request, jsonify, current_app
from utils.auth_helper import token_required
from models.user import User

users_bp = Blueprint('users', __name__)

@users_bp.route('/me', methods=['GET'])
@token_required
def get_current_user():
    try:
        user_model = User(current_app.db)
        
        # ❌ Wrong method name
        # user = user_model.get_user_by_id(request.user_id)
        
        # ✅ Correct method name
        user = user_model.find_by_id(request.user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        # Remove password
        user.pop('password', None)
        
        # Serialize user (convert ObjectId and datetime to strings)
        user_response = {
            '_id': str(user['_id']),
            'username': user.get('username', ''),
            'email': user.get('email', ''),
            'first_name': user.get('first_name', ''),
            'last_name': user.get('last_name', ''),
            'email_verified': user.get('email_verified', False),
            'subscription': user.get('subscription', {}),
            'stats': user.get('stats', {}),
            'created_at': user.get('created_at').isoformat() if user.get('created_at') else None
        }

        return jsonify({'user': user_response}), 200

    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': 'Failed to get user profile', 'details': str(e)}), 500
