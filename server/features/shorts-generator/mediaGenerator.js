import { spawn } from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'

const GEMINI_IMAGE_MODEL = 'gemini-2.5-flash-image'

async function callGeminiImage({ parts, apiKey, aspectRatio = '9:16', fetchImpl = fetch }) {
  const url = `https://generativelanguage.googleapis.com/v1beta/models/${GEMINI_IMAGE_MODEL}:generateContent`
  const res = await fetchImpl(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'x-goog-api-key': apiKey },
    body: JSON.stringify({
      contents: [{ parts }],
      generationConfig: {
        responseModalities: ['IMAGE', 'TEXT'],
        imageConfig: { aspectRatio }
      }
    }),
    signal: AbortSignal.timeout(60000)
  })
  if (!res.ok) {
    const errText = await res.text().catch(() => '')
    throw new Error(`Gemini image API ${res.status}: ${errText.slice(0, 220)}`)
  }
  const json = await res.json()
  const respParts = json?.candidates?.[0]?.content?.parts || []
  const img = respParts.find((p) => p?.inlineData?.data)
  if (!img?.inlineData?.data) {
    throw new Error('Gemini image API returned no image payload.')
  }
  return Buffer.from(img.inlineData.data, 'base64')
}

/**
 * Generates a 1-image Zack D. Films 3D Character & Prop Style-Lock Reference Sheet.
 * Reused across every shot so character faces, shirts, and studio lighting stay consistent.
 */
export async function generateStyleLockSheet({ blueprint, outDir, apiKey, force = false }) {
  fs.mkdirSync(outDir, { recursive: true })
  const sheetPath = path.join(outDir, 'style_lock_sheet.png')
  if (!force && fs.existsSync(sheetPath)) return sheetPath

  const castDesc = (blueprint.actors || [])
    .map((a) => `${a.name} wearing ${a.shirt || a.color} with matching ${a.heroProp}`)
    .join('; ')

  const prompt = [
    'Stylized semi-realistic 3D CGI character and prop reference sheet in the exact visual style of Zack D. Films Blender EEVEE explainer animations.',
    'Minimalist radial-gradient cyan-teal studio void background (#3fd4dc center to #1fb5be edges), soft 3-point global illumination, clean ambient occlusion, smooth matte-plastic PBR shading, expressive stylized teen/adult 3D characters.',
    `Cast & color-coded props: ${castDesc}.`,
    `Hero metal lockbox embossed with "${blueprint.brandTag || 'SAMLENG 3D'}" on the lid, plus glossy metallic padlocks matching each actor color.`,
    'Clean 3D studio render, crisp lighting, NO captions, NO watermarks, NO UI chrome.'
  ].join(' ')

  const buf = await callGeminiImage({ parts: [{ text: prompt }], apiKey, aspectRatio: '9:16' })
  fs.writeFileSync(sheetPath, buf)
  return sheetPath
}

/**
 * Generates 9:16 stylized 3D CGI keyframes for every shot in parallel batches,
 * anchored to the style-lock reference sheet for character & lighting consistency.
 */
export async function generateShotKeyframes({
  blueprint,
  outDir,
  styleSheetPath,
  apiKey,
  concurrency = 4,
  force = false
}) {
  const shotsDir = path.join(outDir, 'shots')
  fs.mkdirSync(shotsDir, { recursive: true })
  const refB64 = styleSheetPath && fs.existsSync(styleSheetPath)
    ? fs.readFileSync(styleSheetPath).toString('base64')
    : null

  const shots = blueprint.shots || []
  const results = new Array(shots.length)
  let cursor = 0

  async function worker() {
    while (cursor < shots.length) {
      const idx = cursor++
      const shot = shots[idx]
      const fileName = `shot_${String(shot.index).padStart(2, '0')}.png`
      const fullPath = path.join(shotsDir, fileName)
      if (!force && fs.existsSync(fullPath)) {
        results[idx] = `shots/${fileName}`
        continue
      }

      const isDark = shot.lighting === 'dark_reveal' || shot.beat === 'reveal'
      const bgStyle = isDark
        ? 'Dark moody blue-grey studio void (#243447 center to #131b24 edges), dramatic cool rim light and subtle glowing green screen accent.'
        : 'Bright minimalist radial-gradient cyan-teal studio void (#3fd4dc center to #1fb5be edges), even softbox 3-point GI, clean beige wood school desks only where needed, zero wall clutter.'

      const prompt = [
        'Match the exact 3D CGI Blender EEVEE character designs, proportions, matte-plastic PBR shaders, and clean studio look from the reference image.',
        `Vertical 9:16 frame. Camera framing: ${shot.shotType} (${shot.camera}).`,
        `Background & lighting: ${bgStyle}`,
        `Scene action: ${shot.visualPrompt || shot.narration}`,
        'Keep primary action centered in the middle vertical band (y=20% to 70%) so bottom 25% stays clean for subtitles.',
        'STRICT: NO text overlays, NO captions, NO speech bubbles, NO watermarks, NO UI.'
      ].join(' ')

      const parts = []
      if (refB64) parts.push({ inlineData: { mimeType: 'image/png', data: refB64 } })
      parts.push({ text: prompt })

      let lastErr = null
      for (let attempt = 0; attempt < 3; attempt++) {
        try {
          const buf = await callGeminiImage({ parts, apiKey, aspectRatio: '9:16' })
          fs.writeFileSync(fullPath, buf)
          results[idx] = `shots/${fileName}`
          lastErr = null
          break
        } catch (err) {
          lastErr = err
          await new Promise((r) => setTimeout(r, 1500 * (attempt + 1)))
        }
      }
      if (lastErr) throw lastErr
    }
  }

  await Promise.all(Array.from({ length: Math.min(concurrency, shots.length) }, () => worker()))
  return results
}

/**
 * Synthesizes per-shot voiceover via .venv edge_tts with real word boundaries,
 * trims leading/trailing silence per shot for Zack D. Films 0-silence momentum,
 * and returns gapless voice.mp3 + measured shotTimings + wordTimings.
 */
export async function synthesizeBlueprintVoice({ blueprint, outDir, pythonPath }) {
  fs.mkdirSync(outDir, { recursive: true })
  const voiceDir = path.join(outDir, 'voice')
  fs.mkdirSync(voiceDir, { recursive: true })
  const inputJson = path.join(voiceDir, 'shots_in.json')
  const outputJson = path.join(voiceDir, 'timings.json')
  const voiceName = blueprint.language === 'km' ? 'km-KH-PisethNeural' : 'en-US-AndrewNeural'
  const rate = blueprint.language === 'km' ? '+0%' : '-14%'

  fs.writeFileSync(inputJson, JSON.stringify({
    voice: voiceName,
    rate,
    shots: (blueprint.shots || []).map((s) => ({
      index: s.index,
      text: s.narration,
      targetDurationSec: Number(s.targetDurationSec) || null
    }))
  }), 'utf8')

  const pyScript = `
import asyncio, json, os, subprocess, sys
import edge_tts

cfg = json.load(open(sys.argv[1], encoding="utf-8"))
out_dir = sys.argv[2]
out_json = sys.argv[3]

async def synth_one(idx, text, target_dur=None):
    raw_mp3 = os.path.join(out_dir, f"raw_{idx:02d}.mp3")
    trim_wav = os.path.join(out_dir, f"shot_{idx:02d}.wav")
    comm = edge_tts.Communicate(text, cfg["voice"], rate=cfg["rate"], boundary="WordBoundary")
    words = []
    with open(raw_mp3, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                words.append({
                    "word": chunk["text"],
                    "start": chunk["offset"] / 1e7,
                    "dur": chunk["duration"] / 1e7
                })
    # Trim ONLY leading and trailing silence safely (never mid-sentence)
    clean_wav = os.path.join(out_dir, f"clean_{idx:02d}.wav")
    subprocess.run([
        "ffmpeg", "-y", "-i", raw_mp3,
        "-af", "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse",
        "-ar", "48000", "-ac", "1", clean_wav
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    raw_dur = float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", clean_wav
    ], text=True).strip() or "1.0")

    if target_dur and target_dur > 0.25:
        if raw_dur > target_dur:
            # Gentle atempo speedup so speech fits inside exact reference timestamp window
            tempo = min(1.55, max(1.01, raw_dur / max(0.2, target_dur - 0.04)))
            af = f"atempo={tempo:.4f},apad,atrim=0:{target_dur:.4f}"
        else:
            # Pad natural trailing breath to hit exact target_dur (0.00s drift!)
            af = f"apad,atrim=0:{target_dur:.4f}"
    else:
        af = "apad=pad_dur=0.28"

    subprocess.run([
        "ffmpeg", "-y", "-i", clean_wav, "-af", af,
        "-ar", "48000", "-ac", "1", trim_wav
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    dur = float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", trim_wav
    ], text=True).strip() or "1.0")
    speech_dur = min(dur, raw_dur if not (target_dur and raw_dur > target_dur) else target_dur - 0.04)
    return idx, trim_wav, dur, speech_dur, words

async def main():
    results = []
    for s in cfg["shots"]:
        results.append(await synth_one(s["index"], s["text"], s.get("targetDurationSec")))
    concat_txt = os.path.join(out_dir, "concat.txt")
    cursor = 0.0
    shot_timings = []
    word_timings = []
    with open(concat_txt, "w", encoding="utf-8") as cf:
        for idx, wav, dur, speech_dur, words in results:
            cf.write(f"file '{wav}'\\n")
            start = round(cursor, 3)
            end = round(cursor + dur, 3)
            shot_timings.append({"index": idx, "startSec": start, "endSec": end, "durationSec": round(dur, 3)})
            if words:
                raw_span = max(0.2, words[-1]["start"] + words[-1]["dur"] - words[0]["start"])
                offset0 = words[0]["start"]
                scale = speech_dur / raw_span
                for w in words:
                    ws = start + max(0.0, (w["start"] - offset0) * scale)
                    we = min(end, ws + max(0.06, w["dur"] * scale))
                    word_timings.append({"shotIndex": idx, "word": w["word"], "startSec": round(ws, 3), "endSec": round(we, 3)})
            cursor += dur
    voice_mp3 = os.path.join(out_dir, "..", "voice.mp3")
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_txt,
        "-c:a", "libmp3lame", "-b:a", "192k", voice_mp3
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    json.dump({"totalSec": round(cursor, 3), "shotTimings": shot_timings, "wordTimings": word_timings}, open(out_json, "w", encoding="utf-8"), indent=2)

asyncio.run(main())
`
  const scriptFile = path.join(voiceDir, 'synth_voice.py')
  fs.writeFileSync(scriptFile, pyScript, 'utf8')

  await new Promise((resolve, reject) => {
    const child = spawn(pythonPath, [scriptFile, inputJson, voiceDir, outputJson], {
      cwd: outDir,
      stdio: ['ignore', 'pipe', 'pipe']
    })
    let stderr = ''
    child.stderr.on('data', (d) => { stderr += d.toString() })
    child.on('error', reject)
    child.on('close', (code) => {
      if (code === 0) resolve()
      else reject(new Error(`Voice synthesis failed (${code}): ${stderr.slice(-400)}`))
    })
  })

  return {
    voiceMp3: path.join(outDir, 'voice.mp3'),
    ...JSON.parse(fs.readFileSync(outputJson, 'utf8'))
  }
}
