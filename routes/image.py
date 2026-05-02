# ============================================================
# FORSAKEN AI — Image Routes (routes/image.py)
# ============================================================

import os, uuid, base64, requests
from io import BytesIO
from flask import Blueprint, request, jsonify, current_app, send_file
from PIL import Image, ImageFilter, ImageEnhance

image_bp = Blueprint('image', __name__)

OPENAI_API_KEY  = os.getenv('OPENAI_API_KEY', '')
STABILITY_KEY   = os.getenv('STABILITY_API_KEY', '')
REPLICATE_TOKEN = os.getenv('REPLICATE_API_TOKEN', '')

def save_image_from_url(image_url: str, prefix='img') -> str:
    """Download an image URL and save to outputs folder."""
    response = requests.get(image_url, timeout=30)
    response.raise_for_status()
    filename = f"{prefix}_{uuid.uuid4().hex[:8]}.png"
    out_path = os.path.join(current_app.config['OUTPUT_FOLDER'], filename)
    with open(out_path, 'wb') as f:
        f.write(response.content)
    return f'/outputs/{filename}'

def save_pil_image(img: Image.Image, prefix='img') -> str:
    """Save PIL image to outputs folder."""
    filename = f"{prefix}_{uuid.uuid4().hex[:8]}.png"
    out_path = os.path.join(current_app.config['OUTPUT_FOLDER'], filename)
    img.save(out_path)
    return f'/outputs/{filename}'

def get_output_path(filename: str):
    return os.path.join(current_app.config['OUTPUT_FOLDER'], filename)

# ─── Serve output files ───────────────────────────────────
@image_bp.route('/outputs/<filename>')
def serve_output(filename):
    return send_file(get_output_path(filename))

# ─── 1. Text to Image ─────────────────────────────────────
@image_bp.route('/generate', methods=['POST'])
def generate_image():
    data = request.get_json()
    prompt          = data.get('prompt', '')
    style           = data.get('style', 'photorealistic')
    size            = data.get('size', '1024x1024')
    quality         = data.get('quality', 'hd')
    negative_prompt = data.get('negative_prompt', '')

    if not prompt:
        return jsonify({'success': False, 'error': 'Prompt is required'}), 400

    # Build style-enhanced prompt
    style_modifiers = {
        'photorealistic': 'photorealistic, ultra-detailed, 8K, professional photography',
        'digital-art':    'digital art, vibrant colors, concept art, ArtStation trending',
        'anime':          'anime style, manga, Japanese animation, Studio Ghibli inspired',
        'oil-painting':   'oil painting, classical art, brushstrokes visible, museum quality',
        'watercolor':     'watercolor painting, soft colors, fluid, artistic',
        'sketch':         'pencil sketch, hand-drawn, detailed linework',
        '3d-render':      '3D render, Blender, octane render, photorealistic 3D',
        'pixel-art':      'pixel art, 16-bit, retro game style',
        'cyberpunk':      'cyberpunk, neon lights, futuristic city, blade runner style',
        'fantasy':        'fantasy art, magical, epic, detailed world-building',
    }
    enhanced_prompt = f"{prompt}, {style_modifiers.get(style, '')}"

    # Try OpenAI DALL-E 3 first
    if OPENAI_API_KEY:
        try:
            resp = requests.post(
                'https://api.openai.com/v1/images/generations',
                headers={'Authorization': f'Bearer {OPENAI_API_KEY}', 'Content-Type': 'application/json'},
                json={
                    'model': 'dall-e-3',
                    'prompt': enhanced_prompt,
                    'n': 1,
                    'size': size,
                    'quality': quality,
                    'response_format': 'url'
                },
                timeout=60
            )
            resp.raise_for_status()
            result = resp.json()
            image_url = result['data'][0]['url']
            saved_url = save_image_from_url(image_url, 'dalle')
            return jsonify({'success': True, 'url': saved_url, 'model': 'dall-e-3', 'prompt': enhanced_prompt})
        except Exception as e:
            print(f'OpenAI error: {e}')

    # Try Stability AI
    if STABILITY_KEY:
        try:
            w, h = map(int, size.split('x'))
            resp = requests.post(
                'https://api.stability.ai/v1/generation/stable-diffusion-xl-1024-v1-0/text-to-image',
                headers={'Authorization': f'Bearer {STABILITY_KEY}', 'Accept': 'application/json'},
                json={
                    'text_prompts': [
                        {'text': enhanced_prompt, 'weight': 1},
                        {'text': negative_prompt or 'blurry, low quality, distorted', 'weight': -1}
                    ],
                    'cfg_scale': 7,
                    'height': min(h, 1024),
                    'width': min(w, 1024),
                    'samples': 1,
                    'steps': 30,
                }
            )
            resp.raise_for_status()
            img_b64 = resp.json()['artifacts'][0]['base64']
            img = Image.open(BytesIO(base64.b64decode(img_b64)))
            saved_url = save_pil_image(img, 'sdxl')
            return jsonify({'success': True, 'url': saved_url, 'model': 'sdxl'})
        except Exception as e:
            print(f'Stability error: {e}')

    return jsonify({'success': False, 'error': 'No AI API keys configured. Add OPENAI_API_KEY or STABILITY_API_KEY to .env'}), 503

# ─── 2. Background Removal ───────────────────────────────
@image_bp.route('/remove-bg', methods=['POST'])
def remove_background():
    if 'image' not in request.files:
        return jsonify({'success': False, 'error': 'No image provided'}), 400
    file = request.files['image']
    img_data = file.read()

    # Try remove.bg API
    removebg_key = os.getenv('REMOVEBG_API_KEY', '')
    if removebg_key:
        try:
            resp = requests.post(
                'https://api.remove.bg/v1.0/removebg',
                headers={'X-Api-Key': removebg_key},
                files={'image_file': ('image.png', img_data, file.content_type)},
                data={'size': 'auto'},
                timeout=30
            )
            resp.raise_for_status()
            img = Image.open(BytesIO(resp.content))
            saved_url = save_pil_image(img, 'nobg')
            return jsonify({'success': True, 'url': saved_url})
        except Exception as e:
            print(f'remove.bg error: {e}')

    # Fallback: local rembg (pip install rembg)
    try:
        from rembg import remove as rembg_remove
        output_data = rembg_remove(img_data)
        img = Image.open(BytesIO(output_data))
        saved_url = save_pil_image(img, 'nobg')
        return jsonify({'success': True, 'url': saved_url, 'method': 'rembg'})
    except ImportError:
        pass
    except Exception as e:
        print(f'rembg error: {e}')

    return jsonify({'success': False, 'error': 'Install rembg or add REMOVEBG_API_KEY to .env'}), 503

# ─── 3. Image Enhancement ────────────────────────────────
@image_bp.route('/enhance', methods=['POST'])
def enhance_image():
    if 'image' not in request.files:
        return jsonify({'success': False, 'error': 'No image provided'}), 400

    file = request.files['image']
    scale       = int(request.form.get('scale', 2))
    sharpness   = int(request.form.get('sharpness', 50))
    denoise     = request.form.get('denoise', 'true').lower() == 'true'
    color_corr  = request.form.get('color_correct', 'true').lower() == 'true'

    img = Image.open(file.stream).convert('RGBA')

    # Upscale
    new_w = img.width * scale
    new_h = img.height * scale
    img = img.resize((new_w, new_h), Image.LANCZOS)

    # Convert for PIL filters
    img_rgb = img.convert('RGB')

    # Sharpness
    if sharpness > 50:
        factor = 1 + (sharpness - 50) / 50
        img_rgb = ImageEnhance.Sharpness(img_rgb).enhance(factor)

    # Denoise (simple blur for demo)
    if denoise:
        img_rgb = img_rgb.filter(ImageFilter.MedianFilter(size=3))

    # Color correction
    if color_corr:
        img_rgb = ImageEnhance.Contrast(img_rgb).enhance(1.1)
        img_rgb = ImageEnhance.Color(img_rgb).enhance(1.1)

    # Try Real-ESRGAN for proper upscaling
    try:
        import numpy as np
        from realesrgan import RealESRGANer
        from basicsr.archs.rrdbnet_arch import RRDBNet
        # If realesrgan available, use it (requires model download)
    except ImportError:
        pass  # Fall back to PIL upscaling

    saved_url = save_pil_image(img_rgb, 'enhanced')
    return jsonify({'success': True, 'url': saved_url, 'width': new_w, 'height': new_h, 'scale': scale})

# ─── 4. Style Transfer ───────────────────────────────────
@image_bp.route('/style-transfer', methods=['POST'])
def style_transfer():
    if 'image' not in request.files:
        return jsonify({'success': False, 'error': 'No image provided'}), 400

    file     = request.files['image']
    style    = request.form.get('style', 'van-gogh')
    strength = float(request.form.get('strength', 0.7))

    # Use Replicate for style transfer (e.g., style-transfer model)
    if REPLICATE_TOKEN:
        try:
            import replicate
            img_b64 = base64.b64encode(file.read()).decode()
            output = replicate.run(
                "suno-ai/bark:b76242b40d67c76ab6742e987628a2a9ac019e11d56ab96c4e91ce03b79b2787",
                input={'image': f'data:image/png;base64,{img_b64}', 'style': style, 'strength': strength}
            )
            return jsonify({'success': True, 'url': str(output)})
        except Exception as e:
            print(f'Replicate error: {e}')

    # Fallback: Simple PIL-based style simulation
    img = Image.open(file.stream).convert('RGB')
    w, h = img.size

    style_filters = {
        'van-gogh':    lambda i: ImageEnhance.Color(i.filter(ImageFilter.SMOOTH_MORE)).enhance(1.8),
        'sketch':      lambda i: i.convert('L').filter(ImageFilter.FIND_EDGES).convert('RGB'),
        'watercolor':  lambda i: ImageEnhance.Color(i.filter(ImageFilter.SMOOTH)).enhance(0.7),
        'oil-paint':   lambda i: ImageEnhance.Contrast(i.filter(ImageFilter.SHARPEN)).enhance(1.3),
    }

    transform = style_filters.get(style, lambda i: ImageEnhance.Color(i).enhance(1.5))
    try:
        styled = transform(img)
    except Exception:
        styled = img

    saved_url = save_pil_image(styled, 'styled')
    return jsonify({'success': True, 'url': saved_url, 'style': style})

# ─── 5. AI Image Edit ────────────────────────────────────
@image_bp.route('/edit', methods=['POST'])
def edit_image():
    if 'image' not in request.files:
        return jsonify({'success': False, 'error': 'No image provided'}), 400

    file        = request.files['image']
    instruction = request.form.get('instruction', '')

    if not instruction:
        return jsonify({'success': False, 'error': 'Instruction required'}), 400

    # Try OpenAI DALL-E edit endpoint
    if OPENAI_API_KEY:
        try:
            img = Image.open(file.stream).convert('RGBA')
            buf = BytesIO()
            img.save(buf, format='PNG')
            buf.seek(0)
            resp = requests.post(
                'https://api.openai.com/v1/images/edits',
                headers={'Authorization': f'Bearer {OPENAI_API_KEY}'},
                files={'image': ('image.png', buf, 'image/png')},
                data={'prompt': instruction, 'n': 1, 'size': '1024x1024'},
                timeout=60
            )
            resp.raise_for_status()
            url = resp.json()['data'][0]['url']
            saved_url = save_image_from_url(url, 'edited')
            return jsonify({'success': True, 'url': saved_url})
        except Exception as e:
            print(f'OpenAI edit error: {e}')

    return jsonify({'success': False, 'error': 'Add OPENAI_API_KEY to .env for AI editing'}), 503

# ─── 6. Portrait Generator ───────────────────────────────
@image_bp.route('/portrait', methods=['POST'])
def generate_portrait():
    data    = request.get_json()
    prompt  = data.get('prompt', '')
    style   = data.get('style', 'professional')
    bg      = data.get('background', 'studio')
    lighting= data.get('lighting', 'studio')

    style_map = {
        'professional': 'professional studio headshot, sharp focus, neutral background, DSLR quality',
        'artistic':     'artistic portrait, creative lighting, fine art photography',
        'fantasy':      'fantasy character portrait, magical, epic, detailed armor',
        'anime':        'anime character portrait, Japanese animation style, expressive eyes',
        'cyberpunk':    'cyberpunk portrait, neon glow, futuristic, Blade Runner aesthetic',
    }
    bg_map = {
        'studio':  'neutral studio background, professional',
        'gradient':'gradient background, colorful',
        'nature':  'outdoor nature background, bokeh effect',
        'city':    'urban city skyline background',
    }
    light_map = {
        'studio':  'studio lighting, softbox, professional',
        'natural': 'natural window lighting, soft shadows',
        'dramatic':'dramatic Rembrandt lighting, deep shadows',
        'golden':  'golden hour warm lighting',
        'neon':    'neon glow lighting, cyberpunk atmosphere',
    }

    full_prompt = f"Portrait of {prompt}, {style_map.get(style,'')}, {bg_map.get(bg,'')}, {light_map.get(lighting,'')}, ultra-high quality, 4K"

    if OPENAI_API_KEY:
        try:
            resp = requests.post(
                'https://api.openai.com/v1/images/generations',
                headers={'Authorization': f'Bearer {OPENAI_API_KEY}', 'Content-Type': 'application/json'},
                json={'model': 'dall-e-3', 'prompt': full_prompt, 'n': 1, 'size': '1024x1024', 'quality': 'hd'},
                timeout=60
            )
            resp.raise_for_status()
            url = resp.json()['data'][0]['url']
            saved = save_image_from_url(url, 'portrait')
            return jsonify({'success': True, 'url': saved})
        except Exception as e:
            print(f'Portrait gen error: {e}')

    return jsonify({'success': False, 'error': 'Add OPENAI_API_KEY to .env for portrait generation'}), 503
