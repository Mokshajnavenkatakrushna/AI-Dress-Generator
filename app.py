import os
import uuid
from flask import Flask, render_template, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename

# We will implement these shortly
from utils.segmentation import segment_clothing
from utils.image_utils import detect_and_preserve_face, merge_faces
from model.diffusion_pipeline import load_models, generate_dress

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['OUTPUT_FOLDER'] = 'outputs'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB max

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['OUTPUT_FOLDER'], exist_ok=True)

print("Initializing models... This may take a while as it downloads weights if not present.")
pipeline, sam_model, sam_processor = load_models()
print("Models loaded successfully.")

@app.route('/')
def index():
    return render_template('upload.html')

@app.route('/upload', methods=['POST'])
def process_image():
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['file']
    prompt = request.form.get('prompt', 'add suit')
    
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
        
    if file:
        filename = secure_filename(file.filename)
        unique_id = str(uuid.uuid4())
        ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else 'jpg'
        input_filename = f"{unique_id}_input.{ext}"
        input_path = os.path.join(app.config['UPLOAD_FOLDER'], input_filename)
        file.save(input_path)
        
        # 1. Detect and separate face safely
        face_info = detect_and_preserve_face(input_path)
        
        # 2. Segment clothing using SAM
        mask_image = segment_clothing(input_path, sam_model, sam_processor, face_info)
        
        # 3. Generate new dress using Diffusers
        output_image = generate_dress(pipeline, input_path, mask_image, prompt)
        
        # 4. Merge original face back to ensure strict identity preservation
        final_image = merge_faces(output_image, face_info)
        
        output_filename = f"{unique_id}_output.png"
        output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)
        final_image.save(output_path)
        
        return render_template('result.html', original=input_filename, result=output_filename)

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/outputs/<filename>')
def output_file(filename):
    return send_from_directory(app.config['OUTPUT_FOLDER'], filename)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
