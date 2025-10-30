from flask import Blueprint, request, jsonify, current_app
from utils.auth_helper import token_required

reminders_bp = Blueprint('reminders', __name__)

@reminders_bp.route('/', methods=['GET'])
@token_required
def get_reminders():
    return jsonify({'message': 'Reminders endpoint - implement as needed'}), 200