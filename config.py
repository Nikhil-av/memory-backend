import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'nikhil')
    DEBUG = os.environ.get('DEBUG', 'False').lower() == 'true'
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'nikhil')
    JWT_ACCESS_TOKEN_EXPIRES = 86400000
    MONGO_URI = os.environ.get('MONGO_URI', 'mongodb+srv://admin:nikhil@cluster0.g7sd3.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0')
    MONGO_DB_NAME = os.environ.get('MONGO_DB_NAME', 'flask_app_db')
    CLOUDINARY_CLOUD_NAME = "dmwmgtsuj"
    CLOUDINARY_API_KEY = "447987196625791"
    CLOUDINARY_API_SECRET = "Jp2YG_UW7f7qsau6qO8ul33eEnU"
    OPENAI_API_KEY = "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"
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    # NEW - Email Configuration
    EMAIL_SENDER = "memory.app.donotreply@gmail.com"
    EMAIL_PASSWORD = "rkht pbwn jjec krwd"
    EMAIL_SMTP_SERVER = os.environ.get('EMAIL_SMTP_SERVER', 'smtp.gmail.com')
    EMAIL_SMTP_PORT = int(os.environ.get('EMAIL_SMTP_PORT', 587))
    EMAIL_FROM_NAME = os.environ.get('EMAIL_FROM_NAME', 'Memory app')
    
    # OTP Configuration
    OTP_EXPIRY_MINUTES = int(os.environ.get('OTP_EXPIRY_MINUTES', 10))
class DevelopmentConfig(Config):
    DEBUG = True

class ProductionConfig(Config):
    DEBUG = False

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}