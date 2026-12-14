# Blender 5.3.1 PBR & QA Reference (`samleng-3d-shorts`)

## 1. Local Toolchain & Reusable Files

- **Blender binary:** `/opt/homebrew/bin/blender` (Blender 5.3.1 ARM64 Metal)
- **Python venv:** `.venv/bin/python` (`edge_tts`, `faster_whisper`, `mlx`)
- **Shared PBR library:** [scripts/shorts_3d/pool_materials.py](../../../../scripts/shorts_3d/pool_materials.py)
- **Reference 50s scene:** [scripts/shorts_3d/pool_full_50s.py](../../../../scripts/shorts_3d/pool_full_50s.py)
- **Reference 50s audio builder:** [scripts/shorts_3d/build_full_50s_audio.py](../../../../scripts/shorts_3d/build_full_50s_audio.py)
- **MP4 + `.ass` caption finisher:** [scripts/shorts_3d/finish_3d_short.mjs](../../../../scripts/shorts_3d/finish_3d_short.mjs)
- **Foley SFX & BGM bank:** `promo-video/assets-library/sfx/`

## 2. Proven CC0 Poly Haven Asset IDs (`tmp/pbr_assets/`)

Fetch via `https://api.polyhaven.com/files/<asset_id>` (`1k` JPG/EXR):
- **Sky HDRI:** `kloofendal_48d_partly_cloudy_puresky` -> `sky.exr`
- **Lawn Grass:** `leafy_grass` (multiply-tinted `#4ADE80` at `0.42` for lush emerald lawn)
- **Topsoil / Clay:** `brown_mud_02`
- **Architectural Concrete / Bedrock / Coping:** `concrete_wall_008`
- **Cedar Deck / Fence:** `wood_planks_grey` (multiply-tinted `#E6A972` / `#C68B59`)
- **Pool / Wet Mosaic Tile:** `blue_floor_tiles_01` (`coat = 0.75`, `roughness = 0.16`)

## 3. Common Pitfalls & Guardrails

1. **Double-Offset Animated Parts:** Always pass `location=False, rotation=False, scale=True` to `bpy.ops.object.transform_apply(...)`.
2. **FFmpeg `silenceremove` Truncation:** Never use `stop_periods=1` (it cuts mid-sentence pauses). Always use edge-only trimming:
   `silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse`
3. **Audio Stream Indexing:** Track `idx_in` explicitly when building FFmpeg `filter_complex` with `-stream_loop -1 -i bgm` (do not divide `len(inputs) / 2`).
4. **Render Speed Budget (Apple M5, 16 GB):** `1080x1920`, `20` EEVEE Next raytraced samples across **4 parallel Blender workers** renders `1,500` frames (`50s`) in ~13 minutes; `300` frames (`10s`) in ~2.5 minutes.
5. **Visual QA Gate:** Never declare a render done without inspecting both the pre-render `3x2` stills sheet and the post-encode `4x4` final MP4 contact sheet, plus running `verifyRenderedShort()`.
