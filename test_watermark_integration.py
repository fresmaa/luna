"""Test watermark integration"""
import sys
sys.path.insert(0, '/d/Pribadi/luna')

from luna_custom import watermark_integration
from luna import studio_service

# Test 1: Check if monkey-patch is applied
print("Test 1: Monkey-patch verification")
print(f"  export_studio_clip patched: {studio_service.export_studio_clip.__name__ == '_patched_export_studio_clip'}")
print(f"  _run_ffmpeg_with_progress patched: {studio_service._run_ffmpeg_with_progress.__name__ == '_patched_run_ffmpeg'}")

# Test 2: Test watermark filter injection
print("\nTest 2: Watermark filter injection")
test_cmd = [
    'ffmpeg', '-y',
    '-ss', '0.000', '-t', '10.000',
    '-i', 'input.mp4',
    '-vf', 'scale=1920:1080',
    '-map', '0:v:0',
    '-c:v', 'libx264',
    '-c:a', 'aac',
    'output.mp4'
]

test_watermark = {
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

modified_cmd, temp_logo = watermark_integration.inject_watermark_into_command(
    test_cmd,
    test_watermark,
    1920,
    1080
)

print(f"  Original command length: {len(test_cmd)}")
print(f"  Modified command length: {len(modified_cmd)}")
print(f"  Temp logo path: {temp_logo}")
print(f"  Command modified: {modified_cmd != test_cmd}")

# Check if watermark filters were added
filter_idx = None
for i, arg in enumerate(modified_cmd):
    if arg == '-filter_complex':
        filter_idx = i
        break

if filter_idx:
    filters = modified_cmd[filter_idx + 1]
    print(f"  Watermark filters added: {'drawtext' in filters and 'overlay' in filters}")
    print(f"  Filter preview: {filters[:200]}...")
else:
    print("  ERROR: No -filter_complex found in modified command")

print("\nTest completed successfully!")
