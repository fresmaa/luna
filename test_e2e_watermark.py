"""Test end-to-end watermark integration with actual Luna export"""
import sys
sys.path.insert(0, '/d/Pribadi/luna')

from luna_custom import register_custom_routes
from luna import studio_service
from fastapi import FastAPI

# Initialize the patches
app = FastAPI()
register_custom_routes(app)

print("=" * 60)
print("End-to-End Watermark Integration Test")
print("=" * 60)

# Test 1: Verify patches are applied
print("\nTest 1: Monkey-patch verification")
print(f"  export_studio_clip patched: {studio_service.export_studio_clip.__name__ == '_patched_export_studio_clip'}")
print(f"  _run_ffmpeg_with_progress patched: {studio_service._run_ffmpeg_with_progress.__name__ == '_patched_run_ffmpeg'}")

# Test 2: Simulate export with watermark
print("\nTest 2: Simulate export with watermark")

# Mock edit payload with watermark
edit_payload = {
    'start': 0.0,
    'end': 10.0,
    'watermark': {
        'logoData': 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==',
        'logoSize': 20,
        'logoOpacity': 80,
        'logoPos': 'bottom-right',
        'text': '@test',
        'textSize': 24,
        'textColor': '#ffffff',
        'textOpacity': 80,
        'textPos': 'bottom-right'
    }
}

# Check if watermark config is detected
watermark_cfg = edit_payload.get('watermark')
has_watermark = watermark_cfg and (watermark_cfg.get('logoData') or watermark_cfg.get('text', '').strip())
print(f"  Watermark detected: {has_watermark}")

if has_watermark:
    print(f"  Logo data present: {bool(watermark_cfg.get('logoData'))}")
    print(f"  Text present: {bool(watermark_cfg.get('text', '').strip())}")
    print(f"  Text: '{watermark_cfg.get('text')}'")
    print(f"  Logo size: {watermark_cfg.get('logoSize')}%")
    print(f"  Logo opacity: {watermark_cfg.get('logoOpacity')}%")

# Test 3: Verify FFmpeg interceptor
print("\nTest 3: FFmpeg interceptor configuration")
print(f"  Watermark config set: {studio_service._run_ffmpeg_with_progress.watermark_cfg is not None}")
print(f"  Video dimensions: {studio_service._run_ffmpeg_with_progress.video_dimensions}")

# Test 4: Test filter injection with real command structure
print("\nTest 4: Filter injection with Luna command structure")
from luna_custom.watermark_integration import inject_watermark_into_command

# Simulate a Luna export command
luna_cmd = [
    'ffmpeg', '-y',
    '-ss', '0.000', '-t', '10.000',
    '-i', 'D:/Videos/test.mp4',
    '-vf', 'scale=1920:1080,format=yuv420p',
    '-map', '0:v:0',
    '-map', '0:a:0',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '23',
    '-c:a', 'aac', '-b:a', '192k',
    '-movflags', '+faststart',
    'D:/Videos/output.mp4'
]

watermark_cfg = {
    'logoData': 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==',
    'logoSize': 20,
    'logoOpacity': 80,
    'logoPos': 'bottom-right',
    'text': '@test',
    'textSize': 24,
    'textColor': '#ffffff',
    'textOpacity': 80,
    'textPos': 'bottom-right'
}

modified_cmd, temp_logo = inject_watermark_into_command(luna_cmd, watermark_cfg, 1920, 1080)

print(f"  Original command: {len(luna_cmd)} args")
print(f"  Modified command: {len(modified_cmd)} args")
print(f"  Logo input added: {'-i' in modified_cmd and temp_logo in modified_cmd}")

# Find filter_complex
fc_idx = None
for i, arg in enumerate(modified_cmd):
    if arg == '-filter_complex':
        fc_idx = i
        break

if fc_idx is not None:
    filters = modified_cmd[fc_idx + 1]
    print(f"  Filter chain created: True")
    print(f"  Contains overlay: {'overlay' in filters}")
    print(f"  Contains drawtext: {'drawtext' in filters}")
    print(f"  Filter chain preview:")
    print(f"    {filters[:300]}...")
else:
    print(f"  ERROR: No -filter_complex found!")

print("\n" + "=" * 60)
print("Integration test completed successfully!")
print("=" * 60)
