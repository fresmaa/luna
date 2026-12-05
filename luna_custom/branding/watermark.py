"""
Watermark overlay for branding.

Adds logo/image overlay to videos:
- Position control (corners, center)
- Opacity control
- Resize support
"""

import os
import subprocess
from typing import Optional


def add_watermark(
    input_path: str,
    output_path: str,
    watermark_path: str,
    position: str = "bottom-right",
    opacity: float = 0.7,
    margin: int = 20,
    scale: float = 0.15
) -> bool:
    """
    Add watermark overlay to video.
    
    Args:
        input_path: Source video file
        output_path: Output file path
        watermark_path: Path to watermark image (PNG recommended)
        position: Position (top-left, top-right, bottom-left, bottom-right, center)
        opacity: Watermark opacity (0.0 to 1.0, default 0.7 = 70%)
        margin: Margin from edges in pixels (default 20)
        scale: Watermark scale relative to video width (default 0.15 = 15%)
    
    Returns:
        True if successful, False otherwise
    
    Example:
        >>> add_watermark(
        ...     "input.mp4",
        ...     "output.mp4",
        ...     "logo.png",
        ...     position="bottom-right",
        ...     opacity=0.7,
        ...     margin=20,
        ...     scale=0.15
        ... )
        True
    """
    try:
        if not os.path.exists(input_path):
            print(f"[watermark] Input file not found: {input_path}", flush=True)
            return False
        
        if not os.path.exists(watermark_path):
            print(f"[watermark] Watermark file not found: {watermark_path}", flush=True)
            return False
        
        # Get video dimensions
        video_info = _get_video_dimensions(input_path)
        if not video_info:
            print("[watermark] Could not get video dimensions", flush=True)
            return False
        
        video_width = video_info["width"]
        video_height = video_info["height"]
        
        # Calculate watermark size (15% of video width by default)
        watermark_width = int(video_width * scale)
        
        # Position mapping
        positions = {
            "top-left": f"x={margin}:y={margin}",
            "top-right": f"x=W-w-{margin}:y={margin}",
            "bottom-left": f"x={margin}:y=H-h-{margin}",
            "bottom-right": f"x=W-w-{margin}:y=H-h-{margin}",
            "center": f"x=(W-w)/2:y=(H-h)/2"
        }
        
        pos_filter = positions.get(position, positions["bottom-right"])
        
        # Build FFmpeg filter chain
        # 1. Scale watermark to target width, maintain aspect ratio
        # 2. Apply opacity
        # 3. Overlay on video
        filter_complex = (
            f"[1:v]scale={watermark_width}:-1,format=rgba,"
            f"colorchannelmixer=aa={opacity}[wm];"
            f"[0:v][wm]overlay={pos_filter}"
        )
        
        # Build FFmpeg command
        cmd = [
            "ffmpeg", "-y",
            "-i", input_path,
            "-i", watermark_path,
            "-filter_complex", filter_complex,
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "20",
            "-c:a", "copy",
            "-movflags", "+faststart",
            output_path
        ]
        
        # Execute FFmpeg
        print(f"[watermark] Adding watermark to: {os.path.basename(input_path)}", flush=True)
        print(f"[watermark] Position: {position}, Opacity: {opacity}, Scale: {scale}", flush=True)
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=600  # 10 minutes timeout
        )
        
        if result.returncode != 0:
            print(f"[watermark] FFmpeg error: {result.stderr}", flush=True)
            return False
        
        print(f"[watermark] Success: {os.path.basename(output_path)}", flush=True)
        return True
        
    except subprocess.TimeoutExpired:
        print("[watermark] Error: Processing timeout (10 minutes)", flush=True)
        return False
    except Exception as e:
        print(f"[watermark] Error: {e}", flush=True)
        return False


def _get_video_dimensions(file_path: str) -> Optional[dict]:
    """
    Get video dimensions using ffprobe.
    
    Args:
        file_path: Path to video file
    
    Returns:
        Dictionary with width and height or None if failed
    """
    try:
        cmd = [
            "ffprobe",
            "-v", "error",
            "-select_streams", "v:0",
            "-show_entries", "stream=width,height",
            "-of", "json",
            file_path
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode != 0:
            return None
        
        import json
        data = json.loads(result.stdout)
        streams = data.get("streams", [])
        
        if not streams:
            return None
        
        stream = streams[0]
        return {
            "width": int(stream.get("width", 0)),
            "height": int(stream.get("height", 0))
        }
        
    except Exception as e:
        print(f"[watermark] _get_video_dimensions error: {e}", flush=True)
        return None
