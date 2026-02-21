import os
import json
import tempfile
import logging
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from werkzeug.utils import secure_filename
import subprocess
import time
import secrets
import uuid
from datetime import datetime

# Configure logging - Set to INFO to reduce console noise
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("xtrakt_web")

# Create the Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", secrets.token_hex(16))

# Create necessary directories
os.makedirs("uploads", exist_ok=True)
os.makedirs("exports", exist_ok=True)

ALLOWED_EXTENSIONS = {'md', 'txt', 'markdown'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    """Render the main page."""
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    """Handle file upload and processing."""
    if 'file' not in request.files:
        flash('No file part', 'danger')
        return redirect(request.url)
        
    file = request.files['file']
    
    if file.filename == '':
        flash('No selected file', 'danger')
        return redirect(request.url)
        
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        filepath = os.path.join('uploads', filename)
        file.save(filepath)
        
        # Get processing options
        mode = request.form.get('mode', 'pipeline')
        modules = request.form.get('modules', 'metadata,dialogue,flags')
        debug = 'debug' in request.form
        profile = 'profile' in request.form
        validate = 'validate' in request.form
        
        # Process the file
        results = process_file(filepath, mode, modules, debug, profile, validate)
        
        # Store results in a JSON file to avoid Flask session size limits (4KB)
        results_id = str(uuid.uuid4())
        results_filename = f"results_{results_id}.json"
        results_path = os.path.join('uploads', results_filename)
        
        with open(results_path, 'w') as f:
            json.dump(results, f)
            
        session['results_id'] = results_id
        session['input_file'] = filename
        
        # Redirect to results page
        return redirect(url_for('results'))
        
    flash('Invalid file type. Please upload a markdown or text file.', 'danger')
    return redirect(request.url)

@app.route('/results')
def results():
    """Display processing results."""
    results_id = session.get('results_id')
    if not results_id:
        flash('No processing results found', 'warning')
        return redirect(url_for('index'))
        
    results_path = os.path.join('uploads', f"results_{results_id}.json")
    if not os.path.exists(results_path):
        flash('Results file not found or expired', 'danger')
        return redirect(url_for('index'))
        
    try:
        with open(results_path, 'r') as f:
            results = json.load(f)
    except Exception as e:
        logger.error(f"Failed to load results file: {e}")
        flash('Failed to load results data', 'danger')
        return redirect(url_for('index'))
        
    input_file = session.get('input_file', 'unknown.md')
    return render_template('results.html', 
        results=results, 
        input_file=input_file,
        datetime=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    )

@app.route('/api/parse', methods=['POST'])
def api_parse():
    """API endpoint for parsing content without file upload."""
    content = request.json.get('content')
    if not content:
        return jsonify({'error': 'No content provided'}), 400
        
    mode = request.json.get('mode', 'pipeline')
    modules = request.json.get('modules', 'metadata,dialogue,flags')
    debug = request.json.get('debug', False)
    profile = request.json.get('profile', False)
    validate = request.json.get('validate', False)
    
    # Write content to a temporary file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as temp:
        temp.write(content)
        temp_path = temp.name
        
    try:
        # Process the file
        results = process_file(temp_path, mode, modules, debug, profile, validate)
        return jsonify(results)
    finally:
        # Clean up temporary file
        os.unlink(temp_path)

@app.route('/api/export/<format>/<module>')
def api_export(format, module):
    """API endpoint for downloading exported data."""
    if 'input_file' not in session:
        return jsonify({'error': 'No input file found'}), 404
        
    input_file = session['input_file']
    base_name = os.path.splitext(input_file)[0]
    
    if format == 'json':
        export_path = os.path.join('exports', f"{base_name}.{module}.json")
        if not os.path.exists(export_path):
            return jsonify({'error': f'No {module} export found'}), 404
            
        with open(export_path, 'r') as f:
            return jsonify(json.load(f))
            
    elif format == 'csv':
        # For CSV, we need to check which CSV files exist for this module
        csv_files = [f for f in os.listdir('exports') if f.startswith(f"{base_name}.{module}.") and f.endswith('.csv')]
        
        if not csv_files:
            return jsonify({'error': f'No CSV exports found for {module}'}), 404
            
        csv_data = {}
        for csv_file in csv_files:
            key = csv_file.split('.')[-2]  # Extract the part before .csv
            with open(os.path.join('exports', csv_file), 'r') as f:
                csv_data[key] = f.read()
                
        return jsonify(csv_data)
        
    else:
        return jsonify({'error': 'Invalid export format'}), 400

def process_file(filepath, mode, modules, debug, profile, validate):
    """Process a file using the parser."""
    logger.info(f"Processing file: {filepath}")
    
    # Build command
    cmd = ['python', 'parser_main.py', mode, '--input', filepath]
    
    if mode == 'direct':
        cmd.extend(['--modules', modules])
        
    if debug:
        cmd.append('--debug')
        
    if profile:
        cmd.append('--profile')
        
    if validate:
        cmd.append('--validate')
        
    # Run parser
    logger.debug(f"Running command: {' '.join(cmd)}")
    start_time = time.time()
    
    try:
        process = subprocess.run(cmd, capture_output=True, text=True, check=True)
        
        # Get stdout and stderr
        stdout = process.stdout
        stderr = process.stderr
        
    except subprocess.CalledProcessError as e:
        logger.error(f"Parser process failed: {e}")
        return {
            'success': False,
            'error': str(e),
            'stdout': e.stdout,
            'stderr': e.stderr,
            'duration': time.time() - start_time,
            'modules': {}
        }
        
    # Get the results
    results = {
        'success': True,
        'stdout': stdout,
        'stderr': stderr,
        'duration': time.time() - start_time,
        'modules': {}
    }
    
    # Load exports
    base_name = os.path.splitext(os.path.basename(filepath))[0]
    module_list = modules.split(',') if mode == 'direct' else ['metadata', 'dialogue', 'flags']
    
    for module in module_list:
        json_path = os.path.join('exports', f"{base_name}.{module}.json")
        if os.path.exists(json_path):
            with open(json_path, 'r') as f:
                try:
                    module_data = json.load(f)
                    results['modules'][module] = module_data
                except json.JSONDecodeError:
                    results['modules'][module] = {'error': 'Failed to parse JSON'}
        else:
            results['modules'][module] = {'error': 'Export file not found'}
            
    return results

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    
    # Print nice startup banner
    print("\n" + "*"*60)
    print("🚀 XTRAKT NARRATIVE PARSER IS READY")
    print("🌐 Web Interface: http://127.0.0.1:5000")
    print("📂 Artifacts directory: " + os.path.abspath("exports"))
    print("*"*60 + "\n")
    
    # Run the app
    app.run(host='0.0.0.0', port=port, debug=False)
