"""
Auto description builder for YouTube uploads.

Generates SEO-optimized descriptions with timestamps, credits, and disclaimers.
"""

from typing import Optional, List
from datetime import datetime


def generate_description(
    transcript_text: str,
    original_title: str = "",
    original_creator: str = "",
    original_url: str = "",
    clip_timestamps: Optional[List[dict]] = None,
    include_disclaimer: bool = True,
    include_credits: bool = True,
    language: str = "id"
) -> str:
    """
    Generate YouTube-optimized description.
    
    Args:
        transcript_text: Full transcript text from the clip
        original_title: Original video title
        original_creator: Original creator/channel name
        original_url: Original video URL
        clip_timestamps: List of timestamps with labels (optional)
        include_disclaimer: Include fair use disclaimer (default True)
        include_credits: Include credits to original creator (default True)
        language: Language for description ("id" or "en")
    
    Returns:
        Formatted description string
    """
    sections = []
    
    # Hook/Summary
    summary = _generate_summary(transcript_text, language)
    sections.append(summary)
    sections.append("")
    
    # Timestamps/Chapters
    if clip_timestamps:
        chapters = _format_chapters(clip_timestamps)
        if chapters:
            sections.append("⏱️ Timestamps:")
            sections.append(chapters)
            sections.append("")
    
    # Credits
    if include_credits and (original_creator or original_url):
        credits = _format_credits(original_title, original_creator, original_url, language)
        sections.append(credits)
        sections.append("")
    
    # Hashtags
    hashtags = _generate_hashtags(transcript_text, count=10)
    if hashtags:
        sections.append(hashtags)
        sections.append("")
    
    # Disclaimer
    if include_disclaimer:
        disclaimer = _generate_disclaimer(language)
        sections.append(disclaimer)
    
    return "\n".join(sections)


def _generate_summary(transcript_text: str, language: str = "id") -> str:
    """Generate brief summary from transcript."""
    if not transcript_text:
        return "Video clip"
    
    # Take first 150 characters as summary
    words = transcript_text.split()
    summary_words = []
    char_count = 0
    
    for word in words:
        if char_count + len(word) + 1 > 150:
            break
        summary_words.append(word)
        char_count += len(word) + 1
    
    summary = " ".join(summary_words)
    
    # Add ellipsis if truncated
    if len(summary) < len(transcript_text):
        summary += "..."
    
    return summary


def _format_chapters(timestamps: List[dict]) -> str:
    """Format timestamps as YouTube chapters."""
    if not timestamps:
        return ""
    
    lines = []
    for ts in timestamps:
        time = ts.get("time", "0:00")
        label = ts.get("label", "Chapter")
        lines.append(f"{time} {label}")
    
    return "\n".join(lines)


def _format_credits(
    title: str,
    creator: str,
    url: str,
    language: str = "id"
) -> str:
    """Format credits section."""
    if language == "id":
        lines = ["📺 Kredit:"]
    else:
        lines = ["📺 Credits:"]
    
    if creator:
        lines.append(f"Creator: {creator}")
    
    if title:
        if language == "id":
            lines.append(f"Video Asli: {title}")
        else:
            lines.append(f"Original Video: {title}")
    
    if url:
        lines.append(f"URL: {url}")
    
    return "\n".join(lines)


def _generate_hashtags(transcript_text: str, count: int = 10) -> str:
    """Generate relevant hashtags from transcript."""
    if not transcript_text:
        return ""
    
    # Extract keywords
    stop_words = {
        'yang', 'ini', 'itu', 'dan', 'atau', 'di', 'ke', 'dari', 'untuk',
        'the', 'a', 'an', 'is', 'are', 'was', 'were', 'and', 'or', 'to', 'in',
        'saya', 'kamu', 'kita', 'mereka', 'ini', 'itu', 'ada', 'dengan'
    }
    
    words = transcript_text.lower().split()
    words = [w for w in words if w not in stop_words and len(w) > 3]
    
    # Get unique words
    unique_words = list(set(words))[:count]
    
    # Format as hashtags
    hashtags = [f"#{word}" for word in unique_words]
    
    return " ".join(hashtags)


def _generate_disclaimer(language: str = "id") -> str:
    """Generate fair use disclaimer."""
    if language == "id":
        return """⚖️ Disclaimer:
Video ini dibuat untuk tujuan edukasi dan hiburan di bawah ketentuan fair use. Semua hak cipta milik pemilik aslinya. Jika Anda adalah pemilik konten dan ingin konten ini dihapus, silakan hubungi kami."""
    else:
        return """⚖️ Disclaimer:
This video is created for educational and entertainment purposes under fair use. All copyrights belong to their respective owners. If you are the content owner and want this content removed, please contact us."""


def generate_description_template(
    template_name: str = "default"
) -> str:
    """
    Get pre-defined description template.
    
    Args:
        template_name: Template name ("default", "gaming", "tutorial", "vlog")
    
    Returns:
        Template string with placeholders
    """
    templates = {
        "default": """{summary}

⏱️ Timestamps:
{timestamps}

📺 Credits:
Creator: {creator}
Original Video: {title}
URL: {url}

{hashtags}

⚖️ Disclaimer:
Video ini dibuat untuk tujuan edukasi dan hiburan di bawah ketentuan fair use. Semua hak cipta milik pemilik aslinya.""",
        
        "gaming": """🎮 {title}

{summary}

⏱️ Game Moments:
{timestamps}

🎯 Game: {game_name}
🎮 Platform: {platform}

📺 Credits:
Original Gameplay: {creator}
URL: {url}

{hashtags}

#Gaming #Gameplay #LetsPlay""",
        
        "tutorial": """📚 Tutorial: {title}

{summary}

⏱️ Steps:
{timestamps}

📝 What you'll learn:
• {learning_points}

📺 Credits:
Original Tutorial: {creator}
URL: {url}

{hashtags}

#Tutorial #HowTo #Learn"""
    }
    
    return templates.get(template_name, templates["default"])
