# ============================================================
# FORSAKEN AI — Flask Backend (app.py)
# ============================================================

import os
from flask import Flask, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

from routes.image import image_bp
from routes.video import video_bp
from routes.animation import animation_bp

load_dotenv()

app = Flask(__name__)
CORS(app, origins=["*"])

# ─── Config ───────────────────────────────────────────────
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50 MB
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'uploads')
app.config['OUTPUT_FOLDER'] = os.path.join(os.path.dirname(__file__), 'outputs')

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['OUTPUT_FOLDER'], exist_ok=True)

# ─── Register Blueprints ──────────────────────────────────
app.register_blueprint(image_bp,     url_prefix='/api/image')
app.register_blueprint(video_bp,     url_prefix='/api/video')
app.register_blueprint(animation_bp, url_prefix='/api/animation')

# ─── Health Check ─────────────────────────────────────────
@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({
        'success': True,
        'status': 'online',
        'version': '1.0.0',
        'name': 'Forsaken AI Backend',
        'endpoints': {
            'image':     ['/generate', '/edit', '/remove-bg', '/enhance', '/style-transfer', '/portrait', '/logo'],
            'video':     ['/generate', '/from-image'],
            'animation': ['/generate', '/from-image', '/gif'],
        }
    })

@app.route('/', methods=['GET'])
def index():
    return jsonify({'message': '⚡ Forsaken AI Backend is running!', 'docs': '/api/health'})

# ─── Error Handlers ───────────────────────────────────────
@app.errorhandler(413)
def too_large(e):
    return jsonify({'success': False, 'error': 'File too large. Max 50MB.'}), 413

@app.errorhandler(404)
def not_found(e):
    return jsonify({'success': False, 'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def server_error(e):
    return jsonify({'success': False, 'error': 'Internal server error'}), 500

# ─── Run ──────────────────────────────────────────────────
if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_DEBUG', 'true').lower() == 'true'
    if not debug or os.environ.get('WERKZEUG_RUN_MAIN') == 'true':
        print(f'\n⚡ Forsaken AI Backend starting on http://localhost:{port}')
        print(f'   Debug mode: {debug}')
        print(f'   API base: http://localhost:{port}/api\n')
    app.run(host='0.0.0.0', port=port, debug=debug)
