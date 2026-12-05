"""
Test script for luna_custom copyright safety features.

This script tests all transformation functions to ensure they work correctly.
Run this after installation to verify everything is working.
"""

import os
import sys
from pathlib import Path

# Add parent directory to path so luna_custom can be imported
parent_dir = Path(__file__).parent.parent
if str(parent_dir) not in sys.path:
    sys.path.insert(0, str(parent_dir))


def test_imports():
    """Test that all modules can be imported."""
    print("Testing imports...")
    try:
        from luna_custom import register_custom_routes
        from luna_custom.copyright_safety import apply_audio_transform, apply_visual_transform
        from luna_custom.branding import add_watermark
        from luna_custom.api.routes import router
        print("[OK] All imports successful")
        return True
    except ImportError as e:
        print(f"[FAIL] Import failed: {e}")
        return False


def test_audio_transform():
    """Test audio transformation."""
    print("\nTesting audio transform...")
    from luna_custom.copyright_safety.audio_transform import apply_audio_transform
    
    input_file = "output/test_clip.mp4"
    output_file = "output/test_audio_only.mp4"
    
    if not os.path.exists(input_file):
        print(f"[FAIL] Test file not found: {input_file}")
        return False
    
    result = apply_audio_transform(
        input_path=input_file,
        output_path=output_file,
        pitch_semitones=1.0,
        normalize=True
    )
    
    if result and os.path.exists(output_file):
        size = os.path.getsize(output_file)
        print(f"[OK] Audio transform successful (output: {size} bytes)")
        return True
    else:
        print("[FAIL] Audio transform failed")
        return False


def test_visual_transform():
    """Test visual transformation."""
    print("\nTesting visual transform...")
    from luna_custom.copyright_safety.visual_transform import apply_visual_transform
    
    input_file = "output/test_clip.mp4"
    output_file = "output/test_visual_only.mp4"
    
    if not os.path.exists(input_file):
        print(f"[FAIL] Test file not found: {input_file}")
        return False
    
    result = apply_visual_transform(
        input_path=input_file,
        output_path=output_file,
        zoom_level=1.15,
        color_grade="warm"
    )
    
    if result and os.path.exists(output_file):
        size = os.path.getsize(output_file)
        print(f"[OK] Visual transform successful (output: {size} bytes)")
        return True
    else:
        print("[FAIL] Visual transform failed")
        return False


def test_watermark():
    """Test watermark overlay."""
    print("\nTesting watermark...")
    from luna_custom.branding.watermark import add_watermark
    from PIL import Image
    
    input_file = "output/test_clip.mp4"
    output_file = "output/test_watermark_only.mp4"
    watermark_file = "output/test_watermark.png"
    
    if not os.path.exists(input_file):
        print(f"[FAIL] Test file not found: {input_file}")
        return False
    
    # Create test watermark
    img = Image.new('RGBA', (100, 50), (255, 255, 255, 180))
    img.save(watermark_file)
    
    result = add_watermark(
        input_path=input_file,
        output_path=output_file,
        watermark_path=watermark_file,
        position="bottom-right",
        opacity=0.7
    )
    
    if result and os.path.exists(output_file):
        size = os.path.getsize(output_file)
        print(f"[OK] Watermark successful (output: {size} bytes)")
        return True
    else:
        print("[FAIL] Watermark failed")
        return False


def test_full_pipeline():
    """Test complete pipeline: visual -> audio -> watermark."""
    print("\nTesting full pipeline...")
    from luna_custom.copyright_safety.audio_transform import apply_audio_transform
    from luna_custom.copyright_safety.visual_transform import apply_visual_transform
    from luna_custom.branding.watermark import add_watermark
    
    input_file = "output/test_clip.mp4"
    step1 = "output/test_pipeline_step1.mp4"
    step2 = "output/test_pipeline_step2.mp4"
    step3 = "output/test_pipeline_final.mp4"
    watermark_file = "output/test_watermark.png"
    
    if not os.path.exists(input_file):
        print(f"[FAIL] Test file not found: {input_file}")
        return False
    
    # Create watermark if not exists
    if not os.path.exists(watermark_file):
        from PIL import Image
        img = Image.new('RGBA', (100, 50), (255, 255, 255, 180))
        img.save(watermark_file)
    
    # Step 1: Visual
    r1 = apply_visual_transform(input_file, step1, zoom_level=1.15, color_grade="warm")
    if not r1:
        print("[FAIL] Pipeline step 1 (visual) failed")
        return False
    
    # Step 2: Audio
    r2 = apply_audio_transform(step1, step2, pitch_semitones=1.0, normalize=True)
    if not r2:
        print("[FAIL] Pipeline step 2 (audio) failed")
        return False
    
    # Step 3: Watermark
    r3 = add_watermark(step2, step3, watermark_file, position="bottom-right", opacity=0.7)
    if not r3:
        print("[FAIL] Pipeline step 3 (watermark) failed")
        return False
    
    # Cleanup intermediate files
    for f in [step1, step2]:
        if os.path.exists(f):
            os.remove(f)
    
    if os.path.exists(step3):
        size = os.path.getsize(step3)
        print(f"[OK] Full pipeline successful (output: {size} bytes)")
        return True
    else:
        print("[FAIL] Full pipeline failed")
        return False


def test_api_routes():
    """Test API routes registration."""
    print("\nTesting API routes...")
    from fastapi import FastAPI
    from luna_custom import register_custom_routes
    
    app = FastAPI()
    register_custom_routes(app)
    
    routes = [route.path for route in app.routes if hasattr(route, 'path')]
    expected_routes = [
        '/api/custom/prepare-for-youtube',
        '/api/custom/transform-audio',
        '/api/custom/transform-visual',
        '/api/custom/add-watermark',
        '/api/custom/health'
    ]
    
    all_present = all(route in routes for route in expected_routes)
    
    if all_present:
        print(f"[OK] All {len(expected_routes)} API routes registered")
        return True
    else:
        print("[FAIL] Some API routes missing")
        return False


def main():
    """Run all tests."""
    print("=" * 60)
    print("Luna Custom - Copyright Safety Features Test")
    print("=" * 60)
    
    tests = [
        ("Imports", test_imports),
        ("Audio Transform", test_audio_transform),
        ("Visual Transform", test_visual_transform),
        ("Watermark", test_watermark),
        ("Full Pipeline", test_full_pipeline),
        ("API Routes", test_api_routes),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print(f"[FAIL] {name} raised exception: {e}")
            results.append((name, False))
    
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    for name, result in results:
        status = "[OK]" if result else "[FAIL]"
        print(f"{status}: {name}")
    
    passed = sum(1 for _, r in results if r)
    total = len(results)
    
    print("\n" + "=" * 60)
    print(f"Results: {passed}/{total} tests passed")
    print("=" * 60)
    
    if passed == total:
        print("\n[OK] All tests passed! Luna custom features are ready to use.")
        return 0
    else:
        print(f"\n[FAIL] {total - passed} test(s) failed. Please check the errors above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
