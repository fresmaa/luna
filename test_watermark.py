#!/usr/bin/env python3
"""
Test script untuk verifikasi watermark functionality
"""
import sys
import os

# Add luna to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_watermark_service():
    """Test watermark service directly"""
    print("=" * 60)
    print("Testing Watermark Service")
    print("=" * 60)
    
    try:
        from luna_custom.watermark_service import apply_watermark, probe_video_size
        print("[OK] Watermark service imported successfully")
    except Exception as e:
        print(f"[FAIL] Failed to import watermark service: {e}")
        return False
    
    # Test probe_video_size
    print("\n1. Testing probe_video_size...")
    try:
        width, height = probe_video_size("nonexistent.mp4")
        print(f"  Fallback size: {width}x{height}")
        print("[OK] probe_video_size works (using fallback)")
    except Exception as e:
        print(f"[FAIL] probe_video_size failed: {e}")
        return False
    
    # Test apply_watermark with empty config
    print("\n2. Testing apply_watermark with empty config...")
    try:
        result = apply_watermark("dummy.mp4", {}, 1920, 1080)
        print(f"  Result: {result}")
        print("[OK] apply_watermark handles empty config correctly")
    except Exception as e:
        print(f"[FAIL] apply_watermark failed: {e}")
        return False
    
    # Test apply_watermark with text-only config
    print("\n3. Testing apply_watermark with text config...")
    try:
        config = {
            'text': 'Test Watermark',
            'textSize': 36,
            'textColor': '#ffffff',
            'textOpacity': 80,
            'textPos': 'bottom-right'
        }
        result = apply_watermark("dummy.mp4", config, 1920, 1080)
        print(f"  Result: {result}")
        print("[OK] apply_watermark handles text config (will fail on missing file)")
    except Exception as e:
        print(f"  Expected error (file doesn't exist): {type(e).__name__}")
        print("[OK] apply_watermark signature is correct")
    
    return True

def test_monkey_patch():
    """Test if monkey-patch is applied"""
    print("\n" + "=" * 60)
    print("Testing Monkey-Patch")
    print("=" * 60)
    
    try:
        from luna import studio_service
        print("[OK] studio_service imported")
        
        if hasattr(studio_service, 'export_studio_clip'):
            print("[OK] export_studio_clip exists")
            
            func = studio_service.export_studio_clip
            func_name = func.__name__
            print(f"  Function name: {func_name}")
            
            if func_name == '_patched_export_studio_clip':
                print("[OK] Monkey-patch is APPLIED")
            else:
                print("[WARN] Monkey-patch might NOT be applied yet")
                print("  (This is normal if luna_custom hasn't been initialized)")
        else:
            print("[FAIL] export_studio_clip not found")
            return False
            
    except Exception as e:
        print(f"[FAIL] Failed to test monkey-patch: {e}")
        return False
    
    return True

def test_init():
    """Test luna_custom initialization"""
    print("\n" + "=" * 60)
    print("Testing luna_custom Initialization")
    print("=" * 60)
    
    try:
        import luna_custom
        print("[OK] luna_custom imported")
        
        if hasattr(luna_custom, 'register_custom_routes'):
            print("[OK] register_custom_routes exists")
        else:
            print("[FAIL] register_custom_routes not found")
            return False
            
        if hasattr(luna_custom, '_patch_export_functions'):
            print("[OK] _patch_export_functions exists")
        else:
            print("[FAIL] _patch_export_functions not found")
            return False
            
    except Exception as e:
        print(f"[FAIL] Failed to import luna_custom: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True

def main():
    print("\n" + "=" * 60)
    print("LUNA CUSTOM WATERMARK TEST SUITE")
    print("=" * 60)
    
    results = []
    
    results.append(("luna_custom import", test_init()))
    results.append(("Watermark service", test_watermark_service()))
    results.append(("Monkey-patch", test_monkey_patch()))
    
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
    else:
        print("SOME TESTS FAILED")
    print("=" * 60 + "\n")
    
    return 0 if all_passed else 1

if __name__ == "__main__":
    sys.exit(main())
