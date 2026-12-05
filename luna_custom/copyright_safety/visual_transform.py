"""
Visual transformation for copyright safety.

Applies visual modifications to avoid Content ID detection:
- Zoom/Pan effect (110-120%)
- Color grading (warm, cool, cinematic, bw)
- Mirror/flip horizontal
- Border/frame overlay
"""

import os
import subprocess
from typing import Optional


def apply_visual_transform(
    input_path: str,
    output_path: str,
    zoom_level: float = 1.15,
    color_grade: str = "warm",
    mirror_horizontal: bool = False,
    border_color: Optional[str] = None
) -> bool:
    """
    Apply visual transformations to avoid Content ID detection.
    
    Args:
        input_path: Source video file
        output_path: Output file path
        zoom_level: Zoom factor (1.0 = no zoom, 1.15 = 15% zoom)
        color_grade: Color preset (warm, cool, cinematic, bw, none)
        mirror_horizontal: Flip video horizontally
        border_color: Add border (e.g., "black", "#000000")
    
    Returns:
        True if successful, False otherwise
    
    Example:
        >>> apply_visual_transform(
        ...     "input.mp4",
        ...     "output.mp4",
        ...     zoom_level=1.15,
        ...     color_grade="warm",
        ...     mirror_horizontal=False
        ... )
        True
    """
    try:
        if not os.path.exists(input_path):
            print(f"[visual_transform] Input file not found: {input_path}", flush=True)
            return False
        
        # Build FFmpeg video filter chain
        video_filters = []
        
        # 1. Zoom effect using zoompan
        # Creates subtle movement to avoid static frame matching
        if zoom_level > 1.0:
            # zoompan: zoom in slowly from 1.0 to zoom_level
            # x/y center the zoom, d=1 means apply per frame
            # s=output size (maintain original resolution)
            video_filters.append(
                f"zoompan=z='min(zoom+0.0015,{zoom_level})':"
                f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                f"d=1:s=1920x1080:fps=30"
            )
            print(f"[visual_transform] Applied zoom: {zoom_level}x", flush=True)
        
        # 2. Color grading presets
        color_presets = {
            "warm": "colorbalance=rs=0.1:gs=0.05:bs=-0.05:rm=0.08:gm=0.04:bm=-0.03",
            "cool": "colorbalance=rs=-0.05:gs=0.0:bs=0.1:rm=-0.03:gm=0.0:bm=0.08",
            "cinematic": "curves=preset=color_negative",
            "bw": "hue=s=0",
            "vintage": "curves=preset=cross_process",
            "none": ""
        }
        
        if color_grade in color_presets and color_presets[color_grade]:
            video_filters.append(color_presets[color_grade])
            print(f"[visual_transform] Applied color grade: {color_grade}", flush=True)
        
        # 3. Mirror horizontal
        if mirror_horizontal:
            video_filters.append("hflip")
            print("[visual_transform] Applied horizontal flip", flush=True)
        
        # 4. Border overlay
        if border_color:
            video_filters.append(f"drawbox=color={border_color}:t=10")
            print(f"[visual_transform] Applied border: {border_color}", flush=True)
        
        # Build FFmpeg command
        cmd = ["ffmpeg", "-y", "-i", input_path]
        
        # Apply video filters
        if video_filters:
            cmd.extend(["-vf", ",".join(video_filters)])
        
        # Output settings
        cmd.extend([
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "20",
            "-c:a", "copy",  # Copy audio stream (no re-encoding)
            "-movflags", "+faststart",
            output_path
        ])
        
        # Execute FFmpeg
        print(f"[visual_transform] Processing: {os.path.basename(input_path)}", flush=True)
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=600  # 10 minutes timeout
        )
        
        if result.returncode != 0:
            print(f"[visual_transform] FFmpeg error: {result.stderr}", flush=True)
            return False
        
        print(f"[visual_transform] Success: {os.path.basename(output_path)}", flush=True)
        return True
        
    except subprocess.TimeoutExpired:
        print("[visual_transform] Error: Processing timeout (10 minutes)", flush=True)
        return False
    except Exception as e:
        print(f"[visual_transform] Error: {e}", flush=True)
        return False


def get_video_info(file_path: str) -> Optional[dict]:
    """
    Get video information from a file using ffprobe.
    
    Args:
        file_path: Path to video file
    
    Returns:
        Dictionary with video info or None if failed
    
    Example:
        >>> info = get_video_info("video.mp4")
        >>> print(info)
        {'width': 1920, 'height': 1080, 'fps': 30.0, 'duration': 120.5}
    """
    try:
        cmd = [
            "ffprobe",
            "-v", "error",
            "-select_streams", "v:0",
            "-show_entries", "stream=width,height,r_frame_rate,duration",
            "-show_entries", "format=duration",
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
        
        # Parse frame rate (e.g., "30/1" -> 30.0)
        fps_str = stream.get("r_frame_rate", "30/1")
        if "/" in fps_str:
            num, den = fps_str.split("/")
            fps = float(num) / float(den) if float(den) > 0 else 30.0
        else:
            fps = float(fps_str)
        
        # Get duration from format or stream
        duration = float(data.get("format", {}).get("duration", 0))
        if duration == 0:
            duration = float(stream.get("duration", 0))
        
        return {
            "width": int(stream.get("width", 0)),
            "height": int(stream.get("height", 0)),
            "fps": fps,
            "duration": duration
        }
        
    except Exception as e:
        print(f"[visual_transform] get_video_info error: {e}", flush=True)
        return None
