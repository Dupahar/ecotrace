"""Mix a sound-effects track for the preview MP4 from OpenMotion's bundled SFX, synced to the recorded tap/click times.
Usage: python mix.py <workdir> <ffmpeg>  -> <workdir>/mix.wav
"""
import json
import subprocess
import sys
from pathlib import Path

W, FF = Path(sys.argv[1]), sys.argv[2]
SFX = Path.home() / "AppData/Local/Programs/openmotion/resources/sfx"
info = json.load(open(W / "sfx.json"))
starts, t = [], 0.0
for _, d in info["scenes"]:
    starts.append(t); t += d
total = info["total"]
S = lambda i, x: round(starts[i - 1] + x, 3)   # scene-relative -> absolute seconds (scenes 1-based)

ev = []   # (file, at, volume, trim_seconds or None)
for kind, at in info["events"]:
    ev.append(("click-ui-tiny.mp3", at - 0.02, 1.8, None) if kind == "tap" else ("mixkit-select-click-1109.wav", at - 0.02, 1.4, None))
for i in range(2, len(starts) + 1):
    if i != 3:
        ev.append(("mixkit-fast-small-sweep-transition-166.wav", starts[i - 1] - 0.08, 0.22, None))
ev += [
    ("ElevenLabs_Fast_clean_digital_data_blips,_high_tech_UI_counter_sound,_muted_and_professional.mp3", S(1, 0.3), 0.35, None),
    ("rise-smooth.mp3", starts[2] - 1.6, 0.35, 1.7),
    ("mixkit-magic-sparkle-whoosh-2350.mp3", S(3, 0.3), 0.3, None),
    ("mixkit-keyboard-typing-1386.wav", S(4, 4.6), 0.5, 1.6),
    ("mixkit-interface-hint-notification-911.mp3", S(7, 5.0), 0.4, None),
    ("mixkit-keyboard-typing-1386.wav", S(10, 3.1), 0.5, 0.45),
    ("mixkit-confirmation-tone-2867.mp3", S(10, 6.7), 0.4, None),
    ("mixkit-keyboard-typing-1386.wav", S(11, 3.5), 0.5, 1.3),
    ("mixkit-positive-notification-951.mp3", S(11, 6.0), 0.45, None),
    ("mixkit-keyboard-typing-1386.wav", S(12, 4.2), 0.5, 1.0),
    ("mixkit-keyboard-typing-1386.wav", S(12, 5.9), 0.5, 0.4),
    ("mixkit-achievement-completed-2068.mp3", S(15, 1.8), 0.3, None),
]
args, chains = [FF, "-y", "-v", "error"], []
for i, (f, at, vol, trim) in enumerate(ev):
    args += ["-i", str(SFX / f)]
    tr = f"atrim=0:{trim},afade=t=out:st={max(trim - 0.15, 0)}:d=0.15," if trim else ""
    chains.append(f"[{i}:a]{tr}aformat=sample_rates=48000:channel_layouts=stereo,volume={vol},adelay={int(max(at, 0) * 1000)}:all=1[a{i}]")
mix = "".join(f"[a{i}]" for i in range(len(ev)))
fc = ";".join(chains) + f";{mix}amix=inputs={len(ev)}:normalize=0:dropout_transition=0,alimiter=limit=0.9,apad,atrim=0:{total}[out]"
args += ["-filter_complex", fc, "-map", "[out]", "-ar", "48000", str(W / "mix.wav")]
subprocess.run(args, check=True)
print(len(ev), "sound events mixed over", total, "s")
