"""
Auto title generation for YouTube clips.

Generates SEO-friendly, engaging titles from video transcripts.
"""

import re
from typing import Optional


def generate_title(
    transcript_text: str,
    max_length: int = 60,
    style: str = "engaging"
) -> str:
    """
    Generate YouTube-optimized title from transcript.
    
    Args:
        transcript_text: Full transcript text from the clip
        max_length: Maximum title length (default 60 chars for YouTube)
        style: Title style - "engaging", "question", "listicle", "howto"
    
    Returns:
        Generated title string
    
    Examples:
        >>> generate_title("Hari ini saya akanrahasia sukses yang jarang orang tahu...")
        "Rahasia Sukses yang Jarang Orang Tahu!"
    """
    if not transcript_text:
        return "Video Clip"
    
    # Clean transcript
    text = _clean_transcript(transcript_text)
    
    if style == "question":
        title = _extract_question_title(text, max_length)
    elif style == "listicle":
        title = _extract_listicle_title(text, max_length)
    elif style == "howto":
        title = _extract_howto_title(text, max_length)
    else:  # engaging
        title = _extract_engaging_title(text, max_length)
    
    # Ensure max length
    if len(title) > max_length:
        title = title[:max_length-3] + "..."
    
    return title


def _clean_transcript(text: str) -> str:
    """Remove filler words, normalize whitespace."""
    # Remove common filler words (Indonesian & English)
    fillers = [
        r'\b(um|uh|like|you know|jadi|kayak|gitu|kan|nih|sih)\b',
        r'\s+',
    ]
    cleaned = text
    for pattern in fillers:
        cleaned = re.sub(pattern, ' ', cleaned, flags=re.IGNORECASE)
    
    return cleaned.strip()


def _extract_engaging_title(text: str, max_length: int) -> str:
    """Extract engaging, clickable title."""
    # Look for strong hooks in first 100 chars
    first_sentence = text[:150].split('.')[0]
    
    # Extract key phrases
    key_phrases = _extract_key_phrases(first_sentence)
    
    if key_phrases:
        title = key_phrases[0]
        # Add emoji or exclamation for engagement
        if not any(c in title for c in ['!', '?', '😱', '🔥', '💡']):
            title += "!"
    else:
        # Fallback: first 3-5 words
        words = text.split()[:5]
        title = ' '.join(words)
    
    # Capitalize first letter
    title = title[0].upper() + title[1:] if title else "Video Clip"
    
    return title


def _extract_question_title(text: str, max_length: int) -> str:
    """Extract question-based title."""
    # Find question marks
    sentences = re.split(r'[.!?]', text)
    
    for sentence in sentences:
        if '?' in sentence or any(word in sentence.lower() for word in ['apa', 'kenapa', 'bagaimana', 'what', 'why', 'how']):
            question = sentence.strip()
            if 10 < len(question) < max_length:
                return question
    
    # Fallback: convert statement to question
    first_sentence = text.split('.')[0]
    return f"Kenapa {first_sentence.lower()}?"


def _extract_listicle_title(text: str, max_length: int) -> str:
    """Extract listicle-style title."""
    # Look for numbers
    numbers = re.findall(r'\b(\d+)\b', text[:100])
    
    if numbers:
        num = numbers[0]
        # Find what the list is about
        key_phrases = _extract_key_phrases(text)
        if key_phrases:
            return f"{num} {key_phrases[0]}"
    
    # Fallback
    return _extract_engaging_title(text, max_length)


def _extract_howto_title(text: str, max_length: int) -> str:
    """Extract how-to style title."""
    # Look for instructional keywords
    howto_keywords = ['cara', 'tutorial', 'guide', 'step', 'langkah', 'how to']
    
    text_lower = text.lower()
    for keyword in howto_keywords:
        if keyword in text_lower:
            # Extract context around keyword
            idx = text_lower.find(keyword)
            start = max(0, idx - 20)
            end = min(len(text), idx + 50)
            snippet = text[start:end]
            
            # Clean up
            snippet = snippet.split('.')[0]
            if len(snippet) < max_length:
                return snippet
    
    # Fallback: add "Cara" prefix
    engaging = _extract_engaging_title(text, max_length - 10)
    return f"Cara {engaging.lower()}"


def _extract_key_phrases(text: str) -> list:
    """Extract key phrases from text."""
    # Remove common words
    stop_words = {
        'yang', 'ini', 'itu', 'dan', 'atau', 'yang', 'di', 'ke', 'dari',
        'the', 'a', 'an', 'is', 'are', 'was', 'were', 'and', 'or', 'to'
    }
    
    words = re.findall(r'\b\w+\b', text.lower())
    words = [w for w in words if w not in stop_words and len(w) > 3]
    
    # Find most common meaningful words
    from collections import Counter
    word_freq = Counter(words)
    
    # Return top phrases (2-3 words)
    phrases = []
    if len(words) >= 2:
        for i in range(len(words) - 1):
            phrase = f"{words[i]} {words[i+1]}"
            if word_freq[words[i]] > 1 or word_freq[words[i+1]] > 1:
                phrases.append(phrase)
    
    return phrases[:3]


def generate_title_variations(
    transcript_text: str,
    count: int = 3
) -> list:
    """
    Generate multiple title variations.
    
    Args:
        transcript_text: Transcript text
        count: Number of variations (default 3)
    
    Returns:
        List of title strings
    """
    styles = ["engaging", "question", "listicle", "howto"]
    titles = []
    
    for style in styles[:count]:
        title = generate_title(transcript_text, style=style)
        titles.append(title)
    
    return titles
