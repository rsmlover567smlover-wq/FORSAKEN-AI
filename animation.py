# ============================================================
# FORSAKEN AI — Animation Routes (routes/animation.py)
# ============================================================

import os, uuid, base64, requests
from io import BytesIO
from flask import Blueprint, request, jsonify, current_app, send_file
from PIL import Image

animation_bp = Blueprint('animation', __name__)

REPLICATE_TOKEN = os.getenv('REPLICATE_API_TOKEN', '')
OPENAI_API_KEY  = os.getenv('OPENAI_API_KEY', '')

def get_output_path(filename):
    return os.path.join(current_app.config['OUTPUT_FOLDER'], filename)

def save_bytes(data: bytes, ext='gif', prefix='anim') -> str:
    filename = f"{prefix}_{uuid.uuid4().hex[:8]}.{ext}"
    out_path = get_output_path(filename)
    with open(out_path, 'wb') as f:
        f.write(data)
    return f'/api/animation/outputs/{filename}'

# ─── 1. Text to Animation ────────────────────────────────
@animation_bp.route('/generate', methods=['POST'])
def generate_animation():
    data   = request.get_json()
    prompt = data.get('prompt', '')
    frames = int(data.get('frames', 24))
    style  = data.get('style', '2d-cartoon')
    loop   = data.get('loop', True)

    if not prompt:
        return jsonify({'success': False, 'error': 'Prompt is required'}), 400

    style_modifiers = {
        '2d-cartoon':  'smooth 2D cartoon animation, vibrant colors, Disney style',
        '3d-render':   '3D rendered animation, Pixar quality, smooth motion',
        'anime':       'anime animation, Japanese style, smooth fluid motion',
        'realistic':   'realistic animation, photorealistic motion, cinematic',
        'pixel':       'pixel art animation, retro 8-bit game style',
        'watercolor':  'watercolor animation, flowing paint, artistic motion',
        'stop-motion': 'stop motion style, clay animation, tactile feel',
    }
    enhanced_prompt = f"{prompt}, {style_modifiers.get(style, '')}, looping animation"

    # Try Replicate AnimateDiff
    if REPLICATE_TOKEN:
        try:
            import replicate
            output = replicate.run(
                "lucataco/animate-diff:beecf59c4aee8d81bf04f0381033dfa10dc16e845b4ae00d281e2fa377e48a9f",
                input={
                    'prompt': enhanced_prompt,
                    'n_prompt': 'bad quality, blurry, watermark',
                    'motion_module': 'mm_sd_v15_v2.ckpt',
                    'steps': 25,
                    'guidance_scale': 7.5,
                    'width': 512,
                    'height': 512,
                }
            )
            gif_url = str(output)
            resp = requests.get(gif_url, timeout=120)
            url = save_bytes(resp.content, 'gif', 'animdiff')
            return jsonify({'success': True, 'url': url, 'model': 'animatediff'})
        except Exception as e:
            print(f'AnimateDiff error: {e}')

    # Fallback: generate frames with DALL-E and stitch into GIF
    if OPENAI_API_KEY:
        try:
            frames_to_gen = min(frames, 8)  # limit API calls
            images = []
            for i in range(frames_to_gen):
                resp = requests.post(
                    'https://api.openai.com/v1/images/generations',
                    headers={'Authorization': f'Bearer {OPENAI_API_KEY}', 'Content-Type': 'application/json'},
                    json={
                        'model': 'dall-e-3',
                        'prompt': f"{enhanced_prompt}, frame {i+1} of {frames_to_gen}, animation keyframe",
                        'n': 1, 'size': '512x512',
                    },
                    timeout=60
                )
                resp.raise_for_status()
                img_url = resp.json()['data'][0]['url']
                img_resp = requests.get(img_url, timeout=30)
                img = Image.open(BytesIO(img_resp.content)).convert('RGBA').resize((512, 512))
                images.append(img)

            if images:
                gif_buf = BytesIO()
                images[0].save(
                    gif_buf, format='GIF',
                    save_all=True, append_images=images[1:],
                    optimize=True, duration=100, loop=0 if loop else 1
                )
                url = save_bytes(gif_buf.getvalue(), 'gif', 'dalle_anim')
                return jsonify({'success': True, 'url': url, 'model': 'dalle-frames', 'frames': len(images)})
        except Exception as e:
            print(f'DALL-E animation error: {e}')

    return jsonify({'success': False, 'error': 'Add REPLICATE_API_TOKEN or OPENAI_API_KEY to .env'}), 503

# ─── 2. Image to Animation ───────────────────────────────
@animation_bp.route('/from-image', methods=['POST'])
def image_to_animation():
    if 'image' not in request.files:
        return jsonify({'success': False, 'error': 'No image provided'}), 400

    file     = request.files['image']
    motion   = request.form.get('motion', 'zoom')
    strength = float(request.form.get('strength', 5)) / 10.0

    if REPLICATE_TOKEN:
        try:
            import replicate
            img_data = file.read()
            img_b64  = f"data:{file.content_type};base64,{base64.b64encode(img_data).decode()}"
            output = replicate.run(
                "stability-ai/stable-video-diffusion:3f0457e4619daac51203dedb472816fd4af51f3149fa7a9e0b5ffcf1b8172438",
                input={
                    'input_image': img_b64,
                    'video_length': '14_frames_with_svd',
                    'motion_bucket_id': int(strength * 127),
                }
            )
            video_url = str(output)
            resp = requests.get(video_url, timeout=120)
            url = save_bytes(resp.content, 'mp4', 'img2anim')
            return jsonify({'success': True, 'url': url})
        except Exception as e:
            print(f'Image-to-animation error: {e}')

    # Fallback: PIL zoom/pan animation
    try:
        img  = Image.open(file.stream).convert('RGBA').resize((512, 512))
        frames = []
        for i in range(16):
            t = i / 15.0
            if motion == 'zoom':
                scale = 1.0 + strength * t * 0.3
                new_w = int(img.width * scale)
                new_h = int(img.height * scale)
                frame = img.resize((new_w, new_h), Image.LANCZOS)
                left = (new_w - 512) // 2
                top  = (new_h - 512) // 2
                frame = frame.crop((left, top, left+512, top+512))
            elif motion == 'pan':
                offset = int(strength * t * 80)
                frame  = img.transform(img.size, Image.AFFINE, (1,0,offset,0,1,0))
            else:
                frame = img
            frames.append(frame.convert('RGBA'))

        gif_buf = BytesIO()
        frames[0].save(
            gif_buf, format='GIF', save_all=True,
            append_images=frames[1:], optimize=True, duration=80, loop=0
        )
        url = save_bytes(gif_buf.getvalue(), 'gif', 'pil_anim')
        return jsonify({'success': True, 'url': url, 'method': 'pil'})
    except Exception as e:
        print(f'PIL animation error: {e}')
        return jsonify({'success': False, 'error': str(e)}), 500

# ─── 3. GIF Creator ──────────────────────────────────────
@animation_bp.route('/gif', methods=['POST'])
def create_gif():
    files = request.files.getlist('images')
    if len(files) < 2:
        return jsonify({'success': False, 'error': 'Upload at least 2 images'}), 400

    fps        = int(request.form.get('fps', 12))
    loop       = int(request.form.get('loop', 0))
    width      = int(request.form.get('width', 480))
    transition = request.form.get('transition', 'none')

    duration_ms = max(1000 // fps, 33)  # milliseconds per frame

    try:
        frames = []
        for f in files:
            img = Image.open(f.stream).convert('RGBA')
            # Resize maintaining aspect ratio
            ratio  = width / img.width
            height = int(img.height * ratio)
            img    = img.resize((width, height), Image.LANCZOS)
            frames.append(img)

        # Add transition frames
        if transition == 'fade' and len(frames) > 1:
            expanded = []
            for i in range(len(frames)):
                expanded.append(frames[i])
                if i < len(frames) - 1:
                    # 4 fade frames between each pair
                    for t in range(1, 5):
                        alpha = t / 5.0
                        blended = Image.blend(
                            frames[i].convert('RGBA'),
                            frames[i+1].convert('RGBA'),
                            alpha
                        )
                        expanded.append(blended)
            frames = expanded
            duration_ms = max(duration_ms // 2, 33)

        gif_buf = BytesIO()
        frames[0].save(
            gif_buf, format='GIF', save_all=True,
            append_images=frames[1:], optimize=True,
            duration=duration_ms, loop=loop
        )
        url = save_bytes(gif_buf.getvalue(), 'gif', 'created')
        return jsonify({
            'success': True, 'url': url,
            'frames': len(frames), 'fps': fps, 'width': width
        })
    except Exception as e:
        print(f'GIF creation error: {e}')
        return jsonify({'success': False, 'error': str(e)}), 500

# ─── Serve outputs ────────────────────────────────────────
@animation_bp.route('/outputs/<filename>')
def serve_output(filename):
    return send_file(get_output_path(filename))
