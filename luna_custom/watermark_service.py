# luna_custom/watermark_service.py
# Post-processing watermark overlay using FFmpeg

import os
import uuid
import base64
import subprocess
import tempfile
import glob
from typing import Optional, Dict, Any


def _find_system_font() -> str:
    """Find a usable font file on the system."""
    # Common Windows fonts
    font_paths = [
        os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts', 'arial.ttf'),
        os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts', 'calibri.ttf'),
        os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts', 'segoeui.ttf'),
        os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts', 'tahoma.ttf'),
        os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts', 'verdana.ttf'),
    ]
    for p in font_paths:
        if os.path.isfile(p):
            return p
    # Fallback: search Windows Fonts directory
    fonts_dir = os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts')
    if os.path.isdir(fonts_dir):
        for f in os.listdir(fonts_dir):
            if f.lower().endswith('.ttf'):
                return os.path.join(fonts_dir, f)
    return ''


def apply_watermark(
    input_path: str,
    watermark_cfg: Dict[str, Any],
    width: int,
    height: int,
) -> Optional[str]:
    """
    Apply logo and/or text watermark to an exported video file.
    Returns the path to the watermarked file, or None if no watermark was applied.
    """
    if not watermark_cfg:
        return None

    logo_data = watermark_cfg.get('logoData')
    text = (watermark_cfg.get('text') or '').strip()

    if not logo_data and not text:
        return None

    dir_name = os.path.dirname(input_path)
    out_path = os.path.join(dir_name, f"wm_{uuid.uuid4().hex[:8]}.mp4")

    vf_filters = []
    input_args = ['-i', input_path]
    tmp_logo_path = None
    next_input_label = '0:v'

    # --- Logo overlay ---
    if logo_data and isinstance(logo_data, str) and logo_data.startswith('data:image'):
        try:
            logo_bytes = base64.b64decode(logo_data.split(',', 1)[1])
            tmp_logo_path = os.path.join(tempfile.gettempdir(), f"wm_logo_{uuid.uuid4().hex[:8]}.png")
            with open(tmp_logo_path, 'wb') as f:
                f.write(logo_bytes)

            input_args += ['-i', tmp_logo_path]

            logo_size_pct = max(5, min(50, int(watermark_cfg.get('logoSize', 20))))
            logo_opacity = max(10, min(100, int(watermark_cfg.get('logoOpacity', 80)))) / 100.0
            logo_w = int(width * logo_size_pct / 100)
            logo_h = int(logo_w * 0.75)
            logo_pos = str(watermark_cfg.get('logoPos', 'bottom-right'))
            margin = int(width * 0.02)

            if 'left' in logo_pos:
                x_expr = str(margin)
            elif 'right' in logo_pos:
                x_expr = f'W-w-{margin}'
            else:
                x_expr = '(W-w)/2'

            if 'top' in logo_pos:
                y_expr = str(margin)
            elif 'bottom' in logo_pos:
                y_expr = f'H-h-{margin}'
            else:
                y_expr = '(H-h)/2'

            # Scale logo with high quality, then overlay with alpha
            vf_filters.append(f'[1:v]scale={logo_w}:{logo_h}:flags=lanczos[logo]')
            # Use colorchannelmixer on the logo BEFORE overlay to preserve quality
            vf_filters.append(f'[logo]format=rgba,colorchannelmixer=aa={logo_opacity:.2f}[logo_alpha]')
            vf_filters.append(f'[0:v][logo_alpha]overlay={x_expr}:{y_expr}:format=auto[v1]')
            next_input_label = '[v1]'
        except Exception as e:
            print(f'[watermark_service] Logo decode error: {e}')
            next_input_label = '0:v'

    # --- Text watermark ---
    if text:
        text_size = max(12, min(72, int(watermark_cfg.get('textSize', 24))))
        text_opacity = max(10, min(100, int(watermark_cfg.get('textOpacity', 80)))) / 100.0
        text_color = str(watermark_cfg.get('textColor', '#ffffff')).lstrip('#')
        text_pos = str(watermark_cfg.get('textPos', 'bottom-right'))
        margin = int(width * 0.02)

        if 'left' in text_pos:
            tx = str(margin)
        elif 'right' in text_pos:
            tx = f'W-tw-{margin}'
        else:
            tx = '(W-tw)/2'

        if 'top' in text_pos:
            ty = str(margin)
        elif 'bottom' in text_pos:
            ty = f'H-th-{margin}'
        else:
            ty = '(H-th)/2'

        escaped_text = text.replace(':', '\\:').replace("'", "\\'")

        # Find a system font to avoid Fontconfig errors
        font_file = _find_system_font()
        font_param = ''
        if font_file:
            # Escape special characters for FFmpeg filter syntax
            # Backslashes and colons need escaping
            escaped_font = font_file.replace('\\', '/').replace(':', '\\:')
            font_param = f":fontfile='{escaped_font}'"

        # Use alpha in fontcolor directly: #RRGGBB@AA
        alpha_hex = format(int(text_opacity * 255), '02X')
        fontcolor = f'{text_color}@{text_opacity:.2f}'

        drawtext = f"drawtext=text='{escaped_text}':fontsize={text_size}:fontcolor={fontcolor}:x={tx}:y={ty}{font_param}"

        vf_filters.append(f'{next_input_label}{drawtext}[vout]')
        final_label = '[vout]'
    else:
        final_label = next_input_label if vf_filters else None

    if not vf_filters:
        return None

    cmd = [
        'ffmpeg', '-y',
        *input_args,
        '-filter_complex', ';'.join(vf_filters),
        '-map', final_label,
        '-map', '0:a?',
        '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '23',
        '-c:a', 'copy',
        '-movflags', '+faststart',
        out_path
    ]

    print(f'[watermark_service] FFmpeg command: {" ".join(cmd)}')

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300
        )
        if result.returncode != 0:
            print(f'[watermark_service] FFmpeg error: {result.stderr[-1000:]}')
            if os.path.exists(out_path):
                os.remove(out_path)
            return None

        os.replace(out_path, input_path)
        print(f'[watermark_service] Watermark applied: {input_path}')
        return input_path

    except Exception as e:
        print(f'[watermark_service] Error: {e}')
        if os.path.exists(out_path):
            os.remove(out_path)
        return None
    finally:
        if tmp_logo_path and os.path.exists(tmp_logo_path):
            try:
                os.remove(tmp_logo_path)
            except OSError:
                pass


def probe_video_size(path: str) -> tuple:
    """Get video width and height using ffprobe."""
    try:
        cmd = [
            'ffprobe', '-v', 'error',
            '-select_streams', 'v:0',
            '-show_entries', 'stream=width,height',
            '-of', 'csv=p=0',
            path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode == 0:
            parts = result.stdout.strip().split(',')
            if len(parts) == 2:
                return int(parts[0]), int(parts[1])
    except Exception:
        pass
    return 1920, 1080
