"""
Metadata generation for YouTube uploads.

Auto-generates SEO-friendly titles, descriptions, and thumbnails
from video clips and transcripts.
"""

from .title_generator import generate_title, generate_title_variations
from .description_builder import generate_description, generate_description_template
from .thumbnail_generator import generate_thumbnail, generate_thumbnail_grid
from .music_library import MusicLibrary, create_sample_music_library

__all__ = [
    "generate_title",
    "generate_title_variations",
    "generate_description",
    "generate_description_template",
    "generate_thumbnail",
    "generate_thumbnail_grid",
    "MusicLibrary",
    "create_sample_music_library"
]
