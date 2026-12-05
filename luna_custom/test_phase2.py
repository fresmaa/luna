"""
Test script for luna_custom Phase 2: Metadata & Music features.
"""

import os
import sys
from pathlib import Path

parent_dir = Path(__file__).parent.parent
if str(parent_dir) not in sys.path:
    sys.path.insert(0, str(parent_dir))


def test_title_generator():
    print("\nTesting title_generator...")
    from luna_custom.metadata import generate_title, generate_title_variations
    
    transcript = "Hari ini saya akan membahas rahasia sukses yang jarang orang tahu. Banyak orang gagal karena tidak memahami konsep dasar ini."
    
    title1 = generate_title(transcript, style="engaging")
    print(f"  engaging: {title1}")
    
    title2 = generate_title(transcript, style="question")
    print(f"  question: {title2}")
    
    title3 = generate_title(transcript, style="howto")
    print(f"  howto: {title3}")
    
    variations = generate_title_variations(transcript, count=3)
    print(f"  variations: {len(variations)} titles")
    
    if title1 and title2 and title3 and len(variations) == 3:
        print("[OK] Title generator works")
        return True
    else:
        print("[FAIL] Title generator failed")
        return False


def test_description_builder():
    print("\nTesting description_builder...")
    from luna_custom.metadata import generate_description, generate_description_template
    
    transcript = "Hari ini kita akan belajar tentang Python programming. Mulai dari dasar hingga advanced."
    
    desc = generate_description(
        transcript_text=transcript,
        original_title="Belajar Python",
        original_creator="Coding Channel",
        original_url="https://youtube.com/watch?v=123",
        include_disclaimer=True,
        language="id"
    )
    
    print(f"  description length: {len(desc)} chars")
    print(f"  has disclaimer: {'Disclaimer' in desc}")
    print(f"  has credits: {'Credits' in desc or 'Kredit' in desc}")
    
    template = generate_description_template("default")
    print(f"  template length: {len(template)} chars")
    
    if desc and template and len(desc) > 100:
        print("[OK] Description builder works")
        return True
    else:
        print("[FAIL] Description builder failed")
        return False


def test_thumbnail_generator():
    print("\nTesting thumbnail_generator...")
    from luna_custom.metadata import generate_thumbnail, generate_thumbnail_grid
    
    video_path = "output/test_clip.mp4"
    thumb_output = "output/test_thumbnail.jpg"
    grid_output = "output/test_thumbnail_grid.jpg"
    
    if not os.path.exists(video_path):
        print(f"[FAIL] Test video not found: {video_path}")
        return False
    
    result1 = generate_thumbnail(
        video_path=video_path,
        output_path=thumb_output,
        text_overlay="TEST THUMBNAIL"
    )
    
    if result1 and os.path.exists(thumb_output):
        size = os.path.getsize(thumb_output)
        print(f"  thumbnail: {size} bytes")
    else:
        print("[FAIL] Thumbnail generation failed")
        return False
    
    result2 = generate_thumbnail_grid(
        video_path=video_path,
        output_path=grid_output,
        columns=3,
        rows=1
    )
    
    if result2 and os.path.exists(grid_output):
        size = os.path.getsize(grid_output)
        print(f"  grid: {size} bytes")
    else:
        print("[FAIL] Grid generation failed")
        return False
    
    print("[OK] Thumbnail generator works")
    return True


def test_music_library():
    print("\nTesting music_library...")
    from luna_custom.metadata import MusicLibrary, create_sample_music_library
    
    library_path = "output/test_music_library"
    
    create_sample_music_library(library_path)
    
    library = MusicLibrary(library_path)
    
    stats = library.get_library_stats()
    print(f"  total tracks: {stats['total_tracks']}")
    print(f"  moods: {list(stats['moods'].keys())}")
    
    tracks = library.list_tracks()
    print(f"  list_tracks(): {len(tracks)} tracks")
    
    mood = library.detect_mood_from_content("gaming")
    print(f"  detect_mood(gaming): {mood}")
    
    if stats and mood:
        print("[OK] Music library works")
        return True
    else:
        print("[FAIL] Music library failed")
        return False


def test_api_routes_phase2():
    print("\nTesting Phase 2 API routes...")
    from fastapi import FastAPI
    from luna_custom import register_custom_routes
    
    app = FastAPI()
    register_custom_routes(app)
    
    routes = [route.path for route in app.routes if hasattr(route, 'path')]
    
    expected_routes = [
        '/api/custom/generate-title',
        '/api/custom/generate-description',
        '/api/custom/generate-thumbnail',
        '/api/custom/music-library',
    ]
    
    missing = []
    for route in expected_routes:
        if route in routes:
            print(f"  [OK] {route}")
        else:
            print(f"  [MISSING] {route}")
            missing.append(route)
    
    if not missing:
        print(f"[OK] All {len(expected_routes)} Phase 2 routes registered")
        return True
    else:
        print(f"[FAIL] Missing routes: {missing}")
        return False


def main():
    print("=" * 60)
    print("Luna Custom - Phase 2 Test Suite")
    print("=" * 60)
    
    tests = [
        ("Title Generator", test_title_generator),
        ("Description Builder", test_description_builder),
        ("Thumbnail Generator", test_thumbnail_generator),
        ("Music Library", test_music_library),
        ("API Routes Phase 2", test_api_routes_phase2),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print(f"[FAIL] {name} raised exception: {e}")
            import traceback
            traceback.print_exc()
            results.append((name, False))
    
    print("\n" + "=" * 60)
    print("Phase 2 Test Summary")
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
        print("\n[OK] All Phase 2 tests passed!")
        return 0
    else:
        print(f"\n[FAIL] {total - passed} test(s) failed.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
