import os
import json
import hashlib
import uuid
from flask import Flask, request, jsonify, send_file, send_from_directory
from functools import wraps

from config import UPLOAD_FOLDER, MAX_CONTENT_LENGTH, ALLOWED_EXTENSIONS, ALLOWED_MIME_TYPES

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

# Metadata file path
METADATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'metadata.json')


def safe_filename(filename):
    """
    Sanitize filename to prevent path traversal attacks.
    Removes invalid characters and ensures safe filename.
    """
    # Remove path separators and dangerous characters
    # Only allow alphanumeric, dots, underscores, hyphens
    import re
    # Remove any path components
    base_name = os.path.basename(filename)
    # Remove invalid characters (keep only safe ones)
    safe_name = re.sub(r'[^\w\-\.]', '_', base_name)
    # Ensure it doesn't start with dot (hidden files)
    if safe_name.startswith('.'):
        safe_name = 'file_' + safe_name
    # Limit length
    if len(safe_name) > 200:
        safe_name = safe_name[:200]
    return safe_name


def get_file_metadata():
    """
    Read metadata.json file. Returns dict of files or empty dict if not exists.
    """
    if os.path.exists(METADATA_FILE):
        try:
            with open(METADATA_FILE, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return {}
    return {}


def save_file_metadata(metadata):
    """
    Save metadata to metadata.json file.
    """
    with open(METADATA_FILE, 'w') as f:
        json.dump(metadata, f, indent=2)


def allowed_file(filename):
    """
    Check if the file extension is allowed.
    """
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def validate_mimetype(filename, mimetype):
    """
    Validate that the file's MIME type is allowed.
    """
    return mimetype in ALLOWED_MIME_TYPES


def generate_unique_filename(filename):
    """
    Generate a unique filename using safe_filename + UUID.
    """
    safe_name = safe_filename(filename)
    ext = os.path.splitext(filename)[1].lower()
    unique_id = str(uuid.uuid4())[:8]
    return f"{safe_name}_{unique_id}{ext}"


@app.route('/')
def index():
    """
    Serve the index.html file.
    """
    return send_from_directory('.', 'index.html')


@app.route('/api/file/upload', methods=['POST'])
def upload_file():
    """
    Handle file upload with validation.
    """
    # Check if file is in request
    if 'file' not in request.files:
        return jsonify({
            'success': False,
            'error': 'No file provided'
        }), 400

    file = request.files['file']

    # Check if file is empty
    if file.filename == '':
        return jsonify({
            'success': False,
            'error': 'No file selected'
        }), 400

    # Validate file extension
    if not allowed_file(file.filename):
        return jsonify({
            'success': False,
            'error': f'File type not allowed. Allowed: {", ".join(ALLOWED_EXTENSIONS)}'
        }), 400

    # Get MIME type from request
    mimetype = file.content_type

    # Validate MIME type
    if not validate_mimetype(file.filename, mimetype):
        return jsonify({
            'success': False,
            'error': f'File type not allowed. Allowed: {", ".join(ALLOWED_MIME_TYPES)}'
        }), 400

    # Generate unique safe filename
    original_filename = file.filename
    unique_filename = generate_unique_filename(original_filename)

    # Save file to uploads folder
    try:
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(file_path)

        # Get file size
        file_size = os.path.getsize(file_path)

        # Get upload date
        upload_date = os.path.getmtime(file_path)

        # Update metadata
        metadata = get_file_metadata()
        metadata[unique_filename] = {
            'filename': original_filename,
            'size': file_size,
            'date': upload_date,
            'unique_filename': unique_filename
        }
        save_file_metadata(metadata)

        return jsonify({
            'success': True,
            'message': 'File uploaded successfully',
            'filename': original_filename,
            'unique_filename': unique_filename,
            'size': file_size,
            'date': upload_date
        }), 200

    except IOError as e:
        return jsonify({
            'success': False,
            'error': f'Failed to save file: {str(e)}'
        }), 500


@app.route('/api/file/list', methods=['GET'])
def list_files():
    """
    Return list of uploaded files with metadata.
    """
    metadata = get_file_metadata()

    if not metadata:
        return jsonify({
            'success': True,
            'files': []
        }), 200

    files_list = []
    for unique_filename, info in metadata.items():
        files_list.append({
            'filename': info['filename'],
            'size': info['size'],
            'date': info['date']
        })

    # Sort by date descending (newest first)
    files_list.sort(key=lambda x: x['date'], reverse=True)

    return jsonify({
        'success': True,
        'files': files_list
    }), 200


@app.route('/api/file/download/<filename>', methods=['GET'])
def download_file(filename):
    """
    Download a file by its unique filename.
    """
    metadata = get_file_metadata()

    # Check if file exists in metadata
    if filename not in metadata:
        return jsonify({
            'success': False,
            'error': 'File not found'
        }), 404

    file_info = metadata[filename]
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)

    # Check if file exists on disk
    if not os.path.exists(file_path):
        return jsonify({
            'success': False,
            'error': 'File not found on disk'
        }), 404

    return send_file(
        file_path,
        as_attachment=True,
        download_name=file_info['filename']
    )


@app.route('/api/file/delete/<filename>', methods=['DELETE'])
def delete_file(filename):
    """
    Delete a file by its unique filename.
    """
    metadata = get_file_metadata()

    # Check if file exists in metadata
    if filename not in metadata:
        return jsonify({
            'success': False,
            'error': 'File not found'
        }), 404

    file_info = metadata[filename]
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)

    # Delete file from disk
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
    except IOError as e:
        return jsonify({
            'success': False,
            'error': f'Failed to delete file: {str(e)}'
        }), 500

    # Remove from metadata
    del metadata[filename]
    save_file_metadata(metadata)

    return jsonify({
        'success': True,
        'message': 'File deleted successfully',
        'filename': file_info['filename']
    }), 200


if __name__ == '__main__':
    # Ensure upload folder exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    app.run(debug=True, host='0.0.0.0', port=5000)
