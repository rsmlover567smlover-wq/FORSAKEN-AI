# ⚡ FORSAKEN AI — Setup & Run Guide

Forsaken AI is a modular web platform combining a static frontend with a Python Flask backend to provide AI-powered image generation, editing, background removal, video creation, animation generation, and GIF synthesis.

The backend integrates with OpenAI, Stability AI, Replicate, and local tools, while the frontend offers a polished interface for 10 AI creative tools.

## Project Structure
```
forsaken/
├── frontend/          ← Open index.html in browser (no server needed)
│   ├── index.html     ← Main landing page
│   ├── pages/         ← All 10 AI tool pages
│   ├── css/           ← Styles (main, animations, components)
│   └── js/            ← JavaScript (particles, API client, utils)
├── backend/           ← Python Flask API server
│   ├── app.py         ← Run this to start the backend
│   ├── routes/        ← image.py, video.py, animation.py
│   ├── requirements.txt
│   └── .env.example   ← Copy to .env and add API keys
└── api/
    └── client.ts      ← TypeScript API client (optional)
```

---

## 🚀 Quick Start

### Step 1 — Open the Frontend
Just open `frontend/index.html` in your browser. All 10 tools load immediately in demo mode.

### Step 2 — Start the Backend (for real AI generation)

```powershell
cd backend

# Create virtual environment
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy env file and add your API keys
copy .env.example .env

# Run the server
python app.py
```

Backend runs at: **http://localhost:5000**

---

## 🔑 API Keys Needed

| Service | Used For | Get Key |
|---------|----------|---------|
| **OpenAI** | Image gen (DALL-E 3), Image editing | platform.openai.com |
| **Stability AI** | Stable Diffusion XL | platform.stability.ai |
| **Replicate** | Video, Animation (AnimateDiff, SVD) | replicate.com |
| **remove.bg** | Background removal (or use free `rembg`) | remove.bg/api |
| **Runway ML** | Video generation (Gen-3) | runwayml.com |

> 💡 **Without API keys**: Background removal works locally via `rembg` (free, no key needed). All other tools run in demo mode showing placeholder content.

---

## 🛠️ AI Tools Included

| Page | Tool | AI Model |
|------|------|----------|
| `image-gen.html` | Text → Image | DALL-E 3 / Stable Diffusion XL |
| `image-edit.html` | AI Image Editor | DALL-E 3 Edit |
| `bg-remover.html` | Background Removal | rembg / remove.bg |
| `enhancer.html` | 4x Upscaler | Real-ESRGAN / PIL |
| `style-transfer.html` | 30+ Art Styles | Replicate / PIL |
| `portrait.html` | AI Portraits | DALL-E 3 |
| `video-gen.html` | Text → Video | Zeroscope / Runway Gen-3 |
| `animation-gen.html` | Text → Animation | AnimateDiff / SVD |
| `gif-maker.html` | GIF Creator | Pillow (local) |

---

## 🎨 Tech Stack

- **Frontend**: HTML5, CSS3 (Glassmorphism), Vanilla JavaScript
- **Backend**: Python 3.11+, Flask, Pillow
- **API Client**: TypeScript (`api/client.ts`)
- **Particle System**: Custom WebGL Canvas
- **Fonts**: Space Grotesk + Inter (Google Fonts)

---

## 💡 Free Usage (No API Keys)

Install `rembg` for free local background removal:
```powershell
pip install rembg onnxruntime
```

For GIF creation — works 100% locally, no keys needed.
