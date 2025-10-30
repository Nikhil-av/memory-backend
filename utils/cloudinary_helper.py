import cloudinary
import cloudinary.uploader
import cloudinary.api
from cloudinary.utils import cloudinary_url

class CloudinaryHelper:
    def __init__(self, cloud_name, api_key, api_secret):
        cloudinary.config(
            cloud_name=cloud_name,
            api_key=api_key,
            api_secret=api_secret,
            secure=True
        )
        self.cloud_name = cloud_name
    
    def upload_file(self, file, user_id, folder=None, **options):
        """Upload file to Cloudinary with correct resource type"""
        try:
            upload_folder = f"users/{user_id}"
            if folder:
                upload_folder += f"/{folder}"
            
            # Get file extension to determine resource type
            filename = getattr(file, 'filename', '')
            file_extension = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
            
            # Determine correct resource_type
            image_extensions = ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'webp', 'svg', 'tiff', 'ico']
            video_extensions = ['mp4', 'avi', 'mov', 'wmv', 'webm', 'flv', 'mkv']
            
            if file_extension in image_extensions:
                resource_type = 'image'
            elif file_extension in video_extensions:
                resource_type = 'video'
            else:
                # PDFs, DOCs, TXT, etc. should be 'raw'
                resource_type = 'raw'
            
            upload_options = {
                'folder': upload_folder,
                'resource_type': resource_type,
                'use_filename': True,
                'unique_filename': True,
                'overwrite': False,
                **options
            }
            
            # Add image-specific transformations only for images
            if resource_type == 'image':
                upload_options.update({
                    'quality': 'auto:good',
                    'fetch_format': 'auto',
                    'flags': 'progressive'
                })
            
            print(f"📤 Uploading {filename} as resource_type: {resource_type}")
            
            result = cloudinary.uploader.upload(file, **upload_options)
            
            return {
                'success': True,
                'data': result,
                'public_id': result['public_id'],
                'url': result['url'],
                'secure_url': result['secure_url'],
                'resource_type': resource_type  # Include in response
            }
        
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'data': None
            }
    
    def delete_file(self, public_id, resource_type='image'):
        """Delete file from Cloudinary"""
        try:
            result = cloudinary.uploader.destroy(public_id, resource_type=resource_type)
            return {
                'success': result.get('result') == 'ok',
                'data': result
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def generate_url(self, public_id, resource_type='raw', **transformations):
        """Generate URL for file with proper resource type"""
        try:
            url, options = cloudinary_url(
                public_id, 
                resource_type=resource_type,
                **transformations
            )
            return {
                'success': True,
                'url': url,
                'options': options
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def validate_file(self, file, max_size_mb=16):
        """Validate file before upload"""
        errors = []
        
        if hasattr(file, 'content_length') and file.content_length:
            if file.content_length > max_size_mb * 1024 * 1024:
                errors.append(f"File size exceeds {max_size_mb}MB limit")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors
        }
    def delete_file(self, public_id):
        """Delete file from Cloudinary"""
        try:
            result = cloudinary.uploader.destroy(public_id)
            return {'success': result.get('result') == 'ok', 'result': result}
        except Exception as e:
            return {'success': False, 'error': str(e)}
