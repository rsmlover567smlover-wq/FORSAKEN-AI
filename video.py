# ============================================================
# FORSAKEN AI — Video Routes (routes/video.py)
# ============================================================

import os, uuid, requests
from flask import Blueprint, request, jsonify, current_app, send_file

video_bp = Blueprint('video', __name__)

REPLICATE_TOKEN = os.getenv('REPLICATE_API_TOKEN', '')
RUNWAY_KEY      = os.getenv('RUNWAY_API_KEY', '')

def get_output_path(filename):
    return os.path.join(current_app.config['OUTPUT_FOLDER'], filename)

# ─── 1. Text to Video ─────────────────────────────────────
@video_bp.route('/generate', methods=['POST'])
def generate_video():
    data         = request.get_json()
    prompt       = data.get('prompt', '')
    duration     = int(data.get('duration', 5))
    fps          = int(data.get('fps', 24))
    style        = data.get('style', 'cinematic')
    aspect_ratio = data.get('aspect_ratio', '16:9')

    if not prompt:
        return jsonify({'success': False, 'error': 'Prompt is required'}), 400

    style_modifiers = {
        'cinematic':    'cinematic, epic, film quality, professional cinematography, 4K',
        'anime':        'anime style, Japanese animation, vibrant, smooth motion',
        'documentary':  'documentary style, realistic, natural motion, professional',
        'timelapse':    'timelapse, fast motion, time condensed, smooth transitions',
        'fantasy':      'fantasy world, magical, epic, high production value',
        'sci-fi':       'sci-fi, futuristic, space, advanced technology',
        'nature':       'nature documentary, beautiful landscapes, National Geographic quality',
        'abstract':     'abstract art, flowing colors, artistic, experimental',
    }
    enhanced_prompt = f"{prompt}, {style_modifiers.get(style, '')}"

    # Try Replicate (e.g., zeroscope or stable-video-diffusion)
    if REPLICATE_TOKEN:
        try:
            import replicate
            output = replicate.run(
                "anotherjesse/zeroscope-v2-xl:9f747673945c62801b13b84701c783929c0ee784e4748ec062204894dda1a351",
                input={
                    'prompt': enhanced_prompt,
                    'num_frames': duration * fps,
                    'fps': fps,
                    'width': 1024 if '16:9' in aspect_ratio else 576,
                    'height': 576 if '16:9' in aspect_ratio else 1024,
                }
            )
            video_url = str(output)
            # Download and save
            resp = requests.get(video_url, timeout=120)
            filename = f"video_{uuid.uuid4().hex[:8]}.mp4"
            out_path = get_output_path(filename)
            with open(out_path, 'wb') as f:
                f.write(resp.content)
            return jsonify({'success': True, 'url': f'/api/video/outputs/{filename}', 'model': 'zeroscope'})
        except Exception as e:
            print(f'Replicate video error: {e}')

    # Try Runway ML
    if RUNWAY_KEY:
        try:
            resp = requests.post(
                'https://api.runwayml.com/v1/image_to_video',
                headers={'Authorization': f'Bearer {RUNWAY_KEY}', 'Content-Type': 'application/json'},
                json={'promptText': enhanced_prompt, 'model': 'gen3a_turbo', 'duration': duration},
                timeout=120
            )
            resp.raise_for_status()
            task_id = resp.json().get('id')
            # Poll for result
            for _ in range(30):
                import time; time.sleep(3)
                poll = requests.get(
                    f'https://api.runwayml.com/v1/tasks/{task_id}',
                    headers={'Authorization': f'Bearer {RUNWAY_KEY}'}
                )
                status = poll.json().get('status')
                if status == 'SUCCEEDED':
                    url = poll.json()['output'][0]
                    return jsonify({'success': True, 'url': url, 'model': 'runway-gen3'})
                elif status == 'FAILED':
                    break
        except Exception as e:
            print(f'Runway error: {e}')

    return jsonify({
        'success': False,
        'error': 'Add REPLICATE_API_TOKEN or RUNWAY_API_KEY to .env for video generation'
    }), 503

# ─── 2. Image to Video ────────────────────────────────────
@video_bp.route('/from-image', methods=['POST'])
def image_to_video():
    if 'image' not in request.files:
        return jsonify({'success': False, 'error': 'No image provided'}), 400

    file     = request.files['image']
    duration = int(request.form.get('duration', 4))
    motion   = request.form.get('motion', 'medium')

    if REPLICATE_TOKEN:
        try:
            import base64, replicate
            img_data = file.read()
            img_b64  = f"data:{file.content_type};base64,{base64.b64encode(img_data).decode()}"
            motion_map = {'low': 64, 'medium': 100, 'high': 127}
            output = replicate.run(
                "stability-ai/stable-video-diffusion:3f0457e4619daac51203dedb472816fd4af51f3149fa7a9e0b5ffcf1b8172438",
                input={
                    'input_image': img_b64,
                    'video_length': '25_frames_with_svd_xt',
                    'sizing_strategy': 'maintain_aspect_ratio',
                    'motion_bucket_id': motion_map.get(motion, 100),
                    'frames_per_second': 6,
                }
            )
            video_url = str(output)
            resp = requests.get(video_url, timeout=120)
            filename = f"img2vid_{uuid.uuid4().hex[:8]}.mp4"
            out_path = get_output_path(filename)
            with open(out_path, 'wb') as f:
                f.write(resp.content)
            return jsonify({'success': True, 'url': f'/api/video/outputs/{filename}'})
        except Exception as e:
            print(f'Image-to-video error: {e}')

    return jsonify({'success': False, 'error': 'Add REPLICATE_API_TOKEN to .env'}), 503

# ─── Serve video outputs ──────────────────────────────────
@video_bp.route('/outputs/<filename>')
def serve_output(filename):
    return send_file(get_output_path(filename))
