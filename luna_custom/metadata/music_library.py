"""
Background music library management.

Manages royalty-free music library for video clips.
"""

import os
import random
from typing import List, Optional


class MusicLibrary:
    """Manages background music library for copyright-safe videos."""
    
    def __init__(self, library_path: str):
        """
        Initialize music library.
        
        Args:
            library_path: Path to music library directory
        """
        self.library_path = library_path
        self.moods = ["upbeat", "calm", "dramatic", "funny", "cinematic"]
        self._ensure_library_exists()
    
    def _ensure_library_exists(self):
        """Ensure library directory structure exists."""
        if not os.path.exists(self.library_path):
            os.makedirs(self.library_path, exist_ok=True)
        
        # Create mood subdirectories
        for mood in self.moods:
            mood_path = os.path.join(self.library_path, mood)
            if not os.path.exists(mood_path):
                os.makedirs(mood_path, exist_ok=True)
    
    def list_tracks(self, mood: Optional[str] = None) -> List[str]:
        """
        List available music tracks.
        
        Args:
            mood: Filter by mood (optional)
        
        Returns:
            List of track file paths
        """
        tracks = []
        
        if mood:
            # List tracks in specific mood folder
            mood_path = os.path.join(self.library_path, mood)
            if os.path.exists(mood_path):
                for file in os.listdir(mood_path):
                    if file.lower().endswith(('.mp3', '.wav', '.ogg', '.m4a')):
                        tracks.append(os.path.join(mood_path, file))
        else:
            # List all tracks across all moods
            for mood_name in self.moods:
                mood_path = os.path.join(self.library_path, mood_name)
                if os.path.exists(mood_path):
                    for file in os.listdir(mood_path):
                        if file.lower().endswith(('.mp3', '.wav', '.ogg', '.m4a')):
                            tracks.append(os.path.join(mood_path, file))
        
        return sorted(tracks)
    
    def get_random_track(self, mood: Optional[str] = None) -> Optional[str]:
        """
        Get a random track from the library.
        
        Args:
            mood: Filter by mood (optional)
        
        Returns:
            Random track file path or None if no tracks available
        """
        tracks = self.list_tracks(mood)
        if tracks:
            return random.choice(tracks)
        return None
    
    def detect_mood_from_content(self, content_type: str) -> str:
        """
        Detect appropriate mood based on content type.
        
        Args:
            content_type: Type of content (e.g., "gaming", "tutorial", "vlog")
        
        Returns:
            Recommended mood
        """
        mood_mapping = {
            "gaming": "upbeat",
            "tutorial": "calm",
            "vlog": "upbeat",
            "documentary": "cinematic",
            "comedy": "funny",
            "drama": "dramatic",
            "news": "cinematic",
            "music": "upbeat",
            "sports": "upbeat",
            "education": "calm"
        }
        
        return mood_mapping.get(content_type.lower(), "upbeat")
    
    def add_track(self, track_path: str, mood: str) -> bool:
        """
        Add a track to the library.
        
        Args:
            track_path: Path to the audio file
            mood: Mood category for the track
        
        Returns:
            True if successful, False otherwise
        """
        if mood not in self.moods:
            print(f"[music_library] Invalid mood: {mood}", flush=True)
            return False
        
        if not os.path.exists(track_path):
            print(f"[music_library] Track not found: {track_path}", flush=True)
            return False
        
        # Copy track to library
        import shutil
        mood_path = os.path.join(self.library_path, mood)
        dest_path = os.path.join(mood_path, os.path.basename(track_path))
        
        try:
            shutil.copy2(track_path, dest_path)
            print(f"[music_library] Added: {os.path.basename(track_path)} to {mood}", flush=True)
            return True
        except Exception as e:
            print(f"[music_library] Error adding track: {e}", flush=True)
            return False
    
    def remove_track(self, track_path: str) -> bool:
        """
        Remove a track from the library.
        
        Args:
            track_path: Path to the track file
        
        Returns:
            True if successful, False otherwise
        """
        if not os.path.exists(track_path):
            print(f"[music_library] Track not found: {track_path}", flush=True)
            return False
        
        try:
            os.remove(track_path)
            print(f"[music_library] Removed: {os.path.basename(track_path)}", flush=True)
            return True
        except Exception as e:
            print(f"[music_library] Error removing track: {e}", flush=True)
            return False
    
    def get_library_stats(self) -> dict:
        """
        Get library statistics.
        
        Returns:
            Dictionary with library stats
        """
        stats = {
            "total_tracks": 0,
            "moods": {}
        }
        
        for mood in self.moods:
            tracks = self.list_tracks(mood)
            stats["moods"][mood] = len(tracks)
            stats["total_tracks"] += len(tracks)
        
        return stats


def create_sample_music_library(library_path: str):
    """
    Create a sample music library with placeholder information.
    
    Note: This doesn't create actual audio files, just the directory structure
    and a README with instructions on where to find royalty-free music.
    
    Args:
        library_path: Path to create the library
    """
    library = MusicLibrary(library_path)
    
    # Create README with instructions
    readme_path = os.path.join(library_path, "README.md")
    readme_content = """# Background Music Library

This directory contains royalty-free background music for video clips.

## Directory Structure

- `upbeat/` - Energetic, positive music (gaming, vlogs, sports)
- `calm/` - Relaxing, peaceful music (tutorials, education, meditation)
- `dramatic/` - Intense, emotional music (drama, documentaries, trailers)
- `funny/` - Comedic, lighthearted music (comedy, pranks, fun moments)
- `cinematic/` - Epic, orchestral music (cinematic, news, documentaries)

## Where to Find Royalty-Free Music

### Free Sources:
1. **YouTube Audio Library** - https://studio.youtube.com/channel/UC/audio-library
   - Free to use on YouTube
   - No attribution required for most tracks

2. **Free Music Archive** - https://freemusicarchive.org/
   - Creative Commons licensed music
   - Check individual track licenses

3. **Incompetech** - https://incompetech.com/music/
   - Kevin MacLeod's music library
   - Attribution required

4. **Pixabay Music** - https://pixabay.com/music/
   - Free for commercial use
   - No attribution required

### Paid Sources (Higher Quality):
1. **Epidemic Sound** - https://www.epidemicsound.com/
2. **Artlist** - https://artlist.io/
3. **AudioJungle** - https://audiojungle.net/

## How to Add Music

1. Download royalty-free music (MP3, WAV, OGG, or M4A format)
2. Place files in the appropriate mood folder
3. Use the Luna UI to select background music for your clips

## File Naming Convention

Use descriptive names:
- `upbeat_energy_01.mp3`
- `calm_piano_meditation.wav`
- `dramatic_orchestral_build.ogg`

## Tips

- Keep tracks under 3 minutes for best performance
- Use MP3 format for smaller file sizes
- Ensure tracks are properly tagged with metadata
- Test audio levels before adding to videos
"""
    
    with open(readme_path, 'w', encoding='utf-8') as f:
        f.write(readme_content)
    
    print(f"[music_library] Created sample library at: {library_path}", flush=True)
    print(f"[music_library] See README.md for instructions on adding music", flush=True)
