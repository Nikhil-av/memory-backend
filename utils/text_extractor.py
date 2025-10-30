import PyPDF2
import docx
from pptx import Presentation
import openpyxl
import pandas as pd
from PIL import Image
import pytesseract
import re

class TextExtractor:
    def __init__(self):
        self.supported_formats = {
            'pdf': self.extract_from_pdf,
            'docx': self.extract_from_docx,
            'pptx': self.extract_from_pptx,
            'xlsx': self.extract_from_xlsx,
            'csv': self.extract_from_csv,
            'txt': self.extract_from_txt,
            'jpg': self.extract_from_image,
            'jpeg': self.extract_from_image,
            'png': self.extract_from_image
        }
        self.api_key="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"

    def extract(self, file_path, file_extension):
        try:
            extractor = self.supported_formats.get(file_extension.lower())

            if not extractor:
                return {
                    'success': False,
                    'error': f'Unsupported file format: {file_extension}',
                    'full_text': '',
                    'metadata': {}
                }

            return extractor(file_path)

        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'full_text': '',
                'metadata': {}
            }

    def extract_from_pdf(self, file_path):
        try:
            full_text = []
            metadata = {}

            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)

                if pdf_reader.metadata:
                    metadata = {
                        'title': pdf_reader.metadata.get('/Title', ''),
                        'author': pdf_reader.metadata.get('/Author', ''),
                        'page_count': len(pdf_reader.pages)
                    }

                for page_num, page in enumerate(pdf_reader.pages):
                    try:
                        text = page.extract_text()
                        if text.strip():
                            full_text.append(f"\n--- Page {page_num + 1} ---\n")
                            full_text.append(text)
                    except Exception as e:
                        continue

            combined_text = ''.join(full_text)

            return {
                'success': True,
                'full_text': combined_text,
                'metadata': metadata,
                'word_count': len(combined_text.split()),
                'extraction_method': 'PyPDF2'
            }
        except Exception as e:
            return {'success': False, 'error': str(e), 'full_text': '', 'metadata': {}}

    def extract_from_docx(self, file_path):
        try:
            doc = docx.Document(file_path)

            metadata = {
                'title': doc.core_properties.title or '',
                'author': doc.core_properties.author or '',
                'application': 'Microsoft Word'
            }

            paragraphs = []
            for para in doc.paragraphs:
                text = para.text.strip()
                if text:
                    paragraphs.append(text)

            full_text = '\n\n'.join(paragraphs)

            return {
                'success': True,
                'full_text': full_text,
                'metadata': metadata,
                'word_count': len(full_text.split()),
                'extraction_method': 'python-docx'
            }
        except Exception as e:
            return {'success': False, 'error': str(e), 'full_text': '', 'metadata': {}}

    def extract_from_pptx(self, file_path):
        try:
            prs = Presentation(file_path)
            slides_text = []

            for slide_num, slide in enumerate(prs.slides):
                slide_text = [f"\n--- Slide {slide_num + 1} ---\n"]
                for shape in slide.shapes:
                    if hasattr(shape, 'text'):
                        text = shape.text.strip()
                        if text:
                            slide_text.append(text)
                slides_text.extend(slide_text)

            full_text = '\n\n'.join(slides_text)

            return {
                'success': True,
                'full_text': full_text,
                'metadata': {'slide_count': len(prs.slides)},
                'word_count': len(full_text.split()),
                'extraction_method': 'python-pptx'
            }
        except Exception as e:
            return {'success': False, 'error': str(e), 'full_text': '', 'metadata': {}}

    def extract_from_xlsx(self, file_path):
        try:
            wb = openpyxl.load_workbook(file_path, data_only=True)
            sheets_text = []

            for sheet_name in wb.sheetnames:
                sheet = wb[sheet_name]
                sheets_text.append(f"\n--- Sheet: {sheet_name} ---\n")

                for row in sheet.iter_rows(values_only=True):
                    row_text = ' | '.join([str(cell) if cell is not None else '' for cell in row])
                    if row_text.strip():
                        sheets_text.append(row_text)

            full_text = '\n'.join(sheets_text)

            return {
                'success': True,
                'full_text': full_text,
                'metadata': {'sheet_count': len(wb.sheetnames)},
                'word_count': len(full_text.split()),
                'extraction_method': 'openpyxl'
            }
        except Exception as e:
            return {'success': False, 'error': str(e), 'full_text': '', 'metadata': {}}

    def extract_from_csv(self, file_path):
        try:
            df = pd.read_csv(file_path)
            full_text = df.to_string()

            return {
                'success': True,
                'full_text': full_text,
                'metadata': {'rows': len(df), 'columns': len(df.columns)},
                'word_count': len(full_text.split()),
                'extraction_method': 'pandas'
            }
        except Exception as e:
            return {'success': False, 'error': str(e), 'full_text': '', 'metadata': {}}

    def extract_from_txt(self, file_path):
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
                full_text = file.read()

            return {
                'success': True,
                'full_text': full_text,
                'metadata': {'encoding': 'utf-8'},
                'word_count': len(full_text.split()),
                'extraction_method': 'direct_read'
            }
        except Exception as e:
            return {'success': False, 'error': str(e), 'full_text': '', 'metadata': {}}

    def extract_from_image(self, file_path):
        """Extract text from image using GPT-4 Vision (with OCR fallback)"""
        try:
            from openai import OpenAI
            import base64
            
            # Read and encode image
            with open(file_path, 'rb') as image_file:
                image_data = base64.b64encode(image_file.read()).decode('utf-8')
            
            # Open image for metadata
            image = Image.open(file_path)
            
            # ✅ Use GPT-4o-mini Vision for text extraction
            try:
                client = OpenAI(api_key=self.api_key)
                
                response = client.chat.completions.create(
                    model="gpt-4o-mini",  # Cheap and fast!
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "text",
                                    "text": """Analyze this image carefully and extract ALL information:

    1. If this is a document (ID card, receipt, bill, form, etc.):
    - Extract ALL text exactly as written
    - Extract ALL numbers, dates, amounts
    - Preserve structure and formatting
    - Note any important details

    2. If this is a photo or general image:
    - Describe what you see in detail
    - Mention any text visible in the image
    - Note important objects, people, places

    Be thorough and detailed. This information will be used for search."""
                                },
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:image/jpeg;base64,{image_data}"
                                    }
                                }
                            ]
                        }
                    ],
                    max_tokens=1000,
                    temperature=0.2  # Lower temperature for more factual extraction
                )
                
                extracted_text = response.choices[0].message.content
                
                # Check if extraction was successful
                if extracted_text and len(extracted_text.strip()) > 10:
                    return {
                        'success': True,
                        'full_text': extracted_text,
                        'metadata': {
                            'image_size': image.size,
                            'format': image.format,
                            'extraction_method': 'gpt-4o-mini-vision'
                        },
                        'word_count': len(extracted_text.split()),
                        'extraction_method': 'gpt-4o-mini-vision',
                        'ocr_processed': False,
                        'vision_processed': True
                    }
                else:
                    # Vision returned empty, fallback to OCR
                    raise Exception("Vision extraction returned empty")
                    
            except Exception as vision_error:
                print(f"⚠️ Vision extraction failed: {vision_error}")
                print("Falling back to OCR...")
                
                # ✅ Fallback to traditional OCR
                text = pytesseract.image_to_string(image)
                
                if text.strip():
                    return {
                        'success': True,
                        'full_text': text,
                        'metadata': {
                            'image_size': image.size,
                            'format': image.format,
                            'extraction_method': 'tesseract_ocr_fallback'
                        },
                        'word_count': len(text.split()),
                        'extraction_method': 'tesseract_ocr',
                        'ocr_processed': True,
                        'vision_processed': False
                    }
                else:
                    # Both failed
                    return {
                        'success': False,
                        'error': 'No text could be extracted from image',
                        'full_text': 'Image uploaded (no text detected)',
                        'metadata': {'image_size': image.size, 'format': image.format},
                        'ocr_processed': True,
                        'vision_processed': True
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'full_text': '',
                'metadata': {},
                'ocr_processed': False,
                'vision_processed': False
            }

