# In routes/users.py or create a new routes/account.py

from flask import Blueprint, request, jsonify, current_app
from utils.auth_helper import token_required
from utils.cloudinary_helper import CloudinaryHelper
from bson import ObjectId
from datetime import datetime, timezone

account_bp = Blueprint('account', __name__)

@account_bp.route('/delete-all-data', methods=['GET'])
@token_required
def delete_all_user_data():
    """Delete all user files and data, but keep account active"""
    try:
        db = current_app.db
        user_id = ObjectId(request.user_id)
        cloudinary_helper = CloudinaryHelper(
            current_app.config['CLOUDINARY_CLOUD_NAME'],
            current_app.config['CLOUDINARY_API_KEY'],
            current_app.config['CLOUDINARY_API_SECRET']
        )
        
        # 1. Get all user files for Cloudinary deletion
        files = list(db.files.find({'user_id': user_id}))
        
        # 2. Delete from Cloudinary
        deleted_count = 0
        for file_doc in files:
            public_id = file_doc.get('cloudinary', {}).get('public_id')
            if public_id:
                try:
                    cloudinary_helper.delete_file(public_id)
                    deleted_count += 1
                except Exception as e:
                    print(f"Failed to delete from Cloudinary: {public_id}, {str(e)}")
        
        # 3. Delete file chunks (for large files)
        chunks_deleted = db.file_chunks.delete_many({'user_id': user_id})
        
        # 4. Delete all files from MongoDB
        files_deleted = db.files.delete_many({'user_id': user_id})
        
        # 5. Reset user statistics
        db.users.update_one(
            {'_id': user_id},
            {
                '$set': {
                    'stats.total_files': 0,
                    'stats.storage_used_mb': 0,
                    'updated_at': datetime.now(timezone.utc)
                }
            }
        )
        
        return jsonify({
            'message': 'All user data deleted successfully',
            'account_status': 'active',
            'data_deleted': {
                'files': files_deleted.deleted_count,
                'file_chunks': chunks_deleted.deleted_count,
                'cloudinary_files': deleted_count
            }
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Failed to delete user data',
            'details': str(e)
        }), 500
@account_bp.route('/delete-account', methods=['GET'])
@token_required
def delete_account():
    """Permanently delete user account and all associated data"""
    try:
        db = current_app.db
        user_id = ObjectId(request.user_id)
        cloudinary_helper = CloudinaryHelper(
            current_app.config['CLOUDINARY_CLOUD_NAME'],
            current_app.config['CLOUDINARY_API_KEY'],
            current_app.config['CLOUDINARY_API_SECRET']
        )
        
        # 1. Get user email for confirmation
        user = db.users.find_one({'_id': user_id})
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        user_email = user.get('email', 'Unknown')
        
        # 2. Delete all files from Cloudinary
        files = list(db.files.find({'user_id': user_id}))
        cloudinary_deleted = 0
        for file_doc in files:
            public_id = file_doc.get('cloudinary', {}).get('public_id')
            if public_id:
                try:
                    cloudinary_helper.delete_file(public_id)
                    cloudinary_deleted += 1
                except Exception as e:
                    print(f"Cloudinary deletion error: {str(e)}")
        
        # 3. Delete file chunks
        chunks_result = db.file_chunks.delete_many({'user_id': user_id})
        
        # 4. Delete all files
        files_result = db.files.delete_many({'user_id': user_id})
        
        # 5. Delete user account
        user_result = db.users.delete_one({'_id': user_id})
        
        # 6. Invalidate any active sessions/tokens if using JWT blacklist
        # (Optional: Add token to blacklist collection)
        
        return jsonify({
            'message': 'Account permanently deleted',
            'user_email': user_email,
            'deletion_summary': {
                'user_account': user_result.deleted_count,
                'files': files_result.deleted_count,
                'file_chunks': chunks_result.deleted_count,
                'cloudinary_files': cloudinary_deleted
            },
            'note': 'All data has been permanently removed from our systems'
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Account deletion failed',
            'details': str(e)
        }), 500
@account_bp.route('/privacy-policy', methods=['GET'])
def get_privacy_policy():
    """Get privacy policy document - public endpoint"""
    
    policy = {
        "title": "Privacy Policy for Memory",
        "effective_date": "October 28, 2025",
        "last_updated": "October 28, 2025",
        "sections": [
            {
                "section": "1. Information We Collect",
                "content": {
                    "personal_information": {
                        "account_info": "When you register, we collect your name, username, and email address. Your password is encrypted (hashed) and we never store it in plain text.",
                        "authentication": "We use email-based One-Time Passwords (OTPs) for account verification and password resets."
                    },
                    "user_content": {
                        "files": "Documents (PDF, DOCX, etc.), images (JPG, PNG, etc.), spreadsheets, presentations, and other file formats you choose to upload.",
                        "text_notes": "Any free-form text you input directly into the app.",
                        "metadata": "The actual content within your files, as well as metadata you provide such as display names, descriptions, and tags."
                    },
                    "automatically_collected": {
                        "usage_data": "We may collect anonymous data about how you interact with our App, such as features used and session duration.",
                        "device_info": "We may collect basic information about your mobile device, such as the device model and operating system version."
                    }
                }
            },
            {
                "section": "2. How We Use Your Information",
                "purposes": [
                    "To Provide and Maintain the Service: To create your account, authenticate you, and provide the core functionality of the App.",
                    "To Power AI Features: The content of your uploaded files and notes is used to enable intelligent search, generate AI-powered summaries, and provide conversational answers to your queries.",
                    "To Manage Your Account: To send you OTPs for verification, handle password resets, and communicate important service-related notices.",
                    "To Improve Our App: To understand how users interact with our service and to make improvements to the user experience."
                ]
            },
            {
                "section": "3. Information Sharing and Disclosure",
                "note": "Your privacy is paramount. We do not sell your personal data.",
                "third_parties": [
                    {
                        "service": "OpenAI, L.L.C.",
                        "purpose": "The content of your uploaded files and text notes is sent to OpenAI's API for processing. This is necessary to generate summaries, create embeddings for search, and provide AI-generated answers. We do not use this data to train OpenAI's models.",
                        "privacy_policy": "https://openai.com/policies/privacy-policy"
                    },
                    {
                        "service": "Cloudinary Ltd.",
                        "purpose": "Your uploaded files are stored securely on Cloudinary's cloud infrastructure.",
                        "privacy_policy": "https://cloudinary.com/privacy"
                    }
                ],
                "legal": "We may disclose your information if required to do so by law or in response to valid requests by public authorities."
            },
            {
                "section": "4. Data Storage and Security",
                "measures": [
                    "User passwords are encrypted using strong hashing algorithms.",
                    "All communication between the App and our servers is encrypted using Transport Layer Security (TLS).",
                    "Your files are stored in a secure cloud environment."
                ]
            },
            {
                "section": "5. Data Retention and Deletion",
                "policy": "We retain your information for as long as your account is active. You have the right to delete individual files or your entire account at any time through the App. Upon account deletion, all your personal information and uploaded content will be permanently deleted from our active databases within a reasonable timeframe (e.g., 30 days)."
            },
            {
                "section": "6. Children's Privacy",
                "policy": "Our service is not intended for use by children under the age of 13. We do not knowingly collect personally identifiable information from children under 13."
            },
            {
                "section": "7. Changes to This Privacy Policy",
                "policy": "We may update our Privacy Policy from time to time. We will notify you of any changes by posting the new Privacy Policy within the App."
            },
            {
                "section": "8. Contact Us",
                "contact_email": "nikhiilsaid200@gmail.com"
            }
        ]
    }
    
    # Return as JSON by default, or HTML if requested
    format_type = request.args.get('format', 'json')
    
    if format_type == 'html':
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Privacy Policy - Memory</title>
            <style>
                body {{ font-family: Arial, sans-serif; max-width: 800px; margin: 50px auto; padding: 20px; line-height: 1.6; }}
                h1 {{ color: #333; }}
                h2 {{ color: #555; margin-top: 30px; }}
                p {{ margin: 10px 0; }}
            </style>
        </head>
        <body>
            <h1>Privacy Policy for Memory</h1>
            <p><strong>Effective Date:</strong> October 28, 2025</p>
            <p>Thank you for using Memory ("we," "us," "our"). We are committed to protecting your privacy.</p>
            
            <h2>1. Information We Collect</h2>
            <p><strong>A. Personal Information You Provide:</strong></p>
            <ul>
                <li><strong>Account Information:</strong> When you register, we collect your name, username, and email address. Your password is encrypted (hashed) and we never store it in plain text.</li>
                <li><strong>Authentication Information:</strong> We use email-based One-Time Passwords (OTPs) for account verification and password resets.</li>
            </ul>
            
            <p><strong>B. User Content You Upload:</strong></p>
            <ul>
                <li><strong>Files:</strong> Documents (PDF, DOCX, etc.), images (JPG, PNG, etc.), spreadsheets, presentations, and other file formats.</li>
                <li><strong>Text Notes:</strong> Any free-form text you input directly into the app.</li>
                <li><strong>File Content & Metadata:</strong> The actual content within your files, as well as metadata you provide.</li>
            </ul>
            
            <h2>2. How We Use Your Information</h2>
            <ul>
                <li>To Provide and Maintain the Service</li>
                <li>To Power AI Features</li>
                <li>To Manage Your Account</li>
                <li>To Improve Our App</li>
            </ul>
            
            <h2>3. Information Sharing and Disclosure</h2>
            <p>Your privacy is paramount. We do not sell your personal data.</p>
            <ul>
                <li><strong>OpenAI, L.L.C.:</strong> Content is sent to OpenAI's API for processing. <a href="https://openai.com/policies/privacy-policy">Privacy Policy</a></li>
                <li><strong>Cloudinary Ltd.:</strong> Files are stored on Cloudinary's infrastructure. <a href="https://cloudinary.com/privacy">Privacy Policy</a></li>
            </ul>
            
            <h2>8. Contact Us</h2>
            <p>Email: <a href="mailto:nikhiilsaid200@gmail.com">nikhiilsaid200@gmail.com</a></p>
            
            <p><em>This policy was last updated on October 28, 2025.</em></p>
        </body>
        </html>
        """
        return html_content, 200, {'Content-Type': 'text/html'}
    
    return jsonify(policy), 200
