# Custom Modifications to Luna Core

## Overview
This document tracks all modifications made to Luna core files.
Use this guide when syncing with upstream updates to avoid conflicts.

## Philosophy
- **Minimal core modification**: Only 3-5 lines changed in core files
- **Append-only**: All changes at the end of files, never in the middle
- **Isolated features**: All custom code in `luna_custom/` directory
- **Safe sync**: Upstream updates can be pulled without conflicts (99% of cases)

---

## Modified Files

### 1. luna/app.py
**Location:** End of file (last 10 lines)
**Modification:** Added custom router registration
**Lines Added:** 4
**Conflict Risk:** LOW

```python
# Load custom extensions (copyright safety, branding, metadata)
try:
    from luna_custom import register_custom_routes
    register_custom_routes(app)
except ImportError:
    pass  # Custom module not installed
```

**How to Re-apply After Upstream Sync:**
1. Open `luna/app.py`
2. Go to the last 10 lines
3. Add the code block above before the final line
4. Save and test with `python -m luna`
5. Look for "[luna_custom] Copyright safety features loaded" in console

---

### 2. luna/templates/index.html
**Location:** After download buttons section (~line 234)
**Modification:** Added "Prepare for YouTube" button
**Lines Added:** 3
**Conflict Risk:** MEDIUM

```html
<button id="prepare-for-youtube-btn" class="btn-primary hidden">
  Prepare for YouTube
</button>
```

**How to Re-apply After Upstream Sync:**
1. Open `luna/templates/index.html`
2. Search for download buttons section
3. Add the button HTML
4. Test in browser

---

### 3. requirements.txt (root)
**Location:** End of file
**Modification:** Added comment for custom dependencies
**Lines Added:** 2
**Conflict Risk:** LOW

```txt
# Custom extensions: see luna_custom/requirements.txt
```

**How to Re-apply After Upstream Sync:**
1. Open `requirements.txt`
2. Add comment at the end
3. Optional: install custom deps with `pip install -r luna_custom/requirements.txt`

---

## Sync Workflow

```bash
# 1. Backup current state
git checkout custom/copyright-safety
git add .
git commit -m "Backup before upstream sync"

# 2. Fetch upstream
git fetch upstream

# 3. Merge upstream/main into custom branch
git merge upstream/main

# 4. If conflict in app.py:
#    - Open file
#    - Look for conflict markers (<<<<<<< HEAD)
#    - Keep both: upstream code + custom import
#    - Save and `git add luna/app.py`

# 5. Test
python -m luna

# 6. Commit merge
git commit -m "Sync with upstream vX.X.X"
git push origin custom/copyright-safety
```

---

## Conflict Prevention Rules

### DO:
- Keep all custom code in `luna_custom/` directory
- Modify core files only at the end (append, don't insert)
- Document every core modification here
- Sync upstream weekly
- Test after every sync
- Use try/except for custom imports (graceful degradation)

### DON'T:
- Modify Luna functions/classes
- Insert code in the middle of core files
- Delete or rename core files
- Wait >2 weeks between syncs
- Add custom dependencies to root requirements.txt
- Change core API signatures

---

## Testing After Sync

```bash
# 1. Check custom module loads
python -m luna
# Look for: "[luna_custom] Copyright safety features loaded"

# 2. Test API endpoint
curl -X POST http://localhost:8000/api/custom/prepare-for-youtube \
  -H "Content-Type: application/json" \
  -d '{"clip_id": "test"}'

# 3. Test core Luna features still work
# - Download video
# - Generate AI clips
# - Open in Studio
```

---

## Rollback Plan

If custom features break after upstream sync:

```bash
# Option 1: Reset to last working state
git checkout custom/copyright-safety
git reset --hard HEAD~1

# Option 2: Restore from backup
tar -xzf luna_custom_backup_YYYYMMDD.tar.gz

# Option 3: Disable custom module temporarily
# Comment out the import in luna/app.py
python -m luna  # Luna works without custom features
```

---

## Version History

### v1.0.0 (2026-12-06)
- Initial custom module structure
- Audio transform (pitch shift, background music, normalization)
- Visual transform (zoom, color grade, mirror, border)
- Watermark overlay
- API routes for copyright safety workflow
- Minimal core modifications (4 lines in app.py)
