from flask import Blueprint, request, jsonify, current_app
from utils.auth_helper import token_required
from utils.cloudinary_helper import CloudinaryHelper
from models.enhanced_file import EnhancedFile
from bson import ObjectId
from datetime import datetime, timedelta, timezone

files_bp = Blueprint('files', __name__)

@files_bp.route('/', methods=['GET'])
@token_required
def get_user_files():
    """Get user files with basic filtering"""
    try:
        db = current_app.db

        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 10, type=int), 100)

        skip = (page - 1) * per_page

        files_cursor = db.files.find({
            'user_id': ObjectId(request.user_id),
            'is_deleted': False
        }).sort('created_at', -1).skip(skip).limit(per_page)

        files_list = []
        for file_doc in files_cursor:
            file_doc['_id'] = str(file_doc['_id'])
            file_doc['user_id'] = str(file_doc['user_id'])
            files_list.append(file_doc)

        total = db.files.count_documents({
            'user_id': ObjectId(request.user_id),
            'is_deleted': False
        })

        return jsonify({
            'files': files_list,
            'total': total,
            'page': page,
            'per_page': per_page,
            'pages': (total + per_page - 1) // per_page
        }), 200

    except Exception as e:
        return jsonify({'error': 'Failed to get files', 'details': str(e)}), 500

@files_bp.route('/<file_id>', methods=['GET'])
@token_required
def get_file(file_id):
    """Get specific file"""
    try:
        db = current_app.db

        file_doc = db.files.find_one({
            '_id': ObjectId(file_id),
            'user_id': ObjectId(request.user_id),
            'is_deleted': False
        })

        if not file_doc:
            return jsonify({'error': 'File not found'}), 404

        file_doc['_id'] = str(file_doc['_id'])
        file_doc['user_id'] = str(file_doc['user_id'])

        return jsonify({'file': file_doc}), 200

    except Exception as e:
        return jsonify({'error': 'Failed to get file', 'details': str(e)}), 500

@files_bp.route('/<file_id>', methods=['DELETE'])
@token_required
def delete_file(file_id):
    """Delete file (soft delete)"""
    try:
        db = current_app.db

        result = db.files.update_one(
            {
                '_id': ObjectId(file_id),
                'user_id': ObjectId(request.user_id)
            },
            {
                '$set': {
                    'is_deleted': True,
                    'deleted_at': datetime.now(timezone.utc)
                }
            }
        )

        if result.modified_count == 0:
            return jsonify({'error': 'File not found'}), 404

        return jsonify({'message': 'File deleted successfully'}), 200

    except Exception as e:
        return jsonify({'error': 'Failed to delete file', 'details': str(e)}), 500