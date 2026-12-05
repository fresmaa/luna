"""
Auto thumbnail generator for YouTube uploads.

Generates YouTube-optimized thumbnails from video frames with text overlays.
"""

import os
import subprocess
import tempfile
from typing import Optional, Tuple


def generate_thumbnail(
    video_path: str,
    output_path: str,
    timestamp: Optional[float] = None,
    text_overlay: str = "",
    width: int = 1280,
    height: int = 720,
    quality: int = 85
) -> bool:
    """
    Generate YouTube thumbnail from video frame.
    
    Args:
        video_path: Path to source video file
        output_path: Path to save thumbnail (JPG/PNG)
        timestamp: Timestamp to capture frame (default: 30% of video duration)
        text_overlay: Text to overlay on thumbnail
        width: Thumbnail width (default 1280 for YouTube)
        height: Thumbnail height (default 720 for YouTube)
        quality: JPEG quality (1-100, default 85)
    
    Returns:
        True if successful, False otherwise
    
    Example:
        >>> generate_thumbnail(
        ...     "clip.mp4",
        ...     "thumbnail.jpg",
        ...     timestamp=2.5,
        ...     text_overlay="RAHASIA SUKSES!"
        ... )
        True
    """
    try:
        if not os.path.exists(video_path):
            print(f"[thumbnail] Video not found: {video_path}", flush=True)
            return False
        
        # Create temp file for captured frame
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
            temp_frame = tmp.name
        
        # If no timestamp, find best frame (30% of duration)
        if timestamp is None:
            timestamp = _find_best_timestamp(video_path)
        
        # Step 1: Extract frame from video
        success = _extract_frame(video_path, temp_frame, timestamp, width, height)
        if not success:
            print("[thumbnail] Failed to extract frame", flush=True)
            return False
        
        # Step 2: Add text overlay if requested
        if text_overlay:
            success = _add_text_overlay(temp_frame, output_path, text_overlay, width, height)
            if not success:
                # Fallback: use frame without text
                import shutil
                shutil.copy2(temp_frame, output_path)
        else:
            # No text, just copy frame
            import shutil
            shutil.copy2(temp_frame, output_path)
        
        # Cleanup
        if os.path.exists(temp_frame):
            os.remove(temp_frame)
        
        if os.path.exists(output_path):
            size = os.path.getsize(output_path)
            print(f"[thumbnail] Generated: {os.path.basename(output_path)} ({size} bytes)", flush=True)
            return True
        
        return False
        
    except Exception as e:
        print(f"[thumbnail] Error: {e}", flush=True)
        return False


def _find_best_timestamp(video_path: str) -> float:
    """Find the best timestamp for thumbnail (usually 30% of duration)."""
    try:
        cmd = [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            video_path
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0 and result.stdout.strip():
            duration = float(result.stdout.strip())
            # Return 30% of duration (usually the most interesting part)
            return duration * 0.3
        
    except Exception:
        pass
    
    # Default: 2 seconds into the video
    return 2.0


def _extract_frame(
    video_path: str,
    output_path: str,
    timestamp: float,
    width: int,
    height: int
) -> bool:
    """Extract a single frame from video using FFmpeg."""
    try:
        cmd = [
            "ffmpeg", "-y",
            "-ss", str(timestamp),  # Seek to timestamp
            "-i", video_path,
            "-vframes", "1",  # Extract only 1 frame
            "-vf", f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}",
            "-q:v", "2",  # High quality
            output_path
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60
        )
        
        return result.returncode == 0 and os.path.exists(output_path)
        
    except Exception as e:
        print(f"[thumbnail] extract_frame error: {e}", flush=True)
        return False


def _add_text_overlay(
    input_path: str,
    output_path: str,
    text: str,
    width: int,
    height: int
) -> bool:
    """Add text overlay to thumbnail using Pillow."""
    try:
        from PIL import Image, ImageDraw, ImageFont
        
        # Open image
        img = Image.open(input_path)
        img = img.convert("RGBA")
        
        # Create overlay
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        
        # Try to load a bold font
        font = _load_thumbnail_font(int(width * 0.05))  # 5% of width
        
        # Calculate text position
        text_width = draw.textlength(text, font=font)
        text_x = (width - text_width) // 2
        text_y = int(height * 0.12)  # 12% from top
        
        # Draw text shadow (for readability)
        shadow_offset = 3
        shadow_color = (0, 0, 0, 160)
        draw.text(
            (text_x + shadow_offset, text_y + shadow_offset),
            text,
            font=font,
            fill=shadow_color
        )
        
        # Draw main text
        draw.text(
            (text_x, text_y),
            text,
            font=font,
            fill=(255, 255, 255, 240)
        )
        
        # Add gradient bar at bottom
        gradient_height = int(height * 0.25)
        _draw_gradient_bar(overlay, gradient_height, width, height)
        
        # Composite overlay onto image
        img = Image.alpha_composite(img, overlay)
        
        # Convert to RGB and save
        img = img.convert("RGB")
        img.save(output_path, "JPEG", quality=85)
        
        return True
        
    except Exception as e:
        print(f"[thumbnail] text_overlay error: {e}", flush=True)
        return False


def _load_thumbnail_font(size: int):
    """Load font for thumbnail text overlay."""
    from PIL import ImageFont
    
    # Try system fonts
    font_candidates = [
        r"C:\Windows\Fonts\impact.ttf",  # Windows - Impact (YouTube standard)
        r"C:\Windows\Fonts\arialbd.ttf",  # Windows - Arial Bold
        r"C:\Windows\Fonts\segoeuib.ttf",  # Windows - Segoe UI Bold
        "/System/Library/Fonts/Impact.ttf",  # macOS
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",  # Linux
    ]
    
    for candidate in font_candidates:
        try:
            return ImageFont.truetype(candidate, size)
        except (OSError, ValueError):
            continue
    
    # Fallback: default font
    return ImageFont.load_default()


def _draw_gradient_bar(overlay, height: int, width: int, img_height: int):
    """Draw a gradient bar at the bottom of the thumbnail."""
    from PIL import ImageDraw
    
    draw = ImageDraw.Draw(overlay)
    
    # Gradient from transparent to semi-transparent black
    for i in range(height):
        alpha = int(120 * (i / height))  # 0 to 120 alpha
        y = img_height - height + i
        draw.rectangle([(0, y), (width, y)], fill=(0, 0, 0, alpha))


def generate_thumbnail_grid(
    video_path: str,
    output_path: str,
    columns: int = 3,
    rows: int = 1,
    spacing: int = 4
) -> bool:
    """
    Generate a thumbnail grid from multiple video frames.
    
    Args:
        video_path: Path to video file
        output_path: Path to save grid image
        columns: Number of columns (default 3)
        rows: Number of rows (default 1)
        spacing: Spacing between frames in pixels
    
    Returns:
        True if successful, False otherwise
    
    Example:
        >>> generate_thumbnail_grid("clip.mp4", "grid.jpg", columns=3, rows=1)
        True
    """
    try:
        # Get video duration
        duration = _find_best_timestamp(video_path)
        if duration <= 0:
            return False
        
        # Calculate frame timestamps
        total_frames = columns * rows
        timestamps = [
            (i + 1) * duration / (total_frames + 1)
            for i in range(total_frames)
        ]
        
        # Extract frames
        frame_paths = []
        for i, ts in enumerate(timestamps):
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                frame_paths.append(tmp.name)
            
            success = _extract_frame(
                video_path,
                frame_paths[-1],
                ts,
                426,  # 1/3 of YouTube thumbnail width
                240   # 1/3 of YouTube thumbnail height
            )
            
            if not success:
                print(f"[thumbnail] Failed to extract frame {i}", flush=True)
                return False
        
        # Create grid using Pillow
        from PIL import Image
        
        frame_width = 426
        frame_height = 240
        
        grid_width = frame_width * columns + spacing * (columns - 1)
        grid_height = frame_height * rows + spacing * (rows - 1)
        
        grid = Image.new("RGB", (grid_width, grid_height), (20, 20, 20))
        
        for i, frame_path in enumerate(frame_paths):
            col = i % columns
            row = i // columns
            
            x = col * (frame_width + spacing)
            y = row * (frame_height + spacing)
            
            img = Image.open(frame_path)
            img = img.resize((frame_width, frame_height))
            grid.paste(img, (x, y))
        
        # Save grid
        grid.save(output_path, "JPEG", quality=90)
        
        # Cleanup
        for path in frame_paths:
            if os.path.exists(path):
                os.remove(path)
        
        return True
        
    except Exception as e:
        print(f"[thumbnail] grid error: {e}", flush=True)
        return False
