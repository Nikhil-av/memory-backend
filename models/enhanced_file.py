from datetime import datetime, timezone
from bson import ObjectId
import hashlib

class EnhancedFile:
    def __init__(self, db):
        self.collection = db.files
        self.collection.create_index("user_id")
        self.collection.create_index([("user_id", 1), ("is_deleted", 1)])
        self.collection.create_index([
            ("display_name", "text"),
            ("description", "text"),
            ("full_text_content.text", "text"),
            ("tags", "text")
        ])

    def create_file_record(self, user_id, file_data, cloudinary_response, extracted_data=None):
        extracted_data = extracted_data or {}
        full_text = extracted_data.get('full_text', '')

        file_doc = {
            'user_id': ObjectId(user_id),
            'original_filename': file_data.get('original_filename', ''),
            'display_name': file_data.get('display_name') or file_data.get('original_filename', ''),
            'file_type': self._get_file_type(cloudinary_response.get('format', '').lower()),
            'file_extension': cloudinary_response.get('format', '').lower(),
            'content_hash': hashlib.sha256(full_text.encode('utf-8')).hexdigest() if full_text else None,

            'cloudinary': {
                'public_id': cloudinary_response.get('public_id'),
                'url': cloudinary_response.get('url'),
                'secure_url': cloudinary_response.get('secure_url'),
                'format': cloudinary_response.get('format'),
                'bytes': cloudinary_response.get('bytes', 0)
            },

            'size_mb': round(cloudinary_response.get('bytes', 0) / (1024 * 1024), 2),

            'metadata': {
                'title': extracted_data.get('title', ''),
                'author': extracted_data.get('author', ''),
                'page_count': extracted_data.get('page_count', 0),
                'word_count': extracted_data.get('word_count', 0)
            },

            'full_text_content': {
                'text': full_text[:50000] if full_text else '',
                'has_full_text': bool(full_text),
                'is_chunked': len(full_text) > 50000 if full_text else False,
                'total_length': len(full_text) if full_text else 0,
                'extraction_method': extracted_data.get('extraction_method', 'unknown'),
                'extraction_timestamp': datetime.now(timezone.utc)
            },

            'summary': {
                'short': extracted_data.get('summary_short', '')[:500],
                'medium': extracted_data.get('summary_medium', '')[:2000],
                'long': extracted_data.get('summary_long', '')[:5000],
                'generated_at': datetime.now(timezone.utc) if extracted_data.get('summary_short') else None
            },

            'embedding': {
                'vector': extracted_data.get('embedding_vector', []),
                'model': extracted_data.get('embedding_model', 'text-embedding-3-small'),
                'dimensions': len(extracted_data.get('embedding_vector', [])),
                'generated_at': datetime.now(timezone.utc) if extracted_data.get('embedding_vector') else None
            },

            'ai_analysis': {
                'entities': extracted_data.get('entities', []),
                'topics': extracted_data.get('topics', []),
                'sentiment': extracted_data.get('sentiment', None),
                'last_analyzed': datetime.now(timezone.utc) if extracted_data.get('entities') else None
            },

            'description': file_data.get('description', ''),
            'tags': file_data.get('tags', []),
            'folder': file_data.get('folder', 'uploads'),

            'processing_status': {
                'uploaded': True,
                'text_extracted': bool(full_text),
                'summary_generated': bool(extracted_data.get('summary_short')),
                'embedding_generated': bool(extracted_data.get('embedding_vector')),
                'ai_analyzed': bool(extracted_data.get('entities'))
            },

            'stats': {
                'view_count': 0,
                'download_count': 0,
                'ai_query_count': 0,
                'last_accessed': None
            },

            'is_deleted': False,
            'created_at': datetime.now(timezone.utc),
            'updated_at': datetime.now(timezone.utc)
        }

        result = self.collection.insert_one(file_doc)
        file_id = str(result.inserted_id)

        if file_doc['full_text_content']['is_chunked']:
            self._store_text_chunks(file_id, user_id, full_text)

        return file_id

    def _store_text_chunks(self, file_id, user_id, full_text, chunk_size=50000):
        chunks_collection = self.collection.database.file_chunks
        chunks = [full_text[i:i+chunk_size] for i in range(0, len(full_text), chunk_size)]

        for idx, chunk in enumerate(chunks):
            chunk_doc = {
                'file_id': ObjectId(file_id),
                'user_id': ObjectId(user_id),
                'chunk_index': idx,
                'chunk_text': chunk,
                'created_at': datetime.now(timezone.utc)
            }
            chunks_collection.insert_one(chunk_doc)

    def get_file_full_text(self, file_id):
        try:
            file_doc = self.collection.find_one({'_id': ObjectId(file_id)})
            if not file_doc:
                return None

            full_text_content = file_doc.get('full_text_content', {})

            if not full_text_content.get('is_chunked', False):
                return full_text_content.get('text', '')

            chunks_collection = self.collection.database.file_chunks
            chunks = chunks_collection.find({'file_id': ObjectId(file_id)}).sort('chunk_index', 1)

            return ''.join([chunk['chunk_text'] for chunk in chunks])
        except Exception as e:
            return None

    def find_similar_files(self, user_id, query_embedding, limit=10):
        try:
            import numpy as np
            from sklearn.metrics.pairwise import cosine_similarity

            query_filter = {
                'user_id': ObjectId(user_id),
                'is_deleted': False,
                'embedding.vector': {'$exists': True, '$ne': []}
            }

            files = list(self.collection.find(query_filter))
            print(files)

            if not files:
                return []

            query_vec = np.array(query_embedding).reshape(1, -1)
            file_vecs = np.array([f['embedding']['vector'] for f in files])

            similarities = cosine_similarity(query_vec, file_vecs)[0]
            print(similarities)
            results = []
            for idx, sim in enumerate(similarities):
                if sim > 0.1:
                    file_data = files[idx]
                    results.append({
                        'file_id': str(file_data['_id']),
                        'display_name': file_data['display_name'],
                        'file_type': file_data['file_type'],
                        'similarity_score': float(sim),
                        'summary': file_data.get('summary', {}).get('short', ''),
                        'url': file_data.get('cloudinary', {}).get('secure_url', '')
                    })

            results.sort(key=lambda x: x['similarity_score'], reverse=True)
            return results[:limit]

        except Exception as e:
            return []

    def _get_file_type(self, extension):
        image_extensions = ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'svg', 'webp']
        document_extensions = ['pdf', 'doc', 'docx', 'txt', 'rtf']
        spreadsheet_extensions = ['xls', 'xlsx', 'csv']
        presentation_extensions = ['ppt', 'pptx']

        if extension in image_extensions:
            return 'image'
        elif extension in document_extensions:
            return 'document'
        elif extension in spreadsheet_extensions:
            return 'spreadsheet'
        elif extension in presentation_extensions:
            return 'presentation'
        else:
            return 'other'