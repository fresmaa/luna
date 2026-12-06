"""
Watermark integration for Luna Studio export
Injects watermark filters directly into FFmpeg command chain
"""
import os
import base64
import tempfile
import uuid
from typing import Dict, Any, List, Optional, Tuple


def _find_system_font() -> str:
    """Find a usable font file on the system."""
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
    fonts_dir = os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts')
    if os.path.isdir(fonts_dir):
        for f in os.listdir(fonts_dir):
            if f.lower().endswith('.ttf'):
                return os.path.join(fonts_dir, f)
    return ''


def build_watermark_filters(
    watermark_cfg: Dict[str, Any],
    width: int,
    height: int,
    input_label: str = "0:v"
) -> Tuple[List[str], str, Optional[str]]:
    """
    Build FFmpeg watermark filters.
    
    Returns:
        (filters, output_label, temp_logo_path)
    """
    if not watermark_cfg:
        return [], input_label, None
    
    logo_data = watermark_cfg.get('logoData')
    text = (watermark_cfg.get('text') or '').strip()
    
    if not logo_data and not text:
        return [], input_label, None
    
    filters = []
    tmp_logo_path = None
    current_label = input_label
    logo_input_idx = 1  # Logo will be input #1
    
    # Logo overlay
    if logo_data and isinstance(logo_data, str) and logo_data.startswith('data:image'):
        try:
            logo_bytes = base64.b64decode(logo_data.split(',', 1)[1])
            tmp_logo_path = os.path.join(tempfile.gettempdir(), f"wm_logo_{uuid.uuid4().hex[:8]}.png")
            with open(tmp_logo_path, 'wb') as f:
                f.write(logo_bytes)
            
            logo_size_pct = max(5, min(50, int(watermark_cfg.get('logoSize', 20))))
            logo_opacity = max(10, min(100, int(watermark_cfg.get('logoOpacity', 80)))) / 100.0
            logo_w = int(width * logo_size_pct / 100)
            # Use -1 for height to maintain original aspect ratio
            logo_h = -1
            logo_pos = str(watermark_cfg.get('logoPos', 'bottom-right'))
            margin = int(width * 0.02)
            
            # Position calculations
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
            
            # Build logo filters - use yuva444p to preserve full chroma quality
            filters.append(f'[{logo_input_idx}:v]scale={logo_w}:{logo_h}:flags=lanczos,format=yuva444p[logo]')
            # Apply opacity via colorchannelmixer on full-resolution format
            filters.append(f'[logo]colorchannelmixer=aa={logo_opacity:.2f}[logo_alpha]')
            filters.append(f'{current_label}[logo_alpha]overlay={x_expr}:{y_expr}:format=auto[wm1]')
            current_label = '[wm1]'
            logo_input_idx = 2  # Text will use next input if needed
            
        except Exception as e:
            print(f'[watermark_integration] Logo decode error: {e}')
    
    # Text watermark
    if text:
        text_size = max(12, min(72, int(watermark_cfg.get('textSize', 24))))
        text_opacity = max(10, min(100, int(watermark_cfg.get('textOpacity', 80)))) / 100.0
        text_color = str(watermark_cfg.get('textColor', '#ffffff')).lstrip('#')
        text_pos = str(watermark_cfg.get('textPos', 'bottom-right'))
        margin = int(width * 0.02)
        
        # Position calculations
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
        
        # Escape text and font path
        escaped_text = text.replace(':', '\\:').replace("'", "\\'")
        font_file = _find_system_font()
        font_param = ''
        if font_file:
            escaped_font = font_file.replace('\\', '/').replace(':', '\\:')
            font_param = f":fontfile='{escaped_font}'"
        
        fontcolor = f'{text_color}@{text_opacity:.2f}'
        drawtext = f"drawtext=text='{escaped_text}':fontsize={text_size}:fontcolor={fontcolor}:x={tx}:y={ty}{font_param}"
        
        filters.append(f'{current_label}{drawtext}[wmout]')
        current_label = '[wmout]'
    
    return filters, current_label, tmp_logo_path


def inject_watermark_into_command(
    cmd: List[str],
    watermark_cfg: Dict[str, Any],
    width: int,
    height: int
) -> Tuple[List[str], Optional[str]]:
    """
    Inject watermark filters into an existing FFmpeg command.
    
    Returns:
        (modified_command, temp_logo_path)
    """
    if not watermark_cfg:
        return cmd, None
    
    # Build watermark filters first
    wm_filters, output_label, tmp_logo_path = build_watermark_filters(
        watermark_cfg, width, height, "0:v"
    )
    
    if not wm_filters:
        return cmd, None
    
    new_cmd = cmd.copy()
    
    # Add logo input if needed
    if tmp_logo_path:
        # Find last -i argument
        last_i_idx = None
        for i, arg in enumerate(new_cmd):
            if arg == '-i':
                last_i_idx = i
        if last_i_idx is not None:
            new_cmd.insert(last_i_idx + 2, '-i')
            new_cmd.insert(last_i_idx + 3, tmp_logo_path)
    
    # Find existing video filter
    vf_idx = None
    fc_idx = None
    for i, arg in enumerate(new_cmd):
        if arg == '-vf' and vf_idx is None:
            vf_idx = i
        elif arg == '-filter_complex' and fc_idx is None:
            fc_idx = i
    
    if vf_idx is not None:
        # Convert -vf to -filter_complex
        existing_vf = new_cmd[vf_idx + 1]
        
        # Build combined filter chain
        # First, wrap existing vf with input/output labels
        combined_filters = f"[0:v]{existing_vf}[tmp]"
        
        # Update watermark filters to use [tmp] as input
        wm_filters_updated = []
        for f in wm_filters:
            if f.startswith("0:v"):
                f = "[tmp]" + f[3:]
            wm_filters_updated.append(f)
        
        combined_filters += ';' + ';'.join(wm_filters_updated)
        
        # Replace -vf with -filter_complex
        new_cmd[vf_idx] = '-filter_complex'
        new_cmd[vf_idx + 1] = combined_filters
        
        # Update video mapping to use output label
        for i, arg in enumerate(new_cmd):
            if arg == '-map' and i + 1 < len(new_cmd):
                next_arg = new_cmd[i + 1]
                if next_arg.startswith('0:v'):
                    new_cmd[i + 1] = output_label
                    break
    
    elif fc_idx is not None:
        # Append to existing -filter_complex
        existing_fc = new_cmd[fc_idx + 1]
        
        # Determine input label from existing filters
        input_label = "0:v"
        if '[vout]' in existing_fc:
            input_label = '[vout]'
        
        # Rebuild watermark filters with correct input
        wm_filters, output_label, tmp_logo_path = build_watermark_filters(
            watermark_cfg, width, height, input_label
        )
        
        combined_filters = existing_fc + ';' + ';'.join(wm_filters)
        new_cmd[fc_idx + 1] = combined_filters
        
        # Update video mapping
        for i, arg in enumerate(new_cmd):
            if arg == '-map' and i + 1 < len(new_cmd):
                next_arg = new_cmd[i + 1]
                if next_arg.startswith('0:v') or next_arg == '[vout]':
                    new_cmd[i + 1] = output_label
                    break
    
    else:
        # No existing filters, add new -filter_complex
        filter_str = ';'.join(wm_filters)
        
        # Find position to insert (before -map or -c:v)
        insert_idx = len(new_cmd)
        for i, arg in enumerate(new_cmd):
            if arg in ['-map', '-c:v', '-c:a']:
                insert_idx = i
                break
        
        new_cmd.insert(insert_idx, filter_str)
        new_cmd.insert(insert_idx, '-filter_complex')
        
        # Update video mapping
        for i, arg in enumerate(new_cmd):
            if arg == '-map' and i + 1 < len(new_cmd):
                next_arg = new_cmd[i + 1]
                if next_arg.startswith('0:v'):
                    new_cmd[i + 1] = output_label
                    break
    
    return new_cmd, tmp_logo_path
