from openai import OpenAI
import tiktoken
import json
import time
from typing import List, Dict, Any, Optional

class OpenAIService:
    def __init__(self, api_key: str):
        if not api_key:
            raise ValueError("OpenAI API key is required")
        
        self.api_key = api_key
        self.client = OpenAI(api_key=api_key)
        self.embedding_model = 'text-embedding-3-small'
        self.completion_model = 'gpt-4o-mini'
        self.max_tokens_per_batch = 8000
    
    def count_tokens(self, text: str, model: str = 'gpt-4') -> int:
        """Count tokens in text"""
        try:
            encoding = tiktoken.encoding_for_model(model)
            return len(encoding.encode(text))
        except Exception as e:
            print(f"Warning: Token counting failed, using estimate: {str(e)}")
            return len(text) // 4
    
    def create_embedding(self, text: str) -> Dict[str, Any]:
        """Create embedding for text using OpenAI"""
        try:
            # Input validation
            if not text or not isinstance(text, str):
                return {
                    'success': False, 
                    'error': 'Invalid text input - must be non-empty string', 
                    'embedding': []
                }
            
            # Clean and truncate text
            cleaned_text = text.strip()
            if len(cleaned_text) < 10:
                return {
                    'success': False, 
                    'error': 'Text too short for embedding (minimum 10 characters)', 
                    'embedding': []
                }
            
            if len(cleaned_text) > 8000:
                cleaned_text = cleaned_text[:8000]
            
            # Make API call
            response = self.client.embeddings.create(
                input=cleaned_text,
                model=self.embedding_model
            )
            
            if not response or not response.data or len(response.data) == 0:
                return {
                    'success': False,
                    'error': 'Empty response from OpenAI',
                    'embedding': []
                }
            
            embedding_vector = response.data[0].embedding
            
            return {
                'success': True,
                'embedding': embedding_vector,
                'model': self.embedding_model,
                'dimensions': len(embedding_vector)
            }
            
        except Exception as e:
            error_message = f"OpenAI Embedding Error: {str(e)}"
            print(f"❌ {error_message}")
            return {
                'success': False, 
                'error': error_message, 
                'embedding': []
            }
    
    def generate_summary(self, text: str, max_length: int = 500, summary_type: str = 'short') -> Dict[str, Any]:
        """Generate AI summary of text"""
        try:
            # Input validation
            if not text or not isinstance(text, str):
                return {
                    'success': False, 
                    'error': 'Invalid text input - must be non-empty string', 
                    'summary': ''
                }
            
            cleaned_text = text.strip()
            if len(cleaned_text) < 50:
                return {
                    'success': False, 
                    'error': 'Text too short for summary (minimum 50 characters)', 
                    'summary': ''
                }
            
            # Define length instructions
            length_instructions = {
                'short': 'in 2-3 sentences (maximum 150 words)',
                'medium': 'in 1-2 paragraphs (maximum 300 words)', 
                'long': 'in 3-4 paragraphs with key points (maximum 500 words)'
            }
            
            instruction = length_instructions.get(summary_type, length_instructions['short'])
            
            # Handle long text by truncating intelligently
            token_count = self.count_tokens(cleaned_text)
            if token_count > 12000:
                chars_per_half = 20000
                cleaned_text = (
                    cleaned_text[:chars_per_half] + 
                    "\n\n[...MIDDLE CONTENT TRUNCATED...]\n\n" + 
                    cleaned_text[-chars_per_half:]
                )
            
            prompt = f"""Please summarize the following document {instruction}. Focus on the main topics, key information, and important details.

Document:
{cleaned_text}

Summary:"""
            
            # Make API call
            response = self.client.chat.completions.create(
                model=self.completion_model,
                messages=[
                    {
                        "role": "system", 
                        "content": "You are an expert at creating clear, concise summaries. Focus on the most important information and key insights."
                    },
                    {"role": "user", "content": prompt}
                ],
                max_tokens=max_length,
                temperature=0.3
            )
            
            if not response or not response.choices or len(response.choices) == 0:
                return {
                    'success': False,
                    'error': 'Empty response from OpenAI',
                    'summary': ''
                }
            
            summary = response.choices[0].message.content
            if not summary:
                return {
                    'success': False,
                    'error': 'No content in OpenAI response',
                    'summary': ''
                }
            
            summary = summary.strip()
            
            return {
                'success': True,
                'summary': summary,
                'model': self.completion_model,
                'type': summary_type,
                'word_count': len(summary.split())
            }
            
        except Exception as e:
            error_message = f"OpenAI Summary Error: {str(e)}"
            print(f"❌ {error_message}")
            return {
                'success': False, 
                'error': error_message, 
                'summary': ''
            }
    
    def classify_user_query(self, query: str) -> Dict[str, Any]:
        """Classify user query to determine intent"""
        try:
            # Input validation
            if not query or not isinstance(query, str):
                return self._get_fallback_classification('Invalid query input')
            
            cleaned_query = query.strip()
            if len(cleaned_query) < 3:
                return self._get_fallback_classification('Query too short')
            
            classification_prompt = f"""Analyze the following user query and classify it into one of these categories:

1. INFORMATION_EXTRACTION: User wants specific information, answers, or insights from their files
   Examples: "What are the key findings?", "Summarize the meeting notes", "What's the budget for Q3?"

2. FILE_RETRIEVAL: User wants to find and download specific files
   Examples: "Show me my invoices", "Find the project proposal PDF", "Get all images from July"

3. MIXED: User wants both information and access to files
   Examples: "What does my contract say about termination and send me the file"

Query: "{cleaned_query}"

Respond ONLY with valid JSON in this exact format:
{{
    "intent": "INFORMATION_EXTRACTION",
    "confidence": 0.9,
    "needs_full_files": false,
    "reasoning": "User is asking for information extraction"
}}"""
            
            # Make API call
            response = self.client.chat.completions.create(
                model=self.completion_model,
                messages=[
                    {
                        "role": "system", 
                        "content": "You are an expert at understanding user intent. Always respond with valid JSON only."
                    },
                    {"role": "user", "content": classification_prompt}
                ],
                temperature=0.1,
                max_tokens=300
            )
            
            if not response or not response.choices or len(response.choices) == 0:
                return self._get_fallback_classification('Empty OpenAI response')
            
            result = response.choices[0].message.content
            if not result:
                return self._get_fallback_classification('No content in OpenAI response')
            
            result = result.strip()
            
            # Clean up JSON response - FIXED THE SYNTAX ERROR

            if result.startswith('```json'):
                result = result[7:-3].strip()
                
            elif result.startswith('```'):
                result = result[3:-3].strip()
            
            # Parse JSON
            try:
                classification = json.loads(result)
                
                # Validate required fields
                if 'intent' not in classification:
                    return self._get_fallback_classification('Missing intent in response')
                
                # Ensure confidence is a number
                if 'confidence' not in classification:
                    classification['confidence'] = 0.7
                elif not isinstance(classification['confidence'], (int, float)):
                    classification['confidence'] = 0.7
                
                # Ensure needs_full_files is boolean
                if 'needs_full_files' not in classification:
                    classification['needs_full_files'] = classification.get('intent') == 'FILE_RETRIEVAL'
                elif not isinstance(classification['needs_full_files'], bool):
                    classification['needs_full_files'] = str(classification['needs_full_files']).lower() == 'true'
                
                return {
                    'success': True, 
                    'classification': classification
                }
                
            except json.JSONDecodeError as json_error:
                print(f"❌ JSON Parse Error: {str(json_error)}")
                return self._get_fallback_classification_from_query(cleaned_query)
            
        except Exception as e:
            error_message = f"OpenAI Classification Error: {str(e)}"
            print(f"❌ {error_message}")
            return {
                'success': False,
                'error': error_message,
                'classification': self._get_default_classification()
            }
    
    def answer_query_from_files(self, query: str, file_contents: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate answer to user query using content from relevant files"""
        try:
            # Input validation
            if not query or not isinstance(query, str):
                return {
                    'success': False,
                    'error': 'Invalid query input',
                    'answer': 'Invalid query provided.'
                }
            
            if not file_contents or not isinstance(file_contents, list):
                return {
                    'success': False,
                    'error': 'No file contents provided',
                    'answer': 'No relevant files found to answer your query.'
                }
            
            # Prepare context from files with length limits
            context_parts = []
            total_chars = 0
            max_context_chars = 40000
            valid_files = 0
            
            for i, file_content in enumerate(file_contents):
                if total_chars > max_context_chars:
                    break
                
                if not isinstance(file_content, dict):
                    continue
                
                filename = file_content.get('filename', f'File {i+1}')
                text = file_content.get('text', '')
                
                if not text or not isinstance(text, str) or len(text.strip()) < 10:
                    continue
                
                # Limit each file's contribution
                file_text = text[:10000] if len(text) > 10000 else text
                
                context_part = f"""
--- File: {filename} ---
{file_text.strip()}
---
"""
                context_parts.append(context_part)
                total_chars += len(context_part)
                valid_files += 1
            
            if valid_files == 0:
                return {
                    'success': False,
                    'error': 'No readable content in files',
                    'answer': 'The files found do not contain readable text content.'
                }
            
            context = '\n'.join(context_parts)
            
            prompt = f"""Answer the user's question using ONLY the information from the provided file contents. Be comprehensive and specific.

User Question: "{query.strip()}"

File Contents:
{context}

Instructions:
1. Provide a detailed answer based on the file contents
2. Cite which files you're referencing (mention file names)
3. If the files don't contain the answer, clearly state that
4. Be specific and include relevant details
5. Use clear formatting for better readability

Answer:"""
            
            # Make API call
            response = self.client.chat.completions.create(
                model=self.completion_model,
                messages=[
                    {
                        "role": "system", 
                        "content": "You are a helpful assistant that answers questions based on provided document contents. Always cite your sources and be precise."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=2000
            )
            
            if not response or not response.choices or len(response.choices) == 0:
                return {
                    'success': False,
                    'error': 'Empty response from OpenAI',
                    'answer': 'I encountered an error while generating an answer. Please try again.'
                }
            
            answer = response.choices[0].message.content
            if not answer:
                return {
                    'success': False,
                    'error': 'No content in OpenAI response',
                    'answer': 'I could not generate an answer from the provided files.'
                }
            
            answer = answer.strip()
            
            return {
                'success': True,
                'answer': answer,
                'files_used': [f.get('filename', 'Unknown') for f in file_contents if isinstance(f, dict)],
                'model_used': self.completion_model,
                'files_analyzed': valid_files
            }
            
        except Exception as e:
            error_message = f"OpenAI Answer Error: {str(e)}"
            print(f"❌ {error_message}")
            return {
                'success': False,
                'error': error_message,
                'answer': 'I encountered an error while generating an answer from your files. Please try again.'
            }
    
    def extract_entities_and_topics(self, text: str) -> Dict[str, Any]:
        """Extract named entities and topics from text using AI"""
        try:
            # Input validation
            if not text or not isinstance(text, str):
                return self._get_empty_extraction('Invalid text input')
            
            cleaned_text = text.strip()
            if len(cleaned_text) < 100:
                return self._get_empty_extraction('Text too short for analysis')
            
            # Limit text length for analysis
            analysis_text = cleaned_text[:15000] if len(cleaned_text) > 15000 else cleaned_text
            
            prompt = f"""Analyze the following text and extract structured information:

Text:
{analysis_text}

Extract and return ONLY valid JSON with this exact structure:
{{
    "entities": {{
        "people": [],
        "organizations": [],
        "locations": [],
        "dates": [],
        "money": [],
        "other": []
    }},
    "topics": [],
    "key_phrases": [],
    "language": "en",
    "sentiment": "neutral",
    "document_type": "general"
}}"""
            
            # Make API call
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {
                        "role": "system", 
                        "content": "You are an expert at extracting structured information from text. Respond only with valid JSON."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=1000
            )
            
            if not response or not response.choices or len(response.choices) == 0:
                return self._get_empty_extraction('Empty OpenAI response')
            
            result_text = response.choices[0].message.content
            if not result_text:
                return self._get_empty_extraction('No content in OpenAI response')
            
            result_text = result_text.strip()
            
            # Clean JSON response - FIXED THE SYNTAX ERROR
            if result_text.startswith('```json'):
                result_text = result_text[7:-3].strip()
            elif result_text.startswith('```'):
                result_text = result_text[3:-3].strip()
            
            # Parse JSON
            try:
                extracted = json.loads(result_text)
                
                # Validate structure
                if not isinstance(extracted, dict):
                    return self._get_empty_extraction('Invalid extraction format')
                
                # Ensure required fields exist
                if 'entities' not in extracted:
                    extracted['entities'] = {}
                if 'topics' not in extracted:
                    extracted['topics'] = []
                if 'key_phrases' not in extracted:
                    extracted['key_phrases'] = []
                
                return {
                    'success': True, 
                    'extracted': extracted
                }
                
            except json.JSONDecodeError as json_error:
                print(f"❌ JSON Parse Error in entity extraction: {str(json_error)}")
                return self._get_empty_extraction('JSON parsing failed')
            
        except Exception as e:
            error_message = f"OpenAI Entity Extraction Error: {str(e)}"
            print(f"❌ {error_message}")
            return {
                'success': False,
                'error': error_message,
                'extracted': self._get_default_extraction()
            }
    
    # Helper methods for fallback responses
    def _get_fallback_classification(self, error_reason: str) -> Dict[str, Any]:
        """Get fallback classification when AI fails"""
        return {
            'success': False,
            'error': error_reason,
            'classification': self._get_default_classification()
        }
    
    def _get_fallback_classification_from_query(self, query: str) -> Dict[str, Any]:
        """Get fallback classification based on query keywords"""
        query_lower = query.lower()
        
        if any(word in query_lower for word in ['show', 'find', 'get', 'download', 'files', 'list']):
            intent = 'FILE_RETRIEVAL'
            needs_files = True
        else:
            intent = 'INFORMATION_EXTRACTION'
            needs_files = False
        
        return {
            'success': True,
            'classification': {
                'intent': intent,
                'confidence': 0.7,
                'needs_full_files': needs_files,
                'reasoning': f'Fallback classification as {intent} based on keywords'
            }
        }
    
    def _get_default_classification(self) -> Dict[str, Any]:
        """Get default classification"""
        return {
            'intent': 'INFORMATION_EXTRACTION',
            'confidence': 0.5,
            'needs_full_files': False,
            'reasoning': 'Default classification due to error'
        }
    
    def _get_empty_extraction(self, error_reason: str) -> Dict[str, Any]:
        """Get empty extraction result"""
        return {
            'success': False,
            'error': error_reason,
            'extracted': self._get_default_extraction()
        }
    
    def _get_default_extraction(self) -> Dict[str, Any]:
        """Get default extraction structure"""
        return {
            'entities': {
                'people': [],
                'organizations': [],
                'locations': [],
                'dates': [],
                'money': [],
                'other': []
            },
            'topics': [],
            'key_phrases': [],
            'language': 'en',
            'sentiment': 'neutral',
            'document_type': 'general'
        }
