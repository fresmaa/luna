"""
Audio transformation for copyright safety.

Applies audio modifications to avoid Content ID detection:
- Pitch shift (±1-2 semitones)
- Background music addition
- Audio normalization (-14 LUFS for YouTube standard)
- EQ adjustments for presence boost
"""

import os
import subprocess
from typing import Optional


def apply_audio_transform(
    input_path: str,
    output_path: str,
    pitch_semitones: float = 1.0,
    background_music_path: Optional[str] = None,
    music_volume: float = 0.15,
    normalize: bool = True,
    eq_boost: bool = True
) -> bool:
    """
    Apply audio transformations to avoid Content ID detection.
    
    Args:
        input_path: Source audio/video file
        output_path: Output file path
        pitch_semitones: Pitch shift in semitones (-2 to +2 recommended)
        background_music_path: Path to royalty-free music file
        music_volume: Background music volume (0.0 to 1.0, default 0.15 = 15%)
        normalize: Normalize loudness to -14 LUFS (YouTube standard)
        eq_boost: Apply EQ boost for presence (2-4kHz range)
    
    Returns:
        True if successful, False otherwise
    
    Example:
        >>> apply_audio_transform(
        ...     "input.mp4",
        ...     "output.mp4",
        ...     pitch_semitones=1.0,
        ...     background_music_path="music.mp3",
        ...     music_volume=0.15,
        ...     normalize=True
        ... )
        True
    """
    try:
        if not os.path.exists(input_path):
            print(f"[audio_transform] Input file not found: {input_path}", flush=True)
            return False
        
        # Build FFmpeg audio filter chain
        audio_filters = []
        
        # 1. Pitch shift using asetrate and atempo
        # asetrate changes sample rate (affects pitch), atempo compensates for speed
        if abs(pitch_semitones) > 0.01:
            freq_mult = 2 ** (pitch_semitones / 12.0)
            tempo_comp = 1.0 / freq_mult
            audio_filters.append(f"asetrate=44100*{freq_mult}")
            audio_filters.append(f"atempo={tempo_comp}")
            print(f"[audio_transform] Applied pitch shift: {pitch_semitones} semitones", flush=True)
        
        # 2. EQ boost for presence (2-4kHz range, +2dB)
        # This makes voice clearer and changes audio fingerprint
        if eq_boost:
            audio_filters.append("equalizer=f=3000:t=q:w=1.5:g=2")
            print("[audio_transform] Applied EQ boost: +2dB at 3kHz", flush=True)
        
        # 3. Normalize loudness to -14 LUFS (YouTube standard)
        if normalize:
            audio_filters.append("loudnorm=I=-14:TP=-1.5:LRA=11")
            print("[audio_transform] Applied normalization: -14 LUFS", flush=True)
        
        # Build FFmpeg command
        cmd = ["ffmpeg", "-y", "-i", input_path]
        
        # Add background music if provided
        if background_music_path and os.path.exists(background_music_path):
            cmd.extend(["-i", background_music_path])
            
            # Mix original audio (with filters) and background music
            # Original at 85%, music at 15% (configurable)
            filter_complex = (
                f"[0:a]{','.join(audio_filters)}[original];"
                f"[1:a]volume={music_volume}[music];"
                f"[original][music]amix=inputs=2:duration=first:dropout_transition=2[out]"
            )
            cmd.extend([
                "-filter_complex", filter_complex,
                "-map", "0:v",  # Video from first input
                "-map", "[out]",  # Mixed audio
            ])
            print(f"[audio_transform] Added background music: {os.path.basename(background_music_path)} at {music_volume*100}% volume", flush=True)
        else:
            # Apply filters to original audio only
            if audio_filters:
                cmd.extend(["-af", ",".join(audio_filters)])
        
        # Output settings
        cmd.extend([
            "-c:v", "copy",  # Copy video stream (no re-encoding)
            "-c:a", "aac",
            "-b:a", "192k",
            "-movflags", "+faststart",  # Optimize for web streaming
            output_path
        ])
        
        # Execute FFmpeg
        print(f"[audio_transform] Processing: {os.path.basename(input_path)}", flush=True)
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=600  # 10 minutes timeout
        )
        
        if result.returncode != 0:
            print(f"[audio_transform] FFmpeg error: {result.stderr}", flush=True)
            return False
        
        print(f"[audio_transform] Success: {os.path.basename(output_path)}", flush=True)
        return True
        
    except subprocess.TimeoutExpired:
        print("[audio_transform] Error: Processing timeout (10 minutes)", flush=True)
        return False
    except Exception as e:
        print(f"[audio_transform] Error: {e}", flush=True)
        return False


def get_audio_info(file_path: str) -> Optional[dict]:
    """
    Get audio information from a file using ffprobe.
    
    Args:
        file_path: Path to audio/video file
    
    Returns:
        Dictionary with audio info or None if failed
    
    Example:
        >>> info = get_audio_info("video.mp4")
        >>> print(info)
        {'codec': 'aac', 'sample_rate': 44100, 'channels': 2, 'bitrate': 128000}
    """
    try:
        cmd = [
            "ffprobe",
            "-v", "error",
            "-select_streams", "a:0",
            "-show_entries", "stream=codec_name,sample_rate,channels,bit_rate",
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
            "codec": stream.get("codec_name"),
            "sample_rate": int(stream.get("sample_rate", 0)),
            "channels": int(stream.get("channels", 0)),
            "bitrate": int(stream.get("bit_rate", 0))
        }
        
    except Exception as e:
        print(f"[audio_transform] get_audio_info error: {e}", flush=True)
        return None
