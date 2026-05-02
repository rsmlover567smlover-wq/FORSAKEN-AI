// ============================================================
// FORSAKEN AI — TypeScript API Client (api/client.ts)
// Compiled to JS, used by Node/TS services
// ============================================================

interface GenerateImageOptions {
  prompt: string;
  style?: string;
  size?: '256x256' | '512x512' | '1024x1024' | '1024x1792' | '1792x1024';
  quality?: 'standard' | 'hd';
  negative_prompt?: string;
}

interface GenerateVideoOptions {
  prompt: string;
  duration?: number;
  fps?: number;
  style?: string;
  aspect_ratio?: '16:9' | '9:16' | '1:1' | '4:3';
}

interface GenerateAnimationOptions {
  prompt: string;
  frames?: number;
  style?: string;
  loop?: boolean;
}

interface APIResponse<T = any> {
  success: boolean;
  data?: T;
  error?: string;
  message?: string;
}

interface ImageResult {
  url: string;
  width: number;
  height: number;
  format: string;
  seed?: number;
}

interface VideoResult {
  url: string;
  duration: number;
  fps: number;
  format: string;
}

const API_BASE_URL =
  (typeof process !== 'undefined' && process.env?.API_BASE_URL)
    ? process.env.API_BASE_URL
    : 'http://localhost:5000/api';

async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<APIResponse<T>> {
  const url = `${API_BASE_URL}${endpoint}`;
  const headers: Record<string, string> = {};

  if (!(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
  }

  const existingHeaders: Record<string, string> =
    options.headers && !(options.headers instanceof Headers)
      ? (Array.isArray(options.headers)
          ? Object.fromEntries(options.headers)
          : (options.headers as Record<string, string>))
      : {};

  const response = await fetch(url, {
    ...options,
    headers: { ...headers, ...existingHeaders },
  });

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data.error || `HTTP ${response.status}`);
  }

  return data;
}

// ─── Image APIs ───────────────────────────────────────────

export async function generateImage(
  opts: GenerateImageOptions
): Promise<APIResponse<ImageResult>> {
  return apiRequest<ImageResult>('/image/generate', {
    method: 'POST',
    body: JSON.stringify(opts),
  });
}

export async function removeBackground(
  imageBlob: Blob,
  filename: string
): Promise<APIResponse<ImageResult>> {
  const fd = new FormData();
  fd.append('image', imageBlob, filename);
  return apiRequest<ImageResult>('/image/remove-bg', { method: 'POST', body: fd });
}

export async function enhanceImage(
  imageBlob: Blob,
  filename: string,
  options: { scale?: number; denoise?: boolean } = {}
): Promise<APIResponse<ImageResult>> {
  const fd = new FormData();
  fd.append('image', imageBlob, filename);
  Object.entries(options).forEach(([k, v]) => fd.append(k, String(v)));
  return apiRequest<ImageResult>('/image/enhance', { method: 'POST', body: fd });
}

export async function styleTransfer(
  imageBlob: Blob,
  filename: string,
  style: string,
  strength: number = 0.7
): Promise<APIResponse<ImageResult>> {
  const fd = new FormData();
  fd.append('image', imageBlob, filename);
  fd.append('style', style);
  fd.append('strength', String(strength));
  return apiRequest<ImageResult>('/image/style-transfer', { method: 'POST', body: fd });
}

// ─── Video APIs ───────────────────────────────────────────

export async function generateVideo(
  opts: GenerateVideoOptions
): Promise<APIResponse<VideoResult>> {
  return apiRequest<VideoResult>('/video/generate', {
    method: 'POST',
    body: JSON.stringify(opts),
  });
}

export async function imageToVideo(
  imageBlob: Blob,
  filename: string,
  options: { duration?: number; motion?: string } = {}
): Promise<APIResponse<VideoResult>> {
  const fd = new FormData();
  fd.append('image', imageBlob, filename);
  Object.entries(options).forEach(([k, v]) => fd.append(k, String(v)));
  return apiRequest<VideoResult>('/video/from-image', { method: 'POST', body: fd });
}

// ─── Animation APIs ───────────────────────────────────────

export async function generateAnimation(
  opts: GenerateAnimationOptions
): Promise<APIResponse<{ url: string; frames: number }>> {
  return apiRequest<{ url: string; frames: number }>('/animation/generate', {
    method: 'POST',
    body: JSON.stringify(opts),
  });
}

export async function createGIF(
  imageBlobs: Array<{ blob: Blob; name: string }>,
  options: { fps?: number; loop?: number; width?: number } = {}
): Promise<APIResponse<{ url: string }>> {
  const fd = new FormData();
  imageBlobs.forEach(({ blob, name }) => fd.append('images', blob, name));
  Object.entries(options).forEach(([k, v]) => fd.append(k, String(v)));
  return apiRequest<{ url: string }>('/animation/gif', { method: 'POST', body: fd });
}

// ─── Health ───────────────────────────────────────────────

export async function healthCheck(): Promise<APIResponse<{ status: string; version: string }>> {
  return apiRequest('/health');
}
