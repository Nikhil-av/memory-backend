from flask import Blueprint, request, jsonify, current_app
from utils.auth_helper import token_required
from utils.cloudinary_helper import CloudinaryHelper
from utils.text_extractor import TextExtractor
from utils.openai_service import OpenAIService
from models.enhanced_file import EnhancedFile
from werkzeug.utils import secure_filename
from bson import ObjectId
import tempfile
import os

intelligent_files_bp = Blueprint('intelligent_files', __name__)

def get_openai_service():
    return OpenAIService(current_app.config['OPENAI_API_KEY'])

def get_cloudinary_helper():
    return CloudinaryHelper(
        current_app.config['CLOUDINARY_CLOUD_NAME'],
        current_app.config['CLOUDINARY_API_KEY'],
        current_app.config['CLOUDINARY_API_SECRET']
    )

@intelligent_files_bp.route('/upload-intelligent', methods=['POST'])
@token_required
def upload_file_with_full_extraction():
    """Upload file with complete AI processing: text extraction, summaries, embeddings"""
    if True:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400

        uploaded_file = request.files['file']
        
        # ✅ Calculate file size in MB
        uploaded_file.seek(0, os.SEEK_END)  # Move to end of file
        file_size_bytes = uploaded_file.tell()  # Get position (file size)
        uploaded_file.seek(0)  # Reset to beginning
        
        file_size_mb = round(file_size_bytes / (1024 * 1024), 2)  # Convert to MB
        if uploaded_file.filename == '':
            return jsonify({'error': 'No file selected'}), 400

        # Get form data
        display_name = request.form.get('display_name')
        description = request.form.get('description', '')
        tags = request.form.get('tags', '').split(',') if request.form.get('tags') else []
        folder = request.form.get('folder', 'uploads')

        # Initialize services
        cloudinary_helper = get_cloudinary_helper()
        text_extractor = TextExtractor()
        openai_service = get_openai_service()
        db = current_app.db
        file_model = EnhancedFile(db)

        # Save file temporarily for text extraction
        original_filename = secure_filename(uploaded_file.filename)
        file_extension = original_filename.rsplit('.', 1)[-1].lower()

        with tempfile.NamedTemporaryFile(delete=False, suffix=f'.{file_extension}') as temp_file:
            uploaded_file.save(temp_file.name)
            temp_path = temp_file.name

        try:
            # STEP 1: Extract full text from file
            print(f"Extracting text from {original_filename}...")
            extraction_result = text_extractor.extract(temp_path, file_extension)
            full_text = extraction_result.get('full_text', '')
            metadata = extraction_result.get('metadata', {})

            # STEP 2: Upload to Cloudinary
            print("Uploading to Cloudinary...")
            with open(temp_path, 'rb') as f:
                cloudinary_result = cloudinary_helper.upload_file(f, request.user_id, folder)

            if not cloudinary_result['success']:
                return jsonify({'error': 'Cloudinary upload failed'}), 500

            # STEP 3: Generate AI summaries if text was extracted
            summaries = {}
            if full_text and len(full_text) > 50:
                print("Generating AI summaries...")

                # Short summary (2-3 sentences)
                short_result = openai_service.generate_summary(full_text, 150, 'short')
                summaries['summary_short'] = short_result.get('summary', '') if short_result['success'] else ''

                # Medium summary (1-2 paragraphs)
                if len(full_text) > 200:
                    medium_result = openai_service.generate_summary(full_text, 500, 'medium')
                    summaries['summary_medium'] = medium_result.get('summary', '') if medium_result['success'] else ''

                # Long summary (detailed)
                if len(full_text) > 500:
                    long_result = openai_service.generate_summary(full_text, 1000, 'long')
                    summaries['summary_long'] = long_result.get('summary', '') if long_result['success'] else ''

            # STEP 4: Generate embedding for semantic search
            embedding_result = {'success': False, 'embedding': []}
            if summaries.get('summary_medium'):
                print("Generating embedding...")
                embedding_result = openai_service.create_embedding(summaries['summary_medium'])
            elif full_text and len(full_text) > 100:
                # Use first part of text if no summary
                embedding_result = openai_service.create_embedding(full_text[:8000])

            # STEP 5: Prepare file data
            file_data = {
                'original_filename': original_filename,
                'display_name': display_name or original_filename,
                'description': description,
                'tags': [tag.strip() for tag in tags if tag.strip()],
                'folder': folder
            }

            extracted_data = {
                'full_text': full_text,
                'title': metadata.get('title', ''),
                'author': metadata.get('author', ''),
                'page_count': metadata.get('page_count', 0),
                'word_count': extraction_result.get('word_count', 0),
                'extraction_method': extraction_result.get('extraction_method', 'unknown'),
                'summary_short': summaries.get('summary_short', ''),
                'summary_medium': summaries.get('summary_medium', ''),
                'summary_long': summaries.get('summary_long', ''),
                'embedding_vector': embedding_result.get('embedding', []),
                'embedding_model': 'text-embedding-3-small'
            }

            # STEP 6: Create comprehensive file record
            print("Creating database record...")
            file_id = file_model.create_file_record(
                request.user_id,
                file_data,
                cloudinary_result['data'],
                extracted_data
            )
            from models.user import User
            user_model = User(current_app.db)
            
            # Get current stats
            user = user_model.find_by_id(request.user_id)
            current_total = user.get('stats', {}).get('total_files', 0)
            current_storage = user.get('stats', {}).get('storage_used_mb', 0)
            
            # Update stats
            user_model.collection.update_one(
                {'_id': ObjectId(request.user_id)},
                {
                    '$set': {
                        'stats.total_files': current_total + 1,
                        'stats.storage_used_mb': round(current_storage + file_size_mb, 2)
                    }
                }
            )
            return jsonify({
                'message': 'File uploaded and processed successfully',
                'file_id': file_id,
                'filename': original_filename,
                'url': cloudinary_result['data']['secure_url'],
                'processing_results': {
                    'text_extracted': bool(full_text),
                    'text_length': len(full_text),
                    'summaries_generated': len(summaries),
                    'embedding_generated': embedding_result['success'],
                    'embedding_dimensions': len(embedding_result.get('embedding', []))
                }
            }), 201

        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    # except Exception as e:
    #     return jsonify({'error': 'File processing failed', 'details': str(e)}), 500

@intelligent_files_bp.route('/query', methods=['POST'])
@token_required
def intelligent_query():
    """
    🎯 MAIN INTELLIGENT QUERY ENDPOINT

    This endpoint:
    1. Analyzes user query to understand intent
    2. Finds relevant files using semantic search 
    3. Determines if user needs files or information
    4. Returns appropriate response
    """
    if True:
        data = request.get_json()
        query = data.get('query', '').strip()

        if not query:
            return jsonify({'error': 'Query is required'}), 400

        print(f"Processing query: {query}")

        # Initialize services
        openai_service = get_openai_service()
        db = current_app.db
        file_model = EnhancedFile(db)

        # STEP 1: Classify query intent
        print("Classifying query intent...")
        classification_result = openai_service.classify_user_query(query)
        classification = classification_result.get('classification', {})

        intent = classification.get('intent', 'INFORMATION_EXTRACTION')
        needs_full_files = classification.get('needs_full_files', False)

        print(f"Intent classified as: {intent}")

        # STEP 2: Generate query embedding for semantic search
        print("Generating query embedding...")
        query_embedding_result = openai_service.create_embedding(query)
        if not query_embedding_result['success']:
            return jsonify({'error': f'Failed to process query {query_embedding_result}'}), 500

        query_embedding = query_embedding_result['embedding']

        # STEP 3: Find similar files using embedding similarity
        print("Finding relevant files...")
        similar_files = file_model.find_similar_files(
            request.user_id,
            query_embedding,
            limit=50
        )

        if not similar_files:
            return jsonify({
                'message': 'No relevant files found for your query',
                'query': query,
                'intent': intent,
                'files_found': 0,
                'suggestions': [
                    'Try uploading documents related to your query',
                    'Use different keywords in your search',
                    'Check if your files have been processed completely'
                ]
            }), 200

        print(f"Found {len(similar_files)} relevant files")

        # STEP 4: Decide response based on intent
        if intent == 'FILE_RETRIEVAL' or needs_full_files:
            # User wants the actual files
            files_to_return = []
            for file_info in similar_files:
                files_to_return.append({
                    'file_id': file_info['file_id'],
                    'filename': file_info['display_name'],
                    'url': file_info['url'],
                    'file_type': file_info['file_type'],
                    'relevance_score': file_info['similarity_score'],
                    'summary': file_info['summary']
                })

            return jsonify({
                'query': query,
                'intent': intent,
                'response_type': 'FILES',
                'files': files_to_return,
                'total_files': len(files_to_return),
                'message': f'Found {len(files_to_return)} relevant files for your query'
            }), 200

        else:
            # INFORMATION_EXTRACTION - Generate answer from file contents
            print("Generating answer from file contents...")

            # Get full text from top 5 most relevant files
            relevant_files_content = []
            for file_info in similar_files:
                file_id = file_info['file_id']
                full_text = file_model.get_file_full_text(file_id)

                if full_text:
                    relevant_files_content.append({
                        'filename': file_info['display_name'],
                        'text': full_text,  # Limit text per file
                        'file_id': file_id
                    })

            if not relevant_files_content:
                return jsonify({
                    'query': query,
                    'intent': intent,
                    'response_type': 'ERROR',
                    'message': 'Found relevant files but could not extract content for analysis'
                }), 200

            # Generate answer using AI
            answer_result = openai_service.answer_query_from_files(query, relevant_files_content)

            # Prepare source files info
            source_files = []
            for content in relevant_files_content:
                file_doc = db.files.find_one({'_id': ObjectId(content['file_id'])})
                source_files.append({
                    'file_id': content['file_id'],
                    'filename': content['filename'],
                    'url': file_doc.get('cloudinary', {}).get('secure_url', ''),
                    'file_type': file_doc.get('file_type', 'unknown')
                })

            return jsonify({
                'query': query,
                'intent': intent,
                'response_type': 'INFORMATION',
                'answer': answer_result.get('answer', 'Unable to generate answer from available files.'),
                'source_files': source_files,
                'files_analyzed': len(relevant_files_content),
                'confidence': 'high' if len(relevant_files_content) >= 3 else 'medium'
            }), 200

    # except Exception as e:
    #     print(f"Error in intelligent query: {e}")
    #     return jsonify({'error': 'Query processing failed', 'details': str(e)}), 500

@intelligent_files_bp.route('/similar/<file_id>', methods=['GET'])
@token_required
def find_similar_files(file_id):
    """Find files similar to a given file using embeddings"""
    try:
        db = current_app.db
        file_model = EnhancedFile(db)

        # Get the source file
        source_file = db.files.find_one({
            '_id': ObjectId(file_id), 
            'user_id': ObjectId(request.user_id)
        })

        if not source_file:
            return jsonify({'error': 'File not found'}), 404

        # Get embedding
        embedding = source_file.get('embedding', {}).get('vector', [])

        if not embedding:
            return jsonify({'error': 'File does not have embedding generated'}), 400

        # Find similar files
        similar = file_model.find_similar_files(request.user_id, embedding, limit=10)

        # Remove the source file from results
        similar = [f for f in similar if f['file_id'] != file_id]

        return jsonify({
            'source_file': {
                'id': file_id,
                'name': source_file['display_name']
            },
            'similar_files': similar,
            'count': len(similar)
        }), 200

    except Exception as e:
        return jsonify({'error': 'Failed to find similar files', 'details': str(e)}), 500