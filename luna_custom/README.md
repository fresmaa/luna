# Custom Setup Guide

## Overview
This guide explains how to set up and use Luna's custom extensions for copyright safety, branding, and metadata generation.

---

## Installation

### Prerequisites
- Luna installed and working (see main README.md)
- Python 3.10 or higher
- FFmpeg (already included with Luna)

### Setup Steps

1. **Install custom dependencies**
```bash
pip install -r luna_custom/requirements.txt
```

2. **Verify installation**
```bash
python -c "from luna_custom import register_custom_routes; print('Custom module loaded successfully')"
```

3. **Start Luna**
```bash
python -m luna
```

You should see: `[luna_custom] Copyright safety features loaded`

---

## Features

### 1. Copyright Safety

Automatically transform clips to avoid Content ID detection:

**Audio Transformations:**
- Pitch shift (±1-2 semitones)
- Background music addition (15% volume)
- Audio normalization (-14 LUFS)
- EQ adjustments

**Visual Transformations:**
- Zoom effect (110-120%)
- Color grading (warm, cool, cinematic, bw)
- Mirror/flip horizontal
- Border overlay

**Usage:**
```bash
curl -X POST http://localhost:8000/api/custom/prepare-for-youtube \
  -H "Content-Type: application/json" \
  -d '{
    "clip_id": "your-clip-id",
    "audio_pitch": 1.0,
    "background_music": true,
    "zoom_effect": 1.15,
    "color_grade": "warm",
    "watermark": true
  }'
```

### 2. Branding

Add professional branding to your clips:

**Watermark:**
- Logo overlay (corner or center)
- Opacity control (50-70%)
- Position control

**Usage:**
```bash
curl -X POST http://localhost:8000/api/custom/add-watermark \
  -H "Content-Type: application/json" \
  -d '{
    "clip_id": "your-clip-id",
    "watermark_path": "path/to/logo.png",
    "position": "bottom-right",
    "opacity": 0.7
  }'
```

### 3. Metadata Generation

Auto-generate YouTube-optimized metadata:

**Features:**
- AI-powered title generation
- Description with timestamps and credits
- Copyright disclaimer
- Thumbnail suggestions

**Usage:**
```bash
curl -X POST http://localhost:8000/api/custom/generate-metadata \
  -H "Content-Type: application/json" \
  -d '{
    "clip_id": "your-clip-id",
    "generate_title": true,
    "generate_description": true,
    "add_disclaimer": true
  }'
```

---

## Complete Workflow

### Prepare Clip for YouTube

1. **Download video and generate AI clips** (standard Luna workflow)
2. **Select a clip** in Workspace
3. **Apply copyright safety transformations:**
   ```bash
   curl -X POST http://localhost:8000/api/custom/prepare-for-youtube \
     -H "Content-Type: application/json" \
     -d '{
       "clip_id": "abc123",
       "audio_pitch": 1.0,
       "background_music": true,
       "zoom_effect": 1.15,
       "color_grade": "warm",
       "watermark": true,
       "watermark_path": "luna_custom/assets/logo.png"
     }'
   ```
4. **Generate metadata:**
   ```bash
   curl -X POST http://localhost:8000/api/custom/generate-metadata \
     -H "Content-Type: application/json" \
     -d '{
       "clip_id": "abc123",
       "generate_title": true,
       "generate_description": true,
       "add_disclaimer": true
     }'
   ```
5. **Upload to YouTube** (manual or via YouTube API)

---

## Configuration

### Custom Settings

Edit `luna_custom/config.py` to customize:

```python
# Audio settings
DEFAULT_PITCH_SHIFT = 1.0  # semitones
DEFAULT_MUSIC_VOLUME = 0.15  # 15%
DEFAULT_NORMALIZATION = -14  # LUFS

# Visual settings
DEFAULT_ZOOM = 1.15  # 115%
DEFAULT_COLOR_GRADE = "warm"

# Watermark settings
DEFAULT_WATERMARK_OPACITY = 0.7
DEFAULT_WATERMARK_POSITION = "bottom-right"
```

### Background Music

Add your own royalty-free music to:
```
luna_custom/assets/music/
```

Supported formats: MP3, WAV, OGG

---

## Upstream Sync

### Weekly Sync Process

```bash
# 1. Backup current state
git checkout custom/copyright-safety
git add .
git commit -m "Backup before upstream sync"

# 2. Fetch upstream
git fetch upstream

# 3. Merge upstream/main
git merge upstream/main

# 4. Resolve conflicts (if any)
# See CUSTOM_MODIFICATIONS.md for guidance

# 5. Test
python -m luna

# 6. Commit and push
git commit -m "Sync with upstream vX.X.X"
git push origin custom/copyright-safety
```

### Conflict Resolution

If conflicts occur:
1. Check `CUSTOM_MODIFICATIONS.md` for re-apply instructions
2. Most conflicts will be in `luna/app.py` (easy to fix)
3. Custom code in `luna_custom/` should never conflict

---

## Troubleshooting

### Custom features not loading

**Symptom:** No "[luna_custom] Copyright safety features loaded" message

**Solution:**
```bash
# Check if module exists
ls luna_custom/

# Check if dependencies installed
pip install -r luna_custom/requirements.txt

# Check if import works
python -c "from luna_custom import register_custom_routes"
```

### API endpoint returns 404

**Symptom:** `curl` returns 404 for `/api/custom/*` endpoints

**Solution:**
1. Check `luna/app.py` has custom router registration
2. Restart Luna
3. Check console for error messages

### FFmpeg errors

**Symptom:** Transformations fail with FFmpeg errors

**Solution:**
```bash
# Check FFmpeg version
ffmpeg -version

# Luna includes FFmpeg, but check PATH
which ffmpeg  # Linux/Mac
where ffmpeg  # Windows
```

### Watermark not appearing

**Symptom:** Watermark transformation completes but no watermark visible

**Solution:**
1. Check watermark image path is correct
2. Ensure image has transparency (PNG with alpha channel)
3. Increase opacity: `"opacity": 0.9`
4. Check video resolution vs watermark size

---

## Advanced Usage

### Batch Processing

Process multiple clips:

```bash
for clip_id in clip1 clip2 clip3; do
  curl -X POST http://localhost:8000/api/custom/prepare-for-youtube \
    -H "Content-Type: application/json" \
    -d "{\"clip_id\": \"$clip_id\", \"audio_pitch\": 1.0}"
done
```

### Custom Transformations

Create custom transformation presets in `luna_custom/presets/`:

```python
# luna_custom/presets/youtube_shorts.py
PRESET = {
    "audio_pitch": 1.0,
    "background_music": True,
    "zoom_effect": 1.15,
    "color_grade": "warm",
    "watermark": True,
    "aspect_ratio": "9:16"
}
```

### Integration with Luna Studio

Custom features integrate with Luna Studio:
1. Open clip in Studio
2. Apply transformations via API
3. Continue editing in Studio
4. Export final version

---

## Performance

### Processing Time

- Audio transform: ~10-20 seconds per minute of video
- Visual transform: ~20-40 seconds per minute of video
- Watermark: ~5-10 seconds per minute of video
- Total: ~35-70 seconds per minute of video

### Optimization Tips

1. **Use GPU acceleration** (if available):
   - FFmpeg automatically uses GPU for encoding
   - Ensure NVIDIA drivers are up to date

2. **Reduce resolution** for faster processing:
   - 720p instead of 1080p
   - Edit `luna_custom/config.py`: `DEFAULT_RESOLUTION = "720p"`

3. **Disable unnecessary features**:
   - Skip background music if not needed
   - Use simpler color grade

---

## Support

### Documentation
- `CUSTOM_MODIFICATIONS.md` - Core modifications tracking
- `luna_custom/README.md` - This file
- Main Luna README.md - Core Luna documentation

### Logs
Check Luna console output for:
- `[luna_custom]` - Custom module messages
- `[audio_transform]` - Audio processing logs
- `[visual_transform]` - Visual processing logs
- `[watermark]` - Watermark logs

### Backup
Regularly backup your custom module:
```bash
tar -czf luna_custom_backup_$(date +%Y%m%d).tar.gz luna_custom/
```

---

## Version History

### v1.0.0 (2026-12-06)
- Initial release
- Audio/visual transformations
- Watermark overlay
- API endpoints
- Documentation
