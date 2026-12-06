# luna_custom/__init__.py
# Custom extensions for Luna - isolated from upstream to avoid merge conflicts

import os
from .html_injector import register_custom_ui
from .api.routes import router as custom_router

def register_custom_routes(app):
    """Register custom UI and API routes"""
    register_custom_ui(app)
    app.include_router(custom_router, prefix="/api/custom", tags=["custom"])
    
    # Monkey-patch export functions to apply watermark
    _patch_export_functions()

def _patch_export_functions():
    """Monkey-patch Luna's export functions to inject watermark directly into FFmpeg command"""
    try:
        from luna import studio_service
        from luna_custom.watermark_integration import inject_watermark_into_command
        
        print("[luna_custom] Starting to patch export functions...")
        
        # Store original functions
        _orig_run_ffmpeg = studio_service._run_ffmpeg_with_progress
        
        # Track temporary logo file for cleanup
        _temp_logo_path = [None]
        
        def _patched_run_ffmpeg(cmd, *args, **kwargs):
            """Intercept FFmpeg command and inject watermark filters"""
            # Check if this is a video export command (has video encoding)
            is_video_export = any(arg in ['-c:v', '-vf', '-filter_complex'] for arg in cmd)
            
            if is_video_export and _patched_run_ffmpeg.watermark_cfg:
                try:
                    # Get video dimensions from source
                    width, height = _patched_run_ffmpeg.video_dimensions
                    if width and height:
                        # Inject watermark filters
                        modified_cmd, tmp_logo = inject_watermark_into_command(
                            cmd, 
                            _patched_run_ffmpeg.watermark_cfg,
                            width,
                            height
                        )
                        
                        # Track temp logo for cleanup
                        if tmp_logo:
                            _temp_logo_path[0] = tmp_logo
                        
                        print(f"[luna_custom] Watermark injected into FFmpeg command")
                        cmd = modified_cmd
                except Exception as e:
                    print(f"[luna_custom] Error injecting watermark: {e}")
            
            # Call original function
            result = _orig_run_ffmpeg(cmd, *args, **kwargs)
            
            # Cleanup temp logo file
            if _temp_logo_path[0] and os.path.exists(_temp_logo_path[0]):
                try:
                    os.remove(_temp_logo_path[0])
                    _temp_logo_path[0] = None
                except:
                    pass
            
            return result
        
        # Attach metadata to the patched function
        _patched_run_ffmpeg.watermark_cfg = None
        _patched_run_ffmpeg.video_dimensions = (None, None)
        
        # Store original export_studio_clip
        _orig_export_studio_clip = studio_service.export_studio_clip
        
        def _patched_export_studio_clip(project_id, clip_id, edit_payload, progress_cb=None, stage_cb=None, cancel_ctx=None):
            """Set watermark config before export, then call original"""
            # Extract watermark config
            watermark_cfg = edit_payload.get('watermark') if isinstance(edit_payload, dict) else None
            
            if watermark_cfg and (watermark_cfg.get('logoData') or watermark_cfg.get('text', '').strip()):
                print(f"[luna_custom] Watermark detected, will inject into FFmpeg")
                
                # Get video dimensions
                try:
                    proj, folder, _, src_path, err = studio_service._resolve_project_clip(project_id, clip_id)
                    if src_path and os.path.exists(src_path):
                        from luna_custom.watermark_service import probe_video_size
                        width, height = probe_video_size(src_path)
                        _patched_run_ffmpeg.video_dimensions = (width, height)
                        print(f"[luna_custom] Video dimensions: {width}x{height}")
                except Exception as e:
                    print(f"[luna_custom] Could not probe video dimensions: {e}")
                
                # Set watermark config for the FFmpeg interceptor
                _patched_run_ffmpeg.watermark_cfg = watermark_cfg
            else:
                _patched_run_ffmpeg.watermark_cfg = None
            
            # Call original export
            result = _orig_export_studio_clip(project_id, clip_id, edit_payload, progress_cb, stage_cb, cancel_ctx)
            
            # Clear watermark config
            _patched_run_ffmpeg.watermark_cfg = None
            _patched_run_ffmpeg.video_dimensions = (None, None)
            
            return result
        
        # Replace functions
        studio_service._run_ffmpeg_with_progress = _patched_run_ffmpeg
        studio_service.export_studio_clip = _patched_export_studio_clip
        
        print("[luna_custom] [OK] Export functions patched successfully")
        
    except Exception as e:
        import traceback
        print(f"[luna_custom] [FAIL] Failed to patch export functions: {e}")
        print(f"[luna_custom] Traceback: {traceback.format_exc()}")
