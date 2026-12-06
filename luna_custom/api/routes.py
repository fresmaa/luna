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

class GenerateCaptionResponse(BaseModel):
    success: bool
    caption: Optional[str] = None
    title: Optional[str] = None
    hashtags: Optional[str] = None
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

Please generate:
1. CAPTION: An engaging, concise caption (2-3 sentences max, with emojis if appropriate)
2. TITLE: A catchy, attention-grabbing title (max 60 characters)
3. HASHTAGS: 5-8 relevant hashtags (format: #hashtag1 #hashtag2 ...)

Return your response in this exact JSON format:
{{
  "caption": "your caption here",
  "title": "your title here",
  "hashtags": "#tag1 #tag2 #tag3"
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
