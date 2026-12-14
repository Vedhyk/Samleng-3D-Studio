"""Synthesizes exact 50.0s (2.82 WPS) word-timed narration + BGM + 14 frame-synced foley SFX at -11.5 LUFS."""
import asyncio
import json
import os
import subprocess
import sys
import edge_tts

LINES = [
    (1,  3.2, "If you dig a big hole in your backyard and fill it with water,"),
    (2,  3.3, "you don't get a pool — it turns into a muddy pit and drains straight into the dirt."),
    (3,  4.2, "To stop the soil from collapsing, builders first pack a thick bed of crushed gravel for drainage."),
    (4,  4.8, "Then they weave a criss-cross cage of steel rebar across the entire floor so the shell never cracks."),
    (5,  4.8, "Next, high-pressure concrete locks that steel cage into a rock-solid waterproof basin."),
    (6,  4.7, "Hidden underneath, color-coded intake and return pipes connect directly to an underground filter pump."),
    (7,  5.0, "Because bare concrete still seeps microscopic drops, crews seal the walls with blue glass mosaic tiles."),
    (8,  5.0, "Around the rim, white coping stone, warm cedar decking, and reclining loungers finish the patio."),
    (9,  4.5, "Now fill it with ten thousand gallons of crystal-clear water behind a reinforced cutaway window."),
    (10, 4.0, "Watch the hidden pump pull water through the filter and push it back so it never turns green."),
    (11, 6.5, "Flip on the underwater LEDs at golden hour, and a simple hole in your yard becomes a luxury backyard oasis."),
]

SFX_CUES = [
    (600,   "whoosh.mp3",          0.35),
    (3100,  "error.mp3",           0.35),
    (6700,  "impact-bass-1.mp3",   0.42),
    (9200,  "click.mp3",           0.38),
    (11500, "click.mp3",           0.38),
    (15700, "impact-bass-1.mp3",   0.45),
    (18200, "impact-bass-1.mp3",   0.42),
    (21000, "whoosh-short.mp3",    0.38),
    (25200, "click-soft.mp3",      0.40),
    (28000, "pop.mp3",             0.38),
    (31000, "pop.mp3",             0.38),
    (35200, "whoosh-cinematic.mp3",0.40),
    (38500, "ping.mp3",            0.36),
    (43800, "sparkle.mp3",         0.45),
    (45200, "chime.mp3",           0.45),
]


async def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "tmp/pool_full_50s"
    os.makedirs(out_dir, exist_ok=True)
    concat_f = os.path.join(out_dir, "concat.txt")
    cursor = 0.0
    words_all = []

    with open(concat_f, "w", encoding="utf-8") as cf:
        for idx, tdur, text in LINES:
            raw = os.path.join(out_dir, f"raw_{idx:02d}.mp3")
            clean = os.path.join(out_dir, f"clean_{idx:02d}.wav")
            wav = os.path.join(out_dir, f"line_{idx:02d}.wav")
            comm = edge_tts.Communicate(text, "en-US-AndrewNeural", rate="-6%", boundary="WordBoundary")
            ws = []
            with open(raw, "wb") as f:
                async for ch in comm.stream():
                    if ch["type"] == "audio":
                        f.write(ch["data"])
                    elif ch["type"] == "WordBoundary":
                        ws.append({"word": ch["text"], "start": ch["offset"] / 1e7, "dur": ch["duration"] / 1e7})

            subprocess.run([
                "ffmpeg", "-y", "-i", raw,
                "-af", "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse",
                "-ar", "48000", "-ac", "1", clean
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            rd = float(subprocess.check_output([
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", clean
            ], text=True).strip() or "1.0")

            if rd > tdur:
                tempo = min(1.45, max(1.01, rd / max(0.3, tdur - 0.06)))
                af = f"atempo={tempo:.4f},apad,atrim=0:{tdur:.4f}"
                speech_span = tdur - 0.06
            else:
                af = f"apad,atrim=0:{tdur:.4f}"
                speech_span = rd

            subprocess.run([
                "ffmpeg", "-y", "-i", clean, "-af", af,
                "-ar", "48000", "-ac", "1", wav
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            cf.write(f"file '{os.path.abspath(wav)}'\n")

            if ws:
                raw_span = max(0.2, ws[-1]["start"] + ws[-1]["dur"] - ws[0]["start"])
                o0 = ws[0]["start"]
                sc = speech_span / raw_span
                for w in ws:
                    s0 = cursor + max(0.0, (w["start"] - o0) * sc)
                    e0 = min(cursor + tdur, s0 + max(0.06, w["dur"] * sc))
                    words_all.append({"shotIndex": idx, "word": w["word"], "startSec": round(s0, 3), "endSec": round(e0, 3)})
            cursor += tdur

    vo = os.path.join(out_dir, "vo.mp3")
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_f,
        "-c:a", "libmp3lame", "-b:a", "192k", vo
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    json.dump({"totalSec": round(cursor, 3), "wordTimings": words_all}, open(os.path.join(out_dir, "timings.json"), "w"), indent=2)

    sfx_dir = "promo-video/assets-library/sfx"
    inputs = ["-i", vo, "-stream_loop", "-1", "-i", f"{sfx_dir}/bgm-upbeat-nocopyright.mp3"]
    filters = [
        "[0:a]volume=1.0[vo]",
        "[1:a]atrim=0:50,asetpts=PTS-STARTPTS,volume=0.13,afade=t=out:st=48.5:d=1.5[bgm]"
    ]
    labels = ["[vo]", "[bgm]"]
    idx_in = 2
    for ms, fname, vol in SFX_CUES:
        fp = os.path.join(sfx_dir, fname)
        if not os.path.exists(fp):
            continue
        inputs.extend(["-i", fp])
        lbl = f"[s{idx_in}]"
        filters.append(f"[{idx_in}:a]volume={vol},adelay={ms}|{ms}{lbl}")
        labels.append(lbl)
        idx_in += 1

    filters.append(f"{''.join(labels)}amix=inputs={len(labels)}:duration=first:dropout_transition=0:normalize=0,loudnorm=I=-11.5:TP=-1.0:LRA=2.5[out]")
    master = os.path.join(out_dir, "master_mix.mp3")
    subprocess.run([
        "ffmpeg", "-y", *inputs, "-filter_complex", ";".join(filters),
        "-map", "[out]", "-t", "50.0", "-c:a", "libmp3lame", "-b:a", "192k", master
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"AUDIO_50S_OK total={cursor:.2f}s words={len(words_all)} sfx={idx_in-2}")


if __name__ == "__main__":
    asyncio.run(main())
