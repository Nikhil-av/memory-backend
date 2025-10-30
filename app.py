import os
from flask import Flask, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
from datetime import datetime, timezone

load_dotenv()
from config import config

def create_app(config_name='development'):
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    CORS(app, origins=["*"])

    from utils.db_helper import DatabaseHelper
    db_helper = DatabaseHelper(app.config['MONGO_URI'], app.config['MONGO_DB_NAME'])
    app.db = db_helper.db

    from routes.auth import auth_bp
    from routes.users import users_bp
    from routes.reminders import reminders_bp
    from routes.files import files_bp
    from routes.intelligent_files import intelligent_files_bp
    from routes.account import account_bp

    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(users_bp, url_prefix='/api/users')
    app.register_blueprint(reminders_bp, url_prefix='/api/reminders')
    app.register_blueprint(files_bp, url_prefix='/api/files')
    app.register_blueprint(intelligent_files_bp, url_prefix='/api/intelligent-files')
    app.register_blueprint(account_bp, url_prefix='/api/account')

    @app.route('/health')
    def health():
        return jsonify({'status': 'healthy', 'timestamp': datetime.now(timezone.utc).isoformat()})

    @app.route('/')
    def root():
        return jsonify({
            'name': 'Flask Intelligent Files Backend',
            'version': '1.0.0',
            'features': ['AI-powered file search', 'Semantic query understanding', 'Full text extraction'],
            'endpoints': {
                'auth': '/api/auth',
                'users': '/api/users', 
                'reminders': '/api/reminders',
                'files': '/api/files',
                'intelligent_files': '/api/intelligent-files'
            }
        })

    return app

app = create_app(os.environ.get('FLASK_ENV', 'development'))

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    print(f"Starting Flask Intelligent Files Backend on port {port}...")
    app.run(host='0.0.0.0', port=port, debug=app.config['DEBUG'])