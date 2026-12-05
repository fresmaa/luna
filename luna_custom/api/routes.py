"""
Custom API routes for Luna extensions.

Provides endpoints for:
- Copyright safety transformations (audio/visual)
- Watermark overlay
- Complete "prepare for YouTube" workflow
- Metadata generation (title, description, thumbnail)
- Background music library management
"""

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import Optional, List
import os
import tempfile

from ..copyright_safety.audio_transform import apply_audio_transform
from ..copyright_safety.visual_transform import apply_visual_transform
from ..branding.watermark import add_watermark
from ..metadata import (
    generate_title,
    generate_title_variations,
    generate_description,
    generate_thumbnail,
    generate_thumbnail_grid,
    MusicLibrary
)

router = APIRouter()

# Path to music library (relative to luna_custom module)
MUSIC_LIBRARY_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "assets", "music"
)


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

    # Metadata
    generate_title: bool = Field(True, description="Auto-generate YouTube title")
    generate_description: bool = Field(True, description="Auto-generate YouTube description")
    generate_thumbnail: bool = Field(True, description="Auto-generate YouTube thumbnail")
    original_creator: str = Field("", description="Original content creator for credits")
    original_url: str = Field("", description="Original video URL for credits")
    language: str = Field("id", description="Language for metadata (id/en)")


class PrepareForYouTubeResponse(BaseModel):
    """Response model for prepare-for-youtube endpoint."""
    success: bool
    output_path: Optional[str] = None
    transformations_applied: list[str] = []
    metadata: Optional[dict] = None
    thumbnail_path: Optional[str] = None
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


class GenerateTitleRequest(BaseModel):
    """Request model for title generation."""
    transcript_text: str
    style: str = "engaging"
    count: int = Field(1, ge=1, le=5)


class GenerateDescriptionRequest(BaseModel):
    """Request model for description generation."""
    transcript_text: str
    original_title: str = ""
    original_creator: str = ""
    original_url: str = ""
    include_disclaimer: bool = True
    language: str = "id"


class GenerateThumbnailRequest(BaseModel):
    """Request model for thumbnail generation."""
    clip_id: str
    timestamp: Optional[float] = None
    text_overlay: str = ""
    grid_mode: bool = False


class MusicLibraryRequest(BaseModel):
    """Request model for music library operations."""
    action: str = Field(..., description="Action: list, add, remove, stats")
    mood: Optional[str] = None
    track_path: Optional[str] = None


@router.post("/prepare-for-youtube", response_model=PrepareForYouTubeResponse)
async def prepare_for_youtube(request: PrepareForYouTubeRequest):
    """
    Apply all copyright safety transformations to a clip.
    """
    try:
        input_path = f"output/{request.clip_id}/clip.mp4"

        if not os.path.exists(input_path):
            raise HTTPException(status_code=404, detail=f"Clip not found: {request.clip_id}")

        temp_dir = tempfile.mkdtemp(prefix="luna_custom_")
        visual_output = os.path.join(temp_dir, "visual.mp4")
        audio_output = os.path.join(temp_dir, "audio.mp4")
        final_output = os.path.join(temp_dir, "final.mp4")

        transformations = []
        metadata_result = None
        thumbnail_result = None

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
            return PrepareForYouTubeResponse(success=False, error="Visual transform failed")
        transformations.append("visual_transform")

        # Step 2: Apply audio transform
        print(f"[prepare-for-youtube] Step 2/3: Audio transform", flush=True)
        music_path = None
        if request.background_music:
            library = MusicLibrary(MUSIC_LIBRARY_PATH)
            music_path = library.get_random_track()

        success = apply_audio_transform(
            input_path=visual_output,
            output_path=audio_output,
            pitch_semitones=request.audio_pitch,
            background_music_path=music_path,
            music_volume=request.music_volume,
            normalize=True
        )

        if not success:
            return PrepareForYouTubeResponse(success=False, error="Audio transform failed")
        transformations.append("audio_transform")
        if music_path:
            transformations.append("background_music")

        # Step 3: Add watermark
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
                return PrepareForYouTubeResponse(success=False, error="Watermark failed")
            transformations.append("watermark")
        else:
            final_output = audio_output

        # Step 4: Generate metadata
        if request.generate_title or request.generate_description:
            print(f"[prepare-for-youtube] Generating metadata", flush=True)
            transcript = "Video clip"  # TODO: Get actual transcript
            metadata_result = {}

            if request.generate_title:
                titles = generate_title_variations(transcript, count=3)
                metadata_result["titles"] = titles
                metadata_result["recommended_title"] = titles[0] if titles else ""

            if request.generate_description:
                description = generate_description(
                    transcript_text=transcript,
                    original_creator=request.original_creator,
                    original_url=request.original_url,
                    language=request.language
                )
                metadata_result["description"] = description

            transformations.append("metadata")

        # Step 5: Generate thumbnail
        if request.generate_thumbnail:
            print(f"[prepare-for-youtube] Generating thumbnail", flush=True)
            thumb_output = os.path.join(temp_dir, "thumbnail.jpg")
            success = generate_thumbnail(
                video_path=final_output,
                output_path=thumb_output,
                text_overlay=metadata_result.get("recommended_title", "") if metadata_result else ""
            )
            if success:
                thumbnail_result = thumb_output
                transformations.append("thumbnail")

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
            transformations_applied=transformations,
            metadata=metadata_result,
            thumbnail_path=thumbnail_result
        )

    except HTTPException:
        raise
    except Exception as e:
        return PrepareForYouTubeResponse(success=False, error=str(e))


@router.post("/transform-audio")
async def transform_audio(request: TransformAudioRequest):
    """Apply audio transformation only."""
    try:
        input_path = f"output/{request.clip_id}/clip.mp4"

        if not os.path.exists(input_path):
            raise HTTPException(status_code=404, detail=f"Clip not found: {request.clip_id}")

        temp_dir = tempfile.mkdtemp(prefix="luna_audio_")
        output_path = os.path.join(temp_dir, "audio_transformed.mp4")

        music_path = None
        if request.background_music:
            library = MusicLibrary(MUSIC_LIBRARY_PATH)
            music_path = library.get_random_track()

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

        return {"success": True, "output_path": output_path, "transformations": ["audio_transform"]}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/transform-visual")
async def transform_visual(request: TransformVisualRequest):
    """Apply visual transformation only."""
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

        return {"success": True, "output_path": output_path, "transformations": ["visual_transform"]}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/add-watermark")
async def add_watermark_endpoint(request: WatermarkRequest):
    """Add watermark overlay only."""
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

        return {"success": True, "output_path": output_path, "transformations": ["watermark"]}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# --- Metadata Endpoints ---


@router.post("/generate-title")
async def generate_title_endpoint(request: GenerateTitleRequest):
    """Generate YouTube-optimized title from transcript."""
    try:
        if request.count > 1:
            titles = generate_title_variations(request.transcript_text, count=request.count)
            return {"success": True, "titles": titles}
        else:
            title = generate_title(request.transcript_text, style=request.style)
            return {"success": True, "title": title}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate-description")
async def generate_description_endpoint(request: GenerateDescriptionRequest):
    """Generate YouTube description from transcript."""
    try:
        description = generate_description(
            transcript_text=request.transcript_text,
            original_title=request.original_title,
            original_creator=request.original_creator,
            original_url=request.original_url,
            include_disclaimer=request.include_disclaimer,
            language=request.language
        )
        return {"success": True, "description": description}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate-thumbnail")
async def generate_thumbnail_endpoint(request: GenerateThumbnailRequest):
    """Generate YouTube thumbnail from clip."""
    try:
        input_path = f"output/{request.clip_id}/clip.mp4"

        if not os.path.exists(input_path):
            raise HTTPException(status_code=404, detail=f"Clip not found: {request.clip_id}")

        temp_dir = tempfile.mkdtemp(prefix="luna_thumb_")
        thumb_output = os.path.join(temp_dir, "thumbnail.jpg")

        if request.grid_mode:
            success = generate_thumbnail_grid(
                video_path=input_path,
                output_path=thumb_output,
                columns=3,
                rows=1
            )
        else:
            success = generate_thumbnail(
                video_path=input_path,
                output_path=thumb_output,
                timestamp=request.timestamp,
                text_overlay=request.text_overlay
            )

        if not success:
            raise HTTPException(status_code=500, detail="Thumbnail generation failed")

        return FileResponse(thumb_output, media_type="image/jpeg", filename="thumbnail.jpg")

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# --- Music Library Endpoints ---


@router.post("/music-library")
async def manage_music_library(request: MusicLibraryRequest):
    """Manage background music library."""
    try:
        library = MusicLibrary(MUSIC_LIBRARY_PATH)

        if request.action == "list":
            tracks = library.list_tracks(request.mood)
            return {
                "success": True,
                "tracks": tracks,
                "count": len(tracks),
                "mood": request.mood or "all"
            }

        elif request.action == "stats":
            stats = library.get_library_stats()
            return {"success": True, **stats}

        elif request.action == "add":
            if not request.track_path or not request.mood:
                raise HTTPException(status_code=400, detail="track_path and mood are required for 'add' action")

            success = library.add_track(request.track_path, request.mood)
            return {"success": success, "action": "add"}

        elif request.action == "remove":
            if not request.track_path:
                raise HTTPException(status_code=400, detail="track_path is required for 'remove' action")

            success = library.remove_track(request.track_path)
            return {"success": success, "action": "remove"}

        else:
            raise HTTPException(status_code=400, detail=f"Unknown action: {request.action}")

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health_check():
    """Health check endpoint for custom module."""
    library = MusicLibrary(MUSIC_LIBRARY_PATH)
    stats = library.get_library_stats()

    return {
        "status": "healthy",
        "module": "luna_custom",
        "version": "1.0.0",
        "features": {
            "audio_transform": True,
            "visual_transform": True,
            "watermark": True,
            "prepare_for_youtube": True,
            "metadata_generation": True,
            "music_library": True
        },
        "available_presets": {
            "color_grades": ["warm", "cool", "cinematic", "bw", "vintage", "none"],
            "watermark_positions": ["top-left", "top-right", "bottom-left", "bottom-right", "center"],
            "title_styles": ["engaging", "question", "listicle", "howto"],
            "description_templates": ["default", "gaming", "tutorial", "vlog"],
            "music_moods": ["upbeat", "calm", "dramatic", "funny", "cinematic"]
        },
        "music_library_stats": stats
    }
