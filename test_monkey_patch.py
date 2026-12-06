#!/usr/bin/env python3
"""
Test monkey-patch dengan simulasi Luna startup
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_with_registration():
    """Test dengan memanggil register_custom_routes"""
    print("=" * 60)
    print("Testing with Luna-style registration")
    print("=" * 60)
    
    try:
        from fastapi import FastAPI
        app = FastAPI()
        
        print("[1/4] Importing luna_custom...")
        from luna_custom import register_custom_routes
        
        print("[2/4] Calling register_custom_routes(app)...")
        register_custom_routes(app)
        
        print("[3/4] Checking if monkey-patch is applied...")
        from luna import studio_service
        func_name = studio_service.export_studio_clip.__name__
        print(f"  Function name: {func_name}")
        
        if func_name == '_patched_export_studio_clip':
            print("[OK] Monkey-patch is APPLIED")
            return True
        else:
            print("[FAIL] Monkey-patch NOT applied")
            return False
            
    except Exception as e:
        print(f"[FAIL] Error: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_watermark_with_real_video():
    """Test watermark dengan video dummy"""
    print("\n" + "=" * 60)
    print("Testing watermark with dummy video")
    print("=" * 60)
    
    try:
        import tempfile
        import subprocess
        
        # Create a dummy video file
        print("[1/3] Creating dummy video...")
        temp_dir = tempfile.gettempdir()
        dummy_video = os.path.join(temp_dir, "test_video.mp4")
        
        # Create 1 second black video
        cmd = [
            'ffmpeg', '-y',
            '-f', 'lavfi',
            '-i', 'color=c=black:s=320x240:d=1',
            '-c:v', 'libx264',
            '-pix_fmt', 'yuv420p',
            dummy_video
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"[FAIL] Failed to create dummy video: {result.stderr}")
            return False
        
        print(f"[OK] Created: {dummy_video}")
        
        print("[2/3] Testing watermark service...")
        from luna_custom.watermark_service import apply_watermark, probe_video_size
        
        # Get video size
        width, height = probe_video_size(dummy_video)
        print(f"  Video size: {width}x{height}")
        
        # Apply text watermark
        print("[3/3] Applying text watermark...")
        config = {
            'text': 'TEST',
            'textSize': 36,
            'textColor': '#ffffff',
            'textOpacity': 80,
            'textPos': 'bottom-right'
        }
        
        result = apply_watermark(dummy_video, config, width, height)
        
        if result:
            print(f"[OK] Watermark applied: {result}")
            
            # Cleanup
            if os.path.exists(result):
                os.remove(result)
            if os.path.exists(dummy_video):
                os.remove(dummy_video)
            
            return True
        else:
            print("[FAIL] Watermark not applied")
            return False
            
    except Exception as e:
        print(f"[FAIL] Error: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    print("\n" + "=" * 60)
    print("LUNA CUSTOM MONKEY-PATCH TEST")
    print("=" * 60)
    
    results = []
    
    results.append(("Monkey-patch", test_with_registration()))
    results.append(("Watermark with video", test_watermark_with_real_video()))
    
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    for test_name, passed in results:
        status = "[PASS]" if passed else "[FAIL]"
        print(f"{status}: {test_name}")
    
    all_passed = all(passed for _, passed in results)
    
    print("\n" + "=" * 60)
    if all_passed:
        print("ALL TESTS PASSED")
        print("\nWatermark should work in Luna!")
    else:
        print("SOME TESTS FAILED")
        print("\nCheck the errors above.")
    print("=" * 60 + "\n")
    
    return 0 if all_passed else 1

if __name__ == "__main__":
    sys.exit(main())
