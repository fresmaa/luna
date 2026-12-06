// luna_custom/static/custom-ui.js
// Injects AI Generate button into Luna Studio Caption panel

(function() {
  'use strict';

  let injected = false;

  function injectAIGenerateButton() {
    if (injected) return;
    
    // Wait for Caption panel to exist
    const captionPanel = document.getElementById('panelCaption');
    if (!captionPanel) {
      setTimeout(injectAIGenerateButton, 500);
      return;
    }

    // Find the "Copy Caption + Hashtags" button (direct child of panelCaption)
    const copyButton = captionPanel.querySelector('button[onclick="copyFullPost()"]');
    if (!copyButton) {
      setTimeout(injectAIGenerateButton, 500);
      return;
    }

    // Create AI Generate button
    const aiButton = document.createElement('button');
    aiButton.type = 'button';
    aiButton.id = 'aiGenerateCaptionBtn';
    aiButton.className = 'w-full h-8 rounded-xl bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700 text-xs font-medium text-white flex items-center justify-center gap-1.5 transition cursor-pointer shrink-0';
    aiButton.innerHTML = `
      <i data-lucide="sparkles" class="w-3.5 h-3.5"></i>
      <span>AI Generate Caption</span>
    `;
    
    // Add click handler
    aiButton.onclick = handleAIGenerate;

    // Insert before the "Copy Caption + Hashtags" button
    copyButton.parentNode.insertBefore(aiButton, copyButton);

    // Initialize Lucide icons
    if (window.lucide) {
      lucide.createIcons();
    }

    injected = true;
    console.log('[luna_custom] AI Generate button injected');
  }

  async function handleAIGenerate() {
    const button = document.getElementById('aiGenerateCaptionBtn');
    if (!button) return;

    // Get active clip data
    if (typeof activeClip !== 'function') {
      alert('activeClip function not available');
      return;
    }

    const clip = activeClip();
    if (!clip) {
      alert('No active clip selected');
      return;
    }

    // Get transcript from clip.cues (Luna's subtitle format: [{start, end, text}])
    let transcript = '';
    
    if (clip.cues && Array.isArray(clip.cues) && clip.cues.length > 0) {
      transcript = clip.cues.map(c => c.text || '').filter(Boolean).join(' ');
    }
    else if (clip.transcript) {
      transcript = clip.transcript;
    }
    else if (clip.captions && Array.isArray(clip.captions) && clip.captions.length > 0) {
      transcript = clip.captions.map(c => c.text || c).join(' ');
    }
    else if (window.state && window.state.transcript) {
      if (typeof window.state.transcript === 'string') {
        transcript = window.state.transcript;
      } else if (Array.isArray(window.state.transcript)) {
        transcript = window.state.transcript.map(c => c.text || c).join(' ');
      }
    }

    if (!transcript || transcript.trim().length < 10) {
      alert('No transcript available for this clip. Please ensure the video has been transcribed.');
      return;
    }

    // Show loading state
    const originalHTML = button.innerHTML;
    button.disabled = true;
    button.innerHTML = `
      <i data-lucide="loader-2" class="w-3.5 h-3.5 animate-spin"></i>
      <span>Generating...</span>
    `;
    if (window.lucide) lucide.createIcons();

    try {
      // Get current language setting
      const language = window.state?.clipLanguage || 'id';

      // Call API
      const response = await fetch('/api/custom/generate-caption', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          transcript: transcript,
          clip_title: clip.title || '',
          language: language
        })
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const result = await response.json();

      if (!result.success) {
        throw new Error(result.error || 'Unknown error');
      }

      // Populate fields
      const captionBox = document.getElementById('captionBox');
      const titleInput = document.getElementById('clipTitleInput');
      const tagsInput = document.getElementById('clipTagsInput');

      if (captionBox && result.caption) {
        captionBox.value = result.caption;
        // Trigger input event to update character count and save draft
        captionBox.dispatchEvent(new Event('input', { bubbles: true }));
      }

      if (titleInput && result.title) {
        titleInput.value = result.title;
        titleInput.dispatchEvent(new Event('input', { bubbles: true }));
      }

      if (tagsInput && result.hashtags) {
        tagsInput.value = result.hashtags;
        tagsInput.dispatchEvent(new Event('input', { bubbles: true }));
      }

      // Show success toast
      if (typeof showToast === 'function') {
        showToast('Caption generated successfully!', 'success');
      }

    } catch (error) {
      console.error('[luna_custom] AI Generate error:', error);
      alert('Failed to generate caption: ' + error.message);
    } finally {
      // Restore button state
      button.disabled = false;
      button.innerHTML = originalHTML;
      if (window.lucide) lucide.createIcons();
    }
  }

  // Start injection when DOM is ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', injectAIGenerateButton);
  } else {
    injectAIGenerateButton();
  }

})();
