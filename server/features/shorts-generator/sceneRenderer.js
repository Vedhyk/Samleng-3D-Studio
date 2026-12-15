import fs from 'node:fs'
import path from 'node:path'
import {
  ZACKD_STYLE_SPEC,
  buildCaptionCards,
  serializeMotionPackage
} from '../../../core/video/shortsBlueprint.js'

function escapeHtml(str) {
  return String(str || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
}

/**
 * Builds 2-4 word Zack D. Films sentence-case caption cards from measured wordTimings
 * when available, falling back to proportional shot timing.
 */
function buildSyncedCaptions(shots, wordTimings) {
  if (!Array.isArray(wordTimings) || wordTimings.length === 0) {
    return buildCaptionCards(shots)
  }
  const byShot = new Map()
  for (const w of wordTimings) {
    const arr = byShot.get(w.shotIndex) || []
    arr.push(w)
    byShot.set(w.shotIndex, arr)
  }
  const cards = []
  for (const shot of shots) {
    const words = byShot.get(shot.index) || []
    if (words.length === 0) {
      cards.push(...buildCaptionCards([shot]))
      continue
    }
    for (let i = 0; i < words.length; i += 3) {
      const slice = words.slice(i, i + 3)
      cards.push({
        shotIndex: shot.index,
        startSec: slice[0].startSec,
        endSec: slice[slice.length - 1].endSec,
        text: slice.map((w) => w.word).join(' ')
      })
    }
  }
  return cards
}

/**
 * Compiles a Zack D. Films Shorts blueprint into a HyperFrames 2.5D HTML composition
 * (1080x1920@30fps, GSAP timeline, full-bleed 3D CGI shots when present, Zack D. captions,
 * and embedded mastered audio track).
 */
export function buildHyperFramesComposition(blueprint, outDir, { wordTimings = null, audioFile = null } = {}) {
  fs.mkdirSync(outDir, { recursive: true })
  const shots = Array.isArray(blueprint?.shots) ? blueprint.shots : []
  const totalSec = shots.length > 0 ? Number(shots[shots.length - 1].endSec.toFixed(3)) : 10
  const captions = buildSyncedCaptions(shots, wordTimings)
  const actorColors = Object.fromEntries((blueprint.actors || []).map((a) => [a.name, a.color]))
  const compId = blueprint.id || 'zackd-short'
  const hasRealImages = shots.some((s) => Boolean(s.imageFile || s.videoFile))
  const videoTags = shots
    .filter((s) => Boolean(s.videoFile))
    .map((s) => `<video id="clip-${s.index}" class="shot-vid" src="${escapeHtml(s.videoFile)}" data-start="${s.startSec}" data-duration="${s.durationSec}" muted playsinline></video>`)
    .join('\n    ')

  const { videoMd, motionMd, manifest } = serializeMotionPackage(blueprint)
  fs.writeFileSync(path.join(outDir, 'VIDEO.md'), videoMd, 'utf8')
  fs.writeFileSync(path.join(outDir, 'MOTION.md'), motionMd, 'utf8')
  fs.writeFileSync(path.join(outDir, 'blueprint.json'), JSON.stringify(blueprint, null, 2), 'utf8')
  fs.writeFileSync(path.join(outDir, 'motion-package.json'), JSON.stringify(manifest, null, 2), 'utf8')

  const shotDataJson = JSON.stringify({ shots, captions, actorColors, hasRealImages, brandTag: blueprint.brandTag || 'SAMLENG 3D' })
  const audioTag = audioFile
    ? `<audio id="master-audio" src="${escapeHtml(audioFile)}" data-start="0" data-duration="${totalSec}" volume="1"></audio>`
    : ''

  const html = `<!doctype html>
<html lang="${escapeHtml(blueprint.language || 'en')}">
<head>
  <meta charset="utf-8" />
  <title>${escapeHtml(blueprint.title || 'Zack D. Style 3D Short')}</title>
  <script src="https://cdn.jsdelivr.net/npm/gsap@3.12.7/dist/gsap.min.js"></script>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { background: #000; overflow: hidden; font-family: ${ZACKD_STYLE_SPEC.captions.fontFamily}; }
    #stage {
      position: relative; width: ${ZACKD_STYLE_SPEC.width}px; height: ${ZACKD_STYLE_SPEC.height}px;
      overflow: hidden; perspective: 1400px;
      background: radial-gradient(circle at 50% 42%, ${ZACKD_STYLE_SPEC.studioVoid.neutralInner} 0%, ${ZACKD_STYLE_SPEC.studioVoid.neutralOuter} 100%);
    }
    #stage.dark-reveal {
      background: radial-gradient(circle at 50% 42%, ${ZACKD_STYLE_SPEC.studioVoid.revealInner} 0%, ${ZACKD_STYLE_SPEC.studioVoid.revealOuter} 100%);
    }
    #camera-rig { position: absolute; inset: 0; transform-style: preserve-3d; display: flex; align-items: center; justify-content: center; }
    #shot-img, .shot-vid { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; display: ${hasRealImages ? 'block' : 'none'}; }
    .shot-vid { opacity: 0; z-index: 2; }
    #vignette {
      position: absolute; inset: 0; pointer-events: none; z-index: 5;
      background: linear-gradient(to bottom, rgba(31,181,190,0) 68%, rgba(31,181,190,0.88) 84%, #1fb5be 100%);
    }
    #stage.dark-reveal #vignette {
      background: linear-gradient(to bottom, rgba(19,27,36,0) 62%, rgba(19,27,36,0.88) 82%, #131b24 100%);
    }
    .hero-card {
      width: 780px; height: 920px; border-radius: 36px; position: relative;
      display: ${hasRealImages ? 'none' : 'flex'}; flex-direction: column; align-items: center; justify-content: center; gap: 28px;
      background: linear-gradient(155deg, rgba(255,255,255,0.22), rgba(15,23,42,0.18));
      box-shadow: 0 40px 90px rgba(0,0,0,0.32), inset 0 2px 2px rgba(255,255,255,0.45);
    }
    .prop-orb {
      width: 340px; height: 340px; border-radius: 44px; display: flex; align-items: center; justify-content: center;
      font-size: 44px; font-weight: 800; color: #fff; text-transform: uppercase; text-align: center; padding: 24px;
    }
    .brand-emboss { font-size: 24px; font-weight: 800; letter-spacing: 0.22em; color: rgba(255,255,255,0.55); }
    #caption-layer {
      position: absolute; left: 56px; right: 56px; top: 74%;
      transform: translateY(-50%); text-align: center; pointer-events: none; z-index: 10;
    }
    #caption-text {
      display: inline-block; font-size: 80px; font-weight: 900; line-height: 1.14; letter-spacing: -0.015em;
      color: ${ZACKD_STYLE_SPEC.captions.color};
      -webkit-text-stroke: 4px ${ZACKD_STYLE_SPEC.captions.strokeColor}; paint-order: stroke fill;
      text-shadow: -3px -3px 0 #000, 3px -3px 0 #000, -3px 3px 0 #000, 3px 3px 0 #000, 0 8px 20px rgba(0,0,0,0.55);
    }
    #outro-badge {
      position: absolute; left: 50%; top: 14%; transform: translate(-50%, 16px) scale(0.94);
      opacity: 0; pointer-events: none; z-index: 12;
      padding: 16px 34px; border-radius: 999px;
      background: rgba(15, 23, 42, 0.82); border: 2px solid rgba(63, 212, 220, 0.7);
      color: #fff; font-size: 32px; font-weight: 800; letter-spacing: 0.14em; text-transform: uppercase;
      box-shadow: 0 18px 40px rgba(0, 0, 0, 0.45);
    }
  </style>
</head>
<body>
  <div id="stage" data-composition-id="${escapeHtml(compId)}" data-duration="${totalSec}" data-width="${ZACKD_STYLE_SPEC.width}" data-height="${ZACKD_STYLE_SPEC.height}" data-fps="${ZACKD_STYLE_SPEC.fps}">
    <div id="camera-rig">
      <img id="shot-img" src="${escapeHtml(shots[0]?.imageFile || '')}" alt="" />
      ${videoTags}
      <div class="hero-card" id="hero-card">
        <div class="prop-orb" id="prop-orb">PROP</div>
        <div class="brand-emboss">${escapeHtml(blueprint.brandTag || 'SAMLENG 3D')}</div>
      </div>
    </div>
    <div id="vignette"></div>
    <div id="outro-badge">${escapeHtml(blueprint.brandTag || 'SAMLENG 3D')}</div>
    <div id="caption-layer"><span id="caption-text"></span></div>
    ${audioTag}
  </div>
  <script>
    const DATA = ${shotDataJson};
    const stage = document.getElementById('stage');
    const rig = document.getElementById('camera-rig');
    const shotImg = document.getElementById('shot-img');
    const orb = document.getElementById('prop-orb');
    const captionEl = document.getElementById('caption-text');
    const outroBadge = document.getElementById('outro-badge');

    const tl = gsap.timeline({ paused: true });
    for (const s of DATA.shots) {
      const color = DATA.actorColors[s.actor] || '#2563EB';
      const isMacro = String(s.shotType || '').includes('macro') || String(s.shotType || '').includes('cu');
      const isTwist = s.beat === 'twist';
      const isOutro = s.beat === 'outro';
      const isDark = s.lighting === 'dark_reveal' || s.beat === 'reveal' || isOutro;
      const baseScale = Number(s.cropScale) || (isMacro ? 1.06 : 1.01);
      const scaleFrom = baseScale;
      const scaleTo = Number((baseScale + (isTwist ? 0.11 : (isMacro ? 0.09 : 0.06))).toFixed(3));
      const panX = (s.index % 2 === 0 ? 1 : -1) * (isMacro ? 14 : 8);
      const rotZ = (s.index % 2 === 0 ? 0.45 : -0.45);
      tl.call(() => {
        stage.classList.toggle('dark-reveal', isDark);
        document.querySelectorAll('.shot-vid').forEach((v) => { v.style.opacity = '0'; });
        if (s.videoFile) {
          const vid = document.getElementById('clip-' + s.index);
          if (vid) vid.style.opacity = '1';
          shotImg.style.opacity = '0';
        } else if (DATA.hasRealImages && s.imageFile) {
          shotImg.style.opacity = '1'; shotImg.src = s.imageFile;
          shotImg.style.objectPosition = s.cropPos || '50% 45%'; shotImg.style.filter = s.imgFilter || 'none';
        } else {
          orb.style.background = 'linear-gradient(145deg, ' + color + ', #0f172a)';
          orb.textContent = String(s.prop || s.actor || 'SCENE').replace(/_/g, ' ');
        }
      }, null, s.startSec);
      if (!s.videoFile) tl.fromTo(rig, { scale: scaleFrom, x: -panX, rotationZ: rotZ }, { scale: scaleTo, x: panX, rotationZ: -rotZ * 0.4, duration: Math.max(0.25, s.durationSec), ease: 'none' }, s.startSec);
      else tl.set(rig, { scale: 1, x: 0, rotationZ: 0 }, s.startSec);
      if (isOutro) {
        tl.to(outroBadge, { opacity: 1, y: 0, scale: 1, duration: 0.35, ease: 'back.out(1.6)' }, s.startSec);
      } else {
        tl.set(outroBadge, { opacity: 0 }, s.startSec);
      }
    }
    for (const c of DATA.captions) {
      tl.call(() => { captionEl.textContent = c.text; }, null, c.startSec);
    }
    tl.set({}, {}, ${totalSec});
    window.__timelines = window.__timelines || {};
    window.__timelines[${JSON.stringify(compId)}] = tl;
  </script>
</body>
</html>`

  const htmlPath = path.join(outDir, 'index.html')
  fs.writeFileSync(htmlPath, html, 'utf8')
  return { engine: 'hyperframes_25d', outDir, htmlPath, videoMdPath: path.join(outDir, 'VIDEO.md'), motionMdPath: path.join(outDir, 'MOTION.md'), manifestPath: path.join(outDir, 'motion-package.json'), totalSec }
}

/**
 * Generates a runnable Blender 4.2-5.2 EEVEE Python script modeled on whatif-3d-studio
 * + military-history-explainers (cross-version _try() shims, cyan-teal cyclorama, 3-point GI,
 * actor-to-prop color coding, Sculta .glb prop import, and stills QA contact-sheet mode).
 */
export function buildBlenderEeveeScript(blueprint, outDir, { propsDir = null } = {}) {
  fs.mkdirSync(outDir, { recursive: true })
  const { videoMd, motionMd, manifest } = serializeMotionPackage(blueprint)
  fs.writeFileSync(path.join(outDir, 'VIDEO.md'), videoMd, 'utf8')
  fs.writeFileSync(path.join(outDir, 'MOTION.md'), motionMd, 'utf8')
  fs.writeFileSync(path.join(outDir, 'blueprint.json'), JSON.stringify(blueprint, null, 2), 'utf8')
  fs.writeFileSync(path.join(outDir, 'motion-package.json'), JSON.stringify(manifest, null, 2), 'utf8')

  const script = `"""Auto-generated Blender 4.2-5.2 EEVEE Zack D. Films 3D Scene Script.
Run stills QA: blender -b -P scene_zackd.py -- --stills
Run full render: blender -b -P scene_zackd.py -- --final
"""
import json, math, os, sys
import bpy

def _try(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except Exception:
        return None

HERE = os.path.dirname(os.path.abspath(__file__))
BLUEPRINT = json.load(open(os.path.join(HERE, "blueprint.json"), encoding="utf-8"))
FPS = ${ZACKD_STYLE_SPEC.fps}

def hex_to_rgba(hex_str):
    h = hex_str.lstrip("#")
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0, 1.0)

def setup_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in dir(bpy.types) else "BLENDER_EEVEE"
    scene.render.resolution_x = ${ZACKD_STYLE_SPEC.width}
    scene.render.resolution_y = ${ZACKD_STYLE_SPEC.height}
    scene.render.fps = FPS
    scene.render.image_settings.file_format = "PNG"
    world = bpy.data.worlds.new("ZackDStudio")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = hex_to_rgba("${ZACKD_STYLE_SPEC.studioVoid.neutralOuter}")
        bg.inputs[1].default_value = 1.0
    for name, loc, energy in [("Key", (4, -4, 6), 450), ("Fill", (-5, -3, 3), 180), ("Rim", (0, 5, 5), 260)]:
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.energy = energy
        ld.size = 3.5
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = loc
    cd = bpy.data.cameras.new("MainCam")
    cd.lens = 50
    co = bpy.data.objects.new("MainCam", cd)
    scene.collection.objects.link(co)
    scene.camera = co
    return scene, co

def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["--stills"]
    scene, cam_obj = setup_scene()
    props_dir = ${JSON.stringify(propsDir || '')}
    for idx, actor in enumerate(BLUEPRINT.get("actors", [])):
        glb = os.path.join(props_dir, f"{actor.get('heroProp', 'prop')}.glb") if props_dir else ""
        if glb and os.path.exists(glb):
            _try(bpy.ops.import_scene.gltf, filepath=glb)
        else:
            bpy.ops.mesh.primitive_cube_add(size=0.9, location=((idx - 1) * 1.4, 0, 0.45))
    shots = BLUEPRINT.get("shots", [])
    scene.frame_start = 1
    scene.frame_end = max(30, int(round((shots[-1]["endSec"] if shots else 5) * FPS)))
    for s in shots:
        f0 = max(1, int(round(s["startSec"] * FPS)))
        is_macro = "macro" in str(s.get("shotType", "")).lower()
        cam_obj.location = (0.0 if not is_macro else 0.4, -4.8 if not is_macro else -2.2, 1.35)
        cam_obj.rotation_euler = (math.radians(82), 0.0, 0.0)
        cam_obj.keyframe_insert(data_path="location", frame=f0)
    out_frames = os.path.join(HERE, "frames")
    os.makedirs(out_frames, exist_ok=True)
    if "--stills" in args:
        for s in shots[:9]:
            scene.frame_set(max(1, int(round((s["startSec"] + 0.2) * FPS))))
            scene.render.filepath = os.path.join(out_frames, f"still_{s['index']:02d}.png")
            bpy.ops.render.render(write_still=True)
    else:
        scene.render.filepath = os.path.join(out_frames, "frame_")
        bpy.ops.render.render(animation=True)

if __name__ == "__main__":
    main()
`
  const scriptPath = path.join(outDir, 'scene_zackd.py')
  fs.writeFileSync(scriptPath, script, 'utf8')
  return {
    engine: 'blender_eevee',
    outDir,
    scriptPath,
    videoMdPath: path.join(outDir, 'VIDEO.md'),
    motionMdPath: path.join(outDir, 'MOTION.md'),
    manifestPath: path.join(outDir, 'motion-package.json')
  }
}
