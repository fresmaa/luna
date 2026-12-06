# luna_custom/api/routes.py
# API endpoints for custom features

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
import os

router = APIRouter()
class GenerateCaptionRequest(BaseModel):
    transcript: str
    clip_title: Optional[str] = ""
    language: str = "id"
    source_url: Optional[str] = ""

class GenerateCaptionResponse(BaseModel):
    success: bool
    caption: Optional[str] = None
    title: Optional[str] = None
    hashtags: Optional[str] = None
    source_url: Optional[str] = None
    error: Optional[str] = None

@router.post("/generate-caption", response_model=GenerateCaptionResponse)
async def generate_caption(request: GenerateCaptionRequest):
    """
    Generate AI caption, title, and hashtags from transcript
    """
    try:
        # Import LLM functions from Luna core
        from luna.clipper.llm import call_llm
        from luna.clipper.config import llm_provider
        
        provider = llm_provider()
        
        # Build prompt based on language
        if request.language == "id":
            lang_instruction = "Respond in Indonesian (Bahasa Indonesia)"
        else:
            lang_instruction = "Respond in English"
        
        prompt = f"""You are a social media content expert. Based on the following video transcript, generate engaging content for social media posts.

{lang_instruction}

Video Transcript:
{request.transcript}

{"Video Title: " + request.clip_title if request.clip_title else ""}

{"Source URL: " + request.source_url if request.source_url else ""}

Please generate:
1. CAPTION: An engaging, concise caption (2-3 sentences max, with emojis if appropriate)
   - If source_url is provided, append this exact line at the end of the caption:
     "Tonton episode lengkapnya di channel resmi: 👉 [Link Video Asli]"
2. TITLE: A catchy, attention-grabbing title (max 60 characters)
3. HASHTAGS: 5-8 relevant hashtags (format: #hashtag1 #hashtag2 ...)

Return your response in this exact JSON format:
{{
  "caption": "your caption here",
  "title": "your title here",
  "hashtags": "#tag1 #tag2 #tag3",
  "source_url": "the source url if provided, otherwise empty string"
}}
"""
        
        # Call LLM
        response_text = call_llm(prompt)
        
        # Parse JSON response
        import json
        try:
            result = json.loads(response_text)
            return GenerateCaptionResponse(
                success=True,
                caption=result.get("caption", ""),
                title=result.get("title", ""),
                hashtags=result.get("hashtags", "")
            )
        except json.JSONDecodeError:
            # If JSON parsing fails, try to extract content
            return GenerateCaptionResponse(
                success=False,
                error="Failed to parse AI response. Raw response: " + response_text[:200]
            )
            
    except Exception as e:
        import traceback
        print(f"[generate-caption] Error: {traceback.format_exc()}", flush=True)
        return GenerateCaptionResponse(
            success=False,
            error=str(e)
        )


# ============================================
# WATERMARK POST-PROCESSING
# ============================================

class ApplyWatermarkRequest(BaseModel):
    video_path: str
    watermark: dict

class ApplyWatermarkResponse(BaseModel):
    success: bool
    video_path: Optional[str] = None
    error: Optional[str] = None

@router.post("/apply-watermark", response_model=ApplyWatermarkResponse)
async def apply_watermark(request: ApplyWatermarkRequest):
    """
    Apply watermark overlay to an exported video file.
    Called by frontend after normal export completes.
    """
    try:
        from luna_custom.watermark_service import apply_watermark as do_apply, probe_video_size
        
        if not os.path.exists(request.video_path):
            return ApplyWatermarkResponse(
                success=False,
                error=f"Video file not found: {request.video_path}"
            )
        
        # Probe video dimensions
        width, height = probe_video_size(request.video_path)
        
        # Apply watermark
        result_path = do_apply(
            request.video_path,
            request.watermark,
            width,
            height
        )
        
        if result_path:
            return ApplyWatermarkResponse(
                success=True,
                video_path=result_path
            )
        else:
            return ApplyWatermarkResponse(
                success=False,
                error="Watermark application failed"
            )
            
    except Exception as e:
        import traceback
        print(f"[apply-watermark] Error: {traceback.format_exc()}", flush=True)
        return ApplyWatermarkResponse(
            success=False,
            error=str(e)
        )
