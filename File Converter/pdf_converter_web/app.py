from flask import Flask, render_template, request, send_file, jsonify
import os
import zipfile
from werkzeug.utils import secure_filename
from pdf2docx import Converter
from docx2pdf import convert as docx_to_pdf
from pptx import Presentation
from fpdf import FPDF
from PyPDF2 import PdfReader
from PIL import Image
import pandas as pd
import time

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['CONVERTED_FOLDER'] = 'converted'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB limit

# Ensure upload and converted directories exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['CONVERTED_FOLDER'], exist_ok=True)

# Allowed file extensions and conversion pairs
ALLOWED_EXTENSIONS = {
    'pdf_to_doc': ['pdf'],
    'doc_to_pdf': ['docx'],
    'ppt_to_pdf': ['pptx'],
    'pdf_to_ppt': ['pdf'],
    'pdf_to_img': ['pdf'],
    'img_to_pdf': ['jpg', 'jpeg', 'png'],
    'xlsx_to_pdf': ['xlsx']
}

CONVERSION_TYPES = {
    'pdf_to_doc': {'name': 'PDF to Word', 'input': 'PDF', 'output': 'DOCX'},
    'doc_to_pdf': {'name': 'Word to PDF', 'input': 'DOCX', 'output': 'PDF'},
    'pdf_to_ppt': {'name': 'PDF to PowerPoint', 'input': 'PDF', 'output': 'PPTX'},
    'img_to_pdf': {'name': 'Image to PDF', 'input': 'JPG/PNG', 'output': 'PDF'},
    'xlsx_to_pdf': {'name': 'Excel to PDF', 'input': 'XLSX', 'output': 'PDF'}
}

def allowed_file(filename, conversion_type):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS[conversion_type]

@app.route('/')
def index():
    return render_template('index.html', conversions=CONVERSION_TYPES)

@app.route('/convert', methods=['POST'])
def convert():
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    
    conversion_type = request.form.get('conversion')
    if not conversion_type or conversion_type not in ALLOWED_EXTENSIONS:
        return jsonify({'error': 'Invalid conversion type'}), 400
    
    if not allowed_file(file.filename, conversion_type):
        return jsonify({'error': f'File type not allowed for {CONVERSION_TYPES[conversion_type]["name"]}. Please upload a {CONVERSION_TYPES[conversion_type]["input"]} file.'}), 400
    
    compress = request.form.get('compress') == 'true'
    filename = secure_filename(file.filename)
    input_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(input_path)
    
    output_path = ""
    output_files = []

    try:
        if conversion_type == 'pdf_to_doc':
            output_path = os.path.join(app.config['CONVERTED_FOLDER'], filename.replace('.pdf', '.docx'))
            cv = Converter(input_path)
            cv.convert(output_path, start=0, end=None)
            cv.close()

        elif conversion_type == 'doc_to_pdf':
            output_path = os.path.join(app.config['CONVERTED_FOLDER'], filename.replace('.docx', '.pdf'))
            docx_to_pdf(input_path, output_path)

        elif conversion_type == 'ppt_to_pdf':
            output_path = os.path.join(app.config['CONVERTED_FOLDER'], filename.replace('.pptx', '.pdf'))
            docx_to_pdf(input_path, output_path)  # Using the same method as docx_to_pdf

        elif conversion_type == 'pdf_to_ppt':
            reader = PdfReader(input_path)
            prs = Presentation()
            for page in reader.pages:
                slide = prs.slides.add_slide(prs.slide_layouts[5])
                textbox = slide.shapes.add_textbox(left=0, top=0, width=prs.slide_width, height=prs.slide_height)
                textbox.text = page.extract_text()
            output_path = os.path.join(app.config['CONVERTED_FOLDER'], filename.replace('.pdf', '.pptx'))
            prs.save(output_path)

        elif conversion_type == 'pdf_to_img':
            from pdf2image import convert_from_path
            images = convert_from_path(input_path)
            for i, img in enumerate(images):
                out_img = os.path.join(app.config['CONVERTED_FOLDER'], f'{filename[:-4]}_page{i + 1}.jpg')
                img.save(out_img, 'JPEG')
                output_files.append(out_img)
            
            if compress or len(output_files) > 1:
                zip_path = os.path.join(app.config['CONVERTED_FOLDER'], f"{filename[:-4]}_images.zip")
                with zipfile.ZipFile(zip_path, 'w') as zipf:
                    for img_file in output_files:
                        zipf.write(img_file, os.path.basename(img_file))
                output_path = zip_path
            else:
                output_path = output_files[0]

        elif conversion_type == 'img_to_pdf':
            img = Image.open(input_path)
            if img.mode == 'RGBA':
                img = img.convert('RGB')
            output_path = os.path.join(app.config['CONVERTED_FOLDER'], f"{filename.rsplit('.', 1)[0]}.pdf")
            img.save(output_path, "PDF", resolution=100.0)

        elif conversion_type == 'xlsx_to_pdf':
            df = pd.read_excel(input_path)
            output_path = os.path.join(app.config['CONVERTED_FOLDER'], filename.replace('.xlsx', '.pdf'))
            pdf = FPDF()
            pdf.add_page()
            pdf.set_font("Arial", size=10)
            
            # Add table headers
            cols = df.columns
            for col in cols:
                pdf.cell(40, 10, str(col), border=1)
            pdf.ln()
            
            # Add table rows
            for i in range(len(df)):
                row = df.iloc[i]
                for item in row:
                    pdf.cell(40, 10, str(item), border=1)
                pdf.ln()
            pdf.output(output_path)

        # Clean up uploaded file
        os.remove(input_path)
        
        # For multiple files, clean up individual files if we created a zip
        if conversion_type == 'pdf_to_img' and (compress or len(output_files) > 1):
            for img_file in output_files:
                os.remove(img_file)
        
        return jsonify({
            'success': True,
            'download_url': f'/download/{os.path.basename(output_path)}'
        })
        
    except Exception as e:
        # Clean up files if error occurs
        if os.path.exists(input_path):
            os.remove(input_path)
        for f in output_files:
            if os.path.exists(f):
                os.remove(f)
        if output_path and os.path.exists(output_path):
            os.remove(output_path)
        
        return jsonify({'error': str(e)}), 500

@app.route('/download/<filename>')
def download(filename):
    return send_file(os.path.join(app.config['CONVERTED_FOLDER'], filename), as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True)