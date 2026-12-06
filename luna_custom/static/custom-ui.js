// luna_custom/static/custom-ui.js
// All custom UI injected via DOM manipulation - zero changes to luna/ core files

(function() {
  'use strict';

  // ==========================================
  // AI CAPTION GENERATION
  // ==========================================

  let injected = false;

  function injectAIGenerateButton() {
    if (injected) return;
    
    const captionPanel = document.getElementById('panelCaption');
    if (!captionPanel) {
      setTimeout(injectAIGenerateButton, 500);
      return;
    }

    const copyButton = captionPanel.querySelector('button[onclick="copyFullPost()"]');
    if (!copyButton) {
      setTimeout(injectAIGenerateButton, 500);
      return;
    }

    if (document.getElementById('aiGenerateCaptionBtn')) {
      injected = true;
      return;
    }

    const aiButton = document.createElement('button');
    aiButton.type = 'button';
    aiButton.id = 'aiGenerateCaptionBtn';
    aiButton.className = 'w-full h-8 rounded-xl bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700 text-xs font-medium text-white flex items-center justify-center gap-1.5 transition cursor-pointer shrink-0';
    aiButton.innerHTML = `
      <i data-lucide="sparkles" class="w-3.5 h-3.5"></i>
      <span>AI Generate Caption</span>
    `;
    aiButton.onclick = handleAIGenerate;
    copyButton.parentNode.insertBefore(aiButton, copyButton);

    if (window.lucide) lucide.createIcons();
    injected = true;
    console.log('[luna_custom] AI Generate button injected');
  }

  async function handleAIGenerate() {
    const button = document.getElementById('aiGenerateCaptionBtn');
    if (!button) return;

    if (typeof activeClip !== 'function') {
      alert('activeClip function not available');
      return;
    }

    const clip = activeClip();
    if (!clip) {
      alert('No active clip selected');
      return;
    }

    let transcript = '';
    if (clip.cues && Array.isArray(clip.cues) && clip.cues.length > 0) {
      transcript = clip.cues.map(c => c.text || '').filter(Boolean).join(' ');
    } else if (clip.transcript) {
      transcript = clip.transcript;
    } else if (clip.captions && Array.isArray(clip.captions) && clip.captions.length > 0) {
      transcript = clip.captions.map(c => c.text || c).join(' ');
    } else if (window.state && window.state.transcript) {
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

    const sourceUrl = window.__projectSourceUrl || '';

    const originalHTML = button.innerHTML;
    button.disabled = true;
    button.innerHTML = `
      <i data-lucide="loader-2" class="w-3.5 h-3.5 animate-spin"></i>
      <span>Generating...</span>
    `;
    if (window.lucide) lucide.createIcons();

    try {
      const language = window.state?.clipLanguage || 'id';

      const response = await fetch('/api/custom/generate-caption', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          transcript: transcript,
          clip_title: clip.title || '',
          language: language,
          source_url: sourceUrl
        })
      });

      if (!response.ok) throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      const result = await response.json();
      if (!result.success) throw new Error(result.error || 'Unknown error');

      const captionBox = document.getElementById('captionBox');
      const titleInput = document.getElementById('clipTitleInput');
      const tagsInput = document.getElementById('clipTagsInput');

      if (captionBox && result.caption) {
        let finalCaption = result.caption;
        const attributionLine = sourceUrl 
          ? `\n\nTonton episode lengkapnya di channel resmi:\n👉 ${sourceUrl}`
          : `\n\nTonton episode lengkapnya di channel resmi:\n👉 [Link Video Asli]`;
        finalCaption += attributionLine;
        captionBox.value = finalCaption;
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

      if (result.source_url) {
        clip.copyright = { source_url: result.source_url, timestamp: new Date().toISOString() };
      }

      if (typeof showToast === 'function') {
        showToast('Caption generated successfully!', 'success');
      }
    } catch (error) {
      console.error('[luna_custom] AI Generate error:', error);
      alert('Failed to generate caption: ' + error.message);
    } finally {
      button.disabled = false;
      button.innerHTML = originalHTML;
      if (window.lucide) lucide.createIcons();
    }
  }

  // Patch project load to capture source URL
  function patchProjectLoad() {
    const origFetch = window.fetch;
    window.fetch = function(url, options) {
      const result = origFetch.apply(this, arguments);
      if (typeof url === 'string' && url.match(/\/api\/studio\/[^/]+$/) && !options) {
        result.then(res => res.clone().json()).then(data => {
          if (data && data.source_url) {
            window.__projectSourceUrl = data.source_url;
          }
        }).catch(() => {});
      }
      return result;
    };
  }

  // ==========================================
  // WATERMARK FEATURE - FULL DOM INJECTION
  // ==========================================

  const WM_DEFAULTS = {
    logoData: null,
    logoSize: 20,
    logoOpacity: 80,
    logoPos: 'bottom-right',
    text: '',
    textSize: 24,
    textOpacity: 80,
    textColor: '#ffffff',
    textPos: 'bottom-right',
  };

  function getWmState() {
    const clip = (typeof activeClip === 'function') ? activeClip() : null;
    if (clip && clip.watermark) return { ...WM_DEFAULTS, ...clip.watermark };
    return { ...WM_DEFAULTS };
  }

  function setWmState(partial) {
    const clip = (typeof activeClip === 'function') ? activeClip() : null;
    if (!clip) return;
    if (!clip.watermark) clip.watermark = {};
    Object.assign(clip.watermark, partial);
  }

  function injectWatermarkTab() {
    const tabContainer = document.getElementById('aiRightTabs');
    if (!tabContainer) {
      setTimeout(injectWatermarkTab, 500);
      return;
    }
    if (document.querySelector('[data-tab="watermark"]')) return;

    const wmTab = document.createElement('button');
    wmTab.type = 'button';
    wmTab.className = 'flat-chip right-tab';
    wmTab.dataset.tab = 'watermark';
    wmTab.innerHTML = `
      <span class="check-dot"><i data-lucide="check" class="w-2.5 h-2.5"></i></span>
      <span>Watermark</span>
    `;
    wmTab.onclick = function() { window.switchRightTab('watermark'); };
    tabContainer.appendChild(wmTab);
    console.log('[luna_custom] Watermark tab injected');
  }

  function injectWatermarkPanel() {
    const panelCaption = document.getElementById('panelCaption');
    if (!panelCaption) {
      setTimeout(injectWatermarkPanel, 500);
      return;
    }
    if (document.getElementById('panelWatermark')) return;

    const panel = document.createElement('div');
    panel.id = 'panelWatermark';
    panel.className = 'hidden flex-1 min-h-0 flex flex-col gap-3 overflow-y-auto panel-scroll pr-1';
    panel.innerHTML = `
      <div class="space-y-1.5 shrink-0">
        <div class="flex items-center justify-between px-1">
          <span class="text-xs font-medium text-neutral-300">Logo Watermark</span>
          <button type="button" onclick="clearLogoWatermark()" class="text-[11px] text-neutral-500 hover:text-white transition cursor-pointer">Clear</button>
        </div>
        <div class="bg-[#101010] border border-white/[0.07] rounded-xl p-2.5 flex flex-col gap-2">
          <div id="logoPreviewWrap" class="hidden w-full aspect-video bg-black/40 rounded-lg flex items-center justify-center overflow-hidden">
            <img id="logoPreviewImg" class="max-w-full max-h-full object-contain" />
          </div>
          <label class="w-full h-8 rounded-xl bg-[#1b1b1b] hover:bg-[#242424] border border-white/[0.07] text-xs font-medium text-neutral-200 flex items-center justify-center gap-1.5 transition cursor-pointer shrink-0">
            <i data-lucide="image" class="w-3.5 h-3.5"></i>
            <span id="logoUploadLabel">Upload Logo (PNG)</span>
            <input type="file" id="logoFileInput" accept="image/png,image/jpeg,image/webp" class="hidden" onchange="handleLogoUpload(event)" />
          </label>
        </div>
      </div>

      <div class="space-y-1.5 shrink-0">
        <div class="flex items-center justify-between px-1">
          <span class="text-xs font-medium text-neutral-300">Logo Size</span>
          <span id="logoSizeValue" class="text-[10.5px] text-neutral-500 tabular-nums">20%</span>
        </div>
        <input id="logoSizeSlider" type="range" min="5" max="50" value="20" oninput="updateLogoSize(this.value)"
          class="w-full accent-purple-500" />
      </div>

      <div class="space-y-1.5 shrink-0">
        <div class="flex items-center justify-between px-1">
          <span class="text-xs font-medium text-neutral-300">Logo Opacity</span>
          <span id="logoOpacityValue" class="text-[10.5px] text-neutral-500 tabular-nums">80%</span>
        </div>
        <input id="logoOpacitySlider" type="range" min="10" max="100" value="80" oninput="updateLogoOpacity(this.value)"
          class="w-full accent-purple-500" />
      </div>

      <div class="space-y-1.5 shrink-0">
        <span class="text-xs font-medium text-neutral-300 block px-1">Logo Position</span>
        <div class="grid grid-cols-3 gap-1">
          <button type="button" class="logo-pos-btn flat-chip" data-pos="top-left" onclick="setLogoPosition('top-left')">TL</button>
          <button type="button" class="logo-pos-btn flat-chip" data-pos="top-center" onclick="setLogoPosition('top-center')">TC</button>
          <button type="button" class="logo-pos-btn flat-chip" data-pos="top-right" onclick="setLogoPosition('top-right')">TR</button>
          <button type="button" class="logo-pos-btn flat-chip" data-pos="middle-left" onclick="setLogoPosition('middle-left')">ML</button>
          <button type="button" class="logo-pos-btn flat-chip" data-pos="middle-center" onclick="setLogoPosition('middle-center')">MC</button>
          <button type="button" class="logo-pos-btn flat-chip" data-pos="middle-right" onclick="setLogoPosition('middle-right')">MR</button>
          <button type="button" class="logo-pos-btn flat-chip" data-pos="bottom-left" onclick="setLogoPosition('bottom-left')">BL</button>
          <button type="button" class="logo-pos-btn flat-chip" data-pos="bottom-center" onclick="setLogoPosition('bottom-center')">BC</button>
          <button type="button" class="logo-pos-btn flat-chip is-active" data-pos="bottom-right" onclick="setLogoPosition('bottom-right')">BR</button>
        </div>
      </div>

      <div class="space-y-1.5 shrink-0">
        <div class="flex items-center justify-between px-1">
          <span class="text-xs font-medium text-neutral-300">Text Watermark</span>
          <button type="button" onclick="clearTextWatermark()" class="text-[11px] text-neutral-500 hover:text-white transition cursor-pointer">Clear</button>
        </div>
        <input id="watermarkTextInput" type="text" oninput="updateTextWatermark(this.value)"
          class="w-full bg-[#101010] border border-white/[0.07] rounded-xl px-2.5 py-2 text-xs text-neutral-200 placeholder-neutral-500 focus:outline-none focus:border-white/[0.18]"
          placeholder="e.g. @yourchannel" />
      </div>

      <div class="space-y-1.5 shrink-0">
        <div class="flex items-center justify-between px-1">
          <span class="text-xs font-medium text-neutral-300">Text Size</span>
          <span id="textSizeValue" class="text-[10.5px] text-neutral-500 tabular-nums">24px</span>
        </div>
        <input id="textSizeSlider" type="range" min="12" max="72" value="24" oninput="updateTextSize(this.value)"
          class="w-full accent-purple-500" />
      </div>

      <div class="space-y-1.5 shrink-0">
        <div class="flex items-center justify-between px-1">
          <span class="text-xs font-medium text-neutral-300">Text Opacity</span>
          <span id="textOpacityValue" class="text-[10.5px] text-neutral-500 tabular-nums">80%</span>
        </div>
        <input id="textOpacitySlider" type="range" min="10" max="100" value="80" oninput="updateTextOpacity(this.value)"
          class="w-full accent-purple-500" />
      </div>

      <div class="space-y-1.5 shrink-0">
        <div class="flex items-center justify-between px-1">
          <span class="text-xs font-medium text-neutral-300">Text Color</span>
        </div>
        <div class="flex items-center gap-2">
          <input id="textColorInput" type="color" value="#ffffff" oninput="updateTextColor(this.value)"
            class="w-8 h-8 rounded-lg border border-white/[0.07] bg-transparent cursor-pointer" />
          <span id="textColorHex" class="text-xs text-neutral-400 font-mono">#ffffff</span>
        </div>
      </div>

      <div class="space-y-1.5 shrink-0">
        <span class="text-xs font-medium text-neutral-300 block px-1">Text Position</span>
        <div class="grid grid-cols-3 gap-1">
          <button type="button" class="text-pos-btn flat-chip" data-pos="top-left" onclick="setTextPosition('top-left')">TL</button>
          <button type="button" class="text-pos-btn flat-chip" data-pos="top-center" onclick="setTextPosition('top-center')">TC</button>
          <button type="button" class="text-pos-btn flat-chip" data-pos="top-right" onclick="setTextPosition('top-right')">TR</button>
          <button type="button" class="text-pos-btn flat-chip" data-pos="middle-left" onclick="setTextPosition('middle-left')">ML</button>
          <button type="button" class="text-pos-btn flat-chip" data-pos="middle-center" onclick="setTextPosition('middle-center')">MC</button>
          <button type="button" class="text-pos-btn flat-chip" data-pos="middle-right" onclick="setTextPosition('middle-right')">MR</button>
          <button type="button" class="text-pos-btn flat-chip" data-pos="bottom-left" onclick="setTextPosition('bottom-left')">BL</button>
          <button type="button" class="text-pos-btn flat-chip" data-pos="bottom-center" onclick="setTextPosition('bottom-center')">BC</button>
          <button type="button" class="text-pos-btn flat-chip is-active" data-pos="bottom-right" onclick="setTextPosition('bottom-right')">BR</button>
        </div>
      </div>
    `;
    panelCaption.parentNode.insertBefore(panel, panelCaption.nextSibling);
    console.log('[luna_custom] Watermark panel injected');
  }

  function injectWatermarkOverlays() {
    const frameBox = document.getElementById('mediaFrameBox');
    if (!frameBox) {
      setTimeout(injectWatermarkOverlays, 500);
      return;
    }
    if (document.getElementById('wmLogoOverlay')) return;

    const logoOverlay = document.createElement('div');
    logoOverlay.id = 'wmLogoOverlay';
    logoOverlay.className = 'hidden absolute z-[5] pointer-events-none';
    logoOverlay.innerHTML = '<img id="wmLogoImg" class="w-full h-full object-contain" />';

    const textOverlay = document.createElement('div');
    textOverlay.id = 'wmTextOverlay';
    textOverlay.className = 'hidden absolute z-[5] pointer-events-none font-bold whitespace-nowrap';
    textOverlay.style.textShadow = '1px 1px 3px rgba(0,0,0,0.8)';

    frameBox.appendChild(logoOverlay);
    frameBox.appendChild(textOverlay);
    console.log('[luna_custom] Watermark overlays injected');
  }

  // --- Watermark handlers ---

  function handleLogoUpload(event) {
    const file = event.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = function(e) {
      const dataUrl = e.target.result;
      setWmState({ logoData: dataUrl });
      const previewWrap = document.getElementById('logoPreviewWrap');
      const previewImg = document.getElementById('logoPreviewImg');
      const label = document.getElementById('logoUploadLabel');
      if (previewWrap) previewWrap.classList.remove('hidden');
      if (previewImg) previewImg.src = dataUrl;
      if (label) label.textContent = file.name;
      updateWmPreview();
    };
    reader.readAsDataURL(file);
  }
  window.handleLogoUpload = handleLogoUpload;

  function clearLogoWatermark() {
    setWmState({ logoData: null });
    const previewWrap = document.getElementById('logoPreviewWrap');
    const previewImg = document.getElementById('logoPreviewImg');
    const label = document.getElementById('logoUploadLabel');
    const fileInput = document.getElementById('logoFileInput');
    if (previewWrap) previewWrap.classList.add('hidden');
    if (previewImg) previewImg.src = '';
    if (label) label.textContent = 'Upload Logo (PNG)';
    if (fileInput) fileInput.value = '';
    updateWmPreview();
  }
  window.clearLogoWatermark = clearLogoWatermark;

  function updateLogoSize(val) {
    setWmState({ logoSize: parseInt(val) });
    const label = document.getElementById('logoSizeValue');
    if (label) label.textContent = val + '%';
    updateWmPreview();
  }
  window.updateLogoSize = updateLogoSize;

  function updateLogoOpacity(val) {
    setWmState({ logoOpacity: parseInt(val) });
    const label = document.getElementById('logoOpacityValue');
    if (label) label.textContent = val + '%';
    updateWmPreview();
  }
  window.updateLogoOpacity = updateLogoOpacity;

  function setLogoPosition(pos) {
    setWmState({ logoPos: pos });
    document.querySelectorAll('.logo-pos-btn').forEach(b => {
      b.classList.toggle('is-active', b.dataset.pos === pos);
    });
    updateWmPreview();
  }
  window.setLogoPosition = setLogoPosition;

  function updateTextWatermark(val) {
    setWmState({ text: val });
    updateWmPreview();
  }
  window.updateTextWatermark = updateTextWatermark;

  function clearTextWatermark() {
    setWmState({ text: '' });
    const input = document.getElementById('watermarkTextInput');
    if (input) input.value = '';
    updateWmPreview();
  }
  window.clearTextWatermark = clearTextWatermark;

  function updateTextSize(val) {
    setWmState({ textSize: parseInt(val) });
    const label = document.getElementById('textSizeValue');
    if (label) label.textContent = val + 'px';
    updateWmPreview();
  }
  window.updateTextSize = updateTextSize;

  function updateTextOpacity(val) {
    setWmState({ textOpacity: parseInt(val) });
    const label = document.getElementById('textOpacityValue');
    if (label) label.textContent = val + '%';
    updateWmPreview();
  }
  window.updateTextOpacity = updateTextOpacity;

  function updateTextColor(val) {
    setWmState({ textColor: val });
    const label = document.getElementById('textColorHex');
    if (label) label.textContent = val;
    updateWmPreview();
  }
  window.updateTextColor = updateTextColor;

  function setTextPosition(pos) {
    setWmState({ textPos: pos });
    document.querySelectorAll('.text-pos-btn').forEach(b => {
      b.classList.toggle('is-active', b.dataset.pos === pos);
    });
    updateWmPreview();
  }
  window.setTextPosition = setTextPosition;

  // --- Preview ---

  function posToStyle(pos, marginPct) {
    const m = marginPct + '%';
    const style = { top: 'auto', bottom: 'auto', left: 'auto', right: 'auto', transform: 'none' };
    if (pos.includes('top')) style.top = m;
    else if (pos.includes('bottom')) style.bottom = m;
    else { style.top = '50%'; style.transform = 'translateY(-50%)'; }
    if (pos.includes('left')) style.left = m;
    else if (pos.includes('right')) style.right = m;
    else { style.left = '50%'; style.transform += ' translateX(-50%)'; }
    return style;
  }

  function applyStyle(el, style) {
    Object.keys(style).forEach(k => { el.style[k] = style[k]; });
  }

  function updateWmPreview() {
    const s = getWmState();
    const frameBox = document.getElementById('mediaFrameBox');
    const logoOverlay = document.getElementById('wmLogoOverlay');
    const logoImg = document.getElementById('wmLogoImg');
    const textOverlay = document.getElementById('wmTextOverlay');

    if (!frameBox) return;
    const fw = frameBox.offsetWidth || 400;
    const fh = frameBox.offsetHeight || 600;
    const marginPct = 2;

    if (logoOverlay && logoImg) {
      if (s.logoData) {
        logoOverlay.classList.remove('hidden');
        logoImg.src = s.logoData;
        const sizePct = s.logoSize;
        const maxDim = Math.min(fw, fh) * (sizePct / 100);
        logoOverlay.style.width = maxDim + 'px';
        logoOverlay.style.height = 'auto';
        logoOverlay.style.opacity = s.logoOpacity / 100;
        logoOverlay.style.maxWidth = 'none';
        logoOverlay.style.maxHeight = 'none';
        applyStyle(logoOverlay, posToStyle(s.logoPos, marginPct));
      } else {
        logoOverlay.classList.add('hidden');
      }
    }

    if (textOverlay) {
      if (s.text) {
        textOverlay.classList.remove('hidden');
        textOverlay.textContent = s.text;
        textOverlay.style.fontSize = s.textSize + 'px';
        textOverlay.style.color = s.textColor;
        textOverlay.style.opacity = s.textOpacity / 100;
        applyStyle(textOverlay, posToStyle(s.textPos, marginPct));
      } else {
        textOverlay.classList.add('hidden');
      }
    }
  }

  // --- Export integration ---

  function getWmExportData() {
    const s = getWmState();
    return {
      watermark: {
        logoData: s.logoData,
        logoSize: s.logoSize,
        logoOpacity: s.logoOpacity,
        logoPos: s.logoPos,
        text: s.text,
        textSize: s.textSize,
        textOpacity: s.textOpacity,
        textColor: s.textColor,
        textPos: s.textPos,
      }
    };
  }

  function patchBuildClipExportBody() {
    if (typeof window.buildClipExportBody !== 'function') {
      setTimeout(patchBuildClipExportBody, 500);
      return;
    }
    const orig = window.buildClipExportBody;
    window.buildClipExportBody = function(clip) {
      const body = orig(clip);
      const wm = getWmExportData();
      if (wm.watermark.logoData || wm.watermark.text) {
        body.watermark = wm.watermark;
      }
      return body;
    };
    console.log('[luna_custom] buildClipExportBody patched for watermark');
  }

  function patchExportFunctions() {
    if (typeof window.downloadClip !== 'function' || typeof window.exportToWorkspace !== 'function') {
      setTimeout(patchExportFunctions, 500);
      return;
    }

    const origDownload = window.downloadClip;
    const origExport = window.exportToWorkspace;

    window.downloadClip = async function() {
      const result = await origDownload.apply(this, arguments);
      await applyWatermarkToExport();
      return result;
    };

    window.exportToWorkspace = async function() {
      const result = await origExport.apply(this, arguments);
      await applyWatermarkToExport();
      return result;
    };

    console.log('[luna_custom] Export functions patched for watermark');
  }

  async function applyWatermarkToExport() {
    const wm = getWmExportData();
    if (!wm.watermark.logoData && !wm.watermark.text) {
      return;
    }

    try {
      const clip = (typeof activeClip === 'function') ? activeClip() : null;
      if (!clip) return;

      const projectId = window.PROJECT_ID || document.body?.dataset?.projectId;
      if (!projectId) return;

      const exportPath = clip.lastExportPath;
      if (!exportPath) return;

      const response = await fetch('/api/custom/apply-watermark', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          video_path: exportPath,
          watermark: wm.watermark
        })
      });

      if (!response.ok) {
        console.error('[luna_custom] Watermark apply failed:', response.statusText);
        return;
      }

      const result = await response.json();
      if (result.success) {
        console.log('[luna_custom] Watermark applied successfully');
        if (typeof showToast === 'function') {
          showToast('Watermark applied!', 'success');
        }
      } else {
        console.error('[luna_custom] Watermark apply error:', result.error);
      }
    } catch (error) {
      console.error('[luna_custom] Watermark apply error:', error);
    }
  }

  function patchSwitchRightTab() {
    if (typeof window.switchRightTab !== 'function') {
      setTimeout(patchSwitchRightTab, 500);
      return;
    }
    const orig = window.switchRightTab;
    window.switchRightTab = function(tab) {
      orig(tab);
      const wmPanel = document.getElementById('panelWatermark');
      if (wmPanel) wmPanel.classList.toggle('hidden', tab !== 'watermark');
      if (tab === 'watermark') updateWmPreview();
    };
    console.log('[luna_custom] switchRightTab patched for watermark');
  }

  // ==========================================
  // INITIALIZATION
  // ==========================================

  patchProjectLoad();

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function() {
      injectAIGenerateButton();
      injectWatermarkTab();
      injectWatermarkPanel();
      injectWatermarkOverlays();
    });
  } else {
    injectAIGenerateButton();
    injectWatermarkTab();
    injectWatermarkPanel();
    injectWatermarkOverlays();
  }

  patchSwitchRightTab();
  patchBuildClipExportBody();
  patchExportFunctions();

})();
