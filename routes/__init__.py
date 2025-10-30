from .auth import auth_bp
from .users import users_bp
from .reminders import reminders_bp
from .files import files_bp
from .intelligent_files import intelligent_files_bp

__all__ = ['auth_bp', 'users_bp', 'reminders_bp', 'files_bp', 'intelligent_files_bp']