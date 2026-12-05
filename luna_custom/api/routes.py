"""
Custom API routes for Luna extensions.

Provides endpoints for:
- Copyright safety transformations (audio/visual)
- Watermark overlay
- Complete "prepare for YouTube" workflow
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional
import os
import tempfile

from ..copyright_safety.audio_transform import apply_audio_transform
from ..copyright_safety.visual_transform import apply_visual_transform
from ..branding.watermark import add_watermark

router = APIRouter()


class PrepareForYouTubeRequest(BaseModel):
    """Request model for preparing a clip for YouTube upload."""
    clip_id: str = Field(..., description="Clip ID from Luna workspace")
    
    # Audio transformations
    audio_pitch: float = Field(1.0, ge=-2.0, le=2.0, description="Pitch shift in semitones (-2 to +2)")
    background_music: bool = Field(True, description="Add background music")
    music_volume: float = Field(0.15, ge=0.0, le=1.0, description="Background music volume (0-1)")
    
    # Visual transformations
    zoom_effect: float = Field(1.15, ge=1.0, le=1.5, description="Zoom level (1.0 = no zoom, 1.15 = 15% zoom)")
    color_grade: str = Field("warm", description="Color grade preset (warm, cool, cinematic, bw, none)")
    mirror_horizontal: bool = Field(False, description="Flip video horizontally")
    
    # Branding
    watermark: bool = Field(True, description="Add watermark overlay")
    watermark_path: Optional[str] = Field(None, description="Path to watermark image")
    watermark_position: str = Field("bottom-right", description="Watermark position")
    watermark_opacity: float = Field(0.7, ge=0.0, le=1.0, description="Watermark opacity (0-1)")


class PrepareForYouTubeResponse(BaseModel):
    """Response model for prepare-for-youtube endpoint."""
    success: bool
    output_path: Optional[str] = None
    transformations_applied: list[str] = []
    error: Optional[str] = None


class TransformAudioRequest(BaseModel):
    """Request model for audio transformation only."""
    clip_id: str
    pitch_semitones: float = Field(1.0, ge=-2.0, le=2.0)
    background_music: bool = True
    music_volume: float = Field(0.15, ge=0.0, le=1.0)
    normalize: bool = True


class TransformVisualRequest(BaseModel):
    """Request model for visual transformation only."""
    clip_id: str
    zoom_level: float = Field(1.15, ge=1.0, le=1.5)
    color_grade: str = "warm"
    mirror_horizontal: bool = False


class WatermarkRequest(BaseModel):
    """Request model for watermark overlay."""
    clip_id: str
    watermark_path: str
    position: str = "bottom-right"
    opacity: float = Field(0.7, ge=0.0, le=1.0)
    scale: float = Field(0.15, ge=0.05, le=0.5)


@router.post("/prepare-for-youtube", response_model=PrepareForYouTubeResponse)
async def prepare_for_youtube(request: PrepareForYouTubeRequest):
    """
    Apply all copyright safety transformations to a clip.
    
    This endpoint combines audio, visual, and branding transformations
    to make clips safer for YouTube upload by avoiding Content ID detection.
    
    Transformations applied:
    - Audio: pitch shift, background music, normalization
    - Visual: zoom effect, color grading
    - Branding: watermark overlay (optional)
    
    Returns the path to the transformed clip.
    """
    try:
        # TODO: Get actual clip path from Luna's vault system
        # For now, use placeholder path structure
        input_path = f"output/{request.clip_id}/clip.mp4"
        
        if not os.path.exists(input_path):
            raise HTTPException(status_code=404, detail=f"Clip not found: {request.clip_id}")
        
        # Create temporary output files
        temp_dir = tempfile.mkdtemp(prefix="luna_custom_")
        visual_output = os.path.join(temp_dir, "visual.mp4")
        audio_output = os.path.join(temp_dir, "audio.mp4")
        final_output = os.path.join(temp_dir, "final.mp4")
        
        transformations = []
        
        # Step 1: Apply visual transform
        print(f"[prepare-for-youtube] Step 1/3: Visual transform", flush=True)
        success = apply_visual_transform(
            input_path=input_path,
            output_path=visual_output,
            zoom_level=request.zoom_effect,
            color_grade=request.color_grade,
            mirror_horizontal=request.mirror_horizontal
        )
        
        if not success:
            return PrepareForYouTubeResponse(
                success=False,
                error="Visual transform failed"
            )
        transformations.append("visual_transform")
        
        # Step 2: Apply audio transform
        print(f"[prepare-for-youtube] Step 2/3: Audio transform", flush=True)
        music_path = None
        if request.background_music:
            # Look for default background music
            default_music = "luna_custom/assets/music/default.mp3"
            if os.path.exists(default_music):
                music_path = default_music
        
        success = apply_audio_transform(
            input_path=visual_output,
            output_path=audio_output,
            pitch_semitones=request.audio_pitch,
            background_music_path=music_path,
            music_volume=request.music_volume,
            normalize=True
        )
        
        if not success:
            return PrepareForYouTubeResponse(
                success=False,
                error="Audio transform failed"
            )
        transformations.append("audio_transform")
        if music_path:
            transformations.append("background_music")
        
        # Step 3: Add watermark (if requested)
        if request.watermark and request.watermark_path:
            print(f"[prepare-for-youtube] Step 3/3: Watermark", flush=True)
            success = add_watermark(
                input_path=audio_output,
                output_path=final_output,
                watermark_path=request.watermark_path,
                position=request.watermark_position,
                opacity=request.watermark_opacity
            )
            
            if not success:
                return PrepareForYouTubeResponse(
                    success=False,
                    error="Watermark failed"
                )
            transformations.append("watermark")
        else:
            # No watermark, just rename
            final_output = audio_output
        
        # Cleanup intermediate files
        for temp_file in [visual_output, audio_output]:
            if os.path.exists(temp_file) and temp_file != final_output:
                try:
                    os.remove(temp_file)
                except:
                    pass
        
        return PrepareForYouTubeResponse(
            success=True,
            output_path=final_output,
            transformations_applied=transformations
        )
        
    except HTTPException:
        raise
    except Exception as e:
        return PrepareForYouTubeResponse(
            success=False,
            error=str(e)
        )


@router.post("/transform-audio")
async def transform_audio(request: TransformAudioRequest):
    """
    Apply audio transformation only.
    
    Use this endpoint when you only need to modify the audio track
    without visual changes.
    """
    try:
        input_path = f"output/{request.clip_id}/clip.mp4"
        
        if not os.path.exists(input_path):
            raise HTTPException(status_code=404, detail=f"Clip not found: {request.clip_id}")
        
        temp_dir = tempfile.mkdtemp(prefix="luna_audio_")
        output_path = os.path.join(temp_dir, "audio_transformed.mp4")
        
        music_path = None
        if request.background_music:
            default_music = "luna_custom/assets/music/default.mp3"
            if os.path.exists(default_music):
                music_path = default_music
        
        success = apply_audio_transform(
            input_path=input_path,
            output_path=output_path,
            pitch_semitones=request.pitch_semitones,
            background_music_path=music_path,
            music_volume=request.music_volume,
            normalize=request.normalize
        )
        
        if not success:
            raise HTTPException(status_code=500, detail="Audio transform failed")
        
        return {
            "success": True,
            "output_path": output_path,
            "transformations": ["audio_transform"]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/transform-visual")
async def transform_visual(request: TransformVisualRequest):
    """
    Apply visual transformation only.
    
    Use this endpoint when you only need to modify the video track
    without audio changes.
    """
    try:
        input_path = f"output/{request.clip_id}/clip.mp4"
        
        if not os.path.exists(input_path):
            raise HTTPException(status_code=404, detail=f"Clip not found: {request.clip_id}")
        
        temp_dir = tempfile.mkdtemp(prefix="luna_visual_")
        output_path = os.path.join(temp_dir, "visual_transformed.mp4")
        
        success = apply_visual_transform(
            input_path=input_path,
            output_path=output_path,
            zoom_level=request.zoom_level,
            color_grade=request.color_grade,
            mirror_horizontal=request.mirror_horizontal
        )
        
        if not success:
            raise HTTPException(status_code=500, detail="Visual transform failed")
        
        return {
            "success": True,
            "output_path": output_path,
            "transformations": ["visual_transform"]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/add-watermark")
async def add_watermark_endpoint(request: WatermarkRequest):
    """
    Add watermark overlay only.
    
    Use this endpoint when you only need to add a watermark
    without other transformations.
    """
    try:
        input_path = f"output/{request.clip_id}/clip.mp4"
        
        if not os.path.exists(input_path):
            raise HTTPException(status_code=404, detail=f"Clip not found: {request.clip_id}")
        
        if not os.path.exists(request.watermark_path):
            raise HTTPException(status_code=404, detail=f"Watermark not found: {request.watermark_path}")
        
        temp_dir = tempfile.mkdtemp(prefix="luna_watermark_")
        output_path = os.path.join(temp_dir, "watermarked.mp4")
        
        success = add_watermark(
            input_path=input_path,
            output_path=output_path,
            watermark_path=request.watermark_path,
            position=request.position,
            opacity=request.opacity,
            scale=request.scale
        )
        
        if not success:
            raise HTTPException(status_code=500, detail="Watermark failed")
        
        return {
            "success": True,
            "output_path": output_path,
            "transformations": ["watermark"]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health_check():
    """
    Health check endpoint for custom module.
    
    Returns status of custom features and available transformations.
    """
    return {
        "status": "healthy",
        "module": "luna_custom",
        "version": "1.0.0",
        "features": {
            "audio_transform": True,
            "visual_transform": True,
            "watermark": True,
            "prepare_for_youtube": True
        },
        "available_presets": {
            "color_grades": ["warm", "cool", "cinematic", "bw", "vintage", "none"],
            "watermark_positions": ["top-left", "top-right", "bottom-left", "bottom-right", "center"]
        }
    }
