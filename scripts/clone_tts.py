#!/usr/bin/env python3
"""Local voice-design / voice-clone TTS with emotion instruct (Qwen3-TTS GGUF).

Free, offline, no API key. Engine: qwentts.cpp (MIT) running Qwen3-TTS
(Apache-2.0) GGUF weights on CPU. Two modes:

  design  1.7B VoiceDesign: describe the voice + emotion in natural
          language, no reference audio needed. This is the default
          "sweet girl" route and clones nobody in particular.
  clone   0.6B/1.7B Base: zero-shot clone from a reference WAV (+ its
          transcript). Only clone voices you own or have consent for.
          Never clone a commercial TTS preset voice from its output.

Fish-Audio-style tags in the text ([更甜一点、带点撒娇], [warm],
<whisper>...</whisper>) are translated into the emotion instruct and
stripped from the spoken text.

Setup (once): build qwentts.cpp CPU and put GGUFs in its models/ dir;
see SKILL.md. Paths default to ~/workspace/qwentts.cpp, override with
QWENTTS_HOME.

Usage:
    clone_tts.py "要说的话" --out voice.mp3 [--mode design|clone]
                 [--instruct "年轻甜美女声，撒娇语气"]
                 [--ref-wav ref.wav --ref-text "参考音频的文字"]
                 [--seed 42]
"""
import argparse
import os
import re
import subprocess
import sys
import tempfile

HOME = os.environ.get("QWENTTS_HOME",
                      os.path.expanduser("~/workspace/qwentts.cpp"))
BIN = os.path.join(HOME, "build", "qwen-tts")
MODELS = {
    "design": "qwen-talker-1.7b-voicedesign-Q4_K_M.gguf",
    "clone": "qwen-talker-0.6b-base-Q4_K_M.gguf",
}
CODEC = "qwen-tokenizer-12hz-Q4_K_M.gguf"
# Locked 2026-12-30 (user picked "A 版"): sweeter, younger, human-like.
DEFAULT_INSTRUCT = ("二十岁左右年轻女孩的清甜女声，像真人日常聊天一样自然说话："
                    "语速适中、有快有慢，句间有自然的呼吸和停顿，语调有起伏、"
                    "带一点笑意和撒娇，不要播音腔、不要匀速念稿，尾音轻轻拖一点")
DEFAULT_SEED = 7

TAG_RE = re.compile(r"\[([^\]]{1,80})\]")
WHISPER_RE = re.compile(r"<whisper>(.*?)</whisper>", re.I | re.S)


def parse_tags(text: str):
    """Return (spoken_text, extra_instruct_fragments)."""
    extra = []
    m = WHISPER_RE.search(text)
    if m:
        extra.append("结尾放轻声音，像耳语一样亲近")
        text = WHISPER_RE.sub(r"\1", text)
    for tag in TAG_RE.findall(text):
        if tag.strip().lower() not in ("warm", "gentle", "plain"):
            extra.append(tag.strip())
    text = TAG_RE.sub("", text)
    text = re.sub(r"[*_`#>]+", "", text)
    return re.sub(r"\s+", " ", text).strip(), extra


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("text")
    ap.add_argument("--out", required=True)
    ap.add_argument("--mode", default="design", choices=sorted(MODELS))
    ap.add_argument("--instruct", default=DEFAULT_INSTRUCT)
    ap.add_argument("--ref-wav")
    ap.add_argument("--ref-text")
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED)
    ap.add_argument("--lang", default="Chinese")
    args = ap.parse_args()

    model = os.path.join(HOME, "models", MODELS[args.mode])
    codec = os.path.join(HOME, "models", CODEC)
    for p in (BIN, model, codec):
        if not os.path.exists(p):
            print(f"error: missing {p} (see SKILL.md setup)", file=sys.stderr)
            return 2
    if args.mode == "clone" and not args.ref_wav:
        print("error: clone mode needs --ref-wav (a voice you may clone)",
              file=sys.stderr)
        return 2

    spoken, extra = parse_tags(args.text)
    if not spoken:
        print("error: nothing left to say after cleaning tags", file=sys.stderr)
        return 2
    instruct = args.instruct + ("；" + "；".join(extra) if extra else "")

    cmd = [BIN, "--model", model, "--codec", codec,
           "--lang", args.lang, "--seed", str(args.seed)]
    if args.mode == "design":
        cmd += ["--instruct", instruct]
    else:
        cmd += ["--ref-wav", args.ref_wav]

    with tempfile.TemporaryDirectory() as td:
        if args.mode == "clone" and args.ref_text:
            ref_txt = os.path.join(td, "ref.txt")  # CLI takes a file path
            with open(ref_txt, "w", encoding="utf-8") as f:
                f.write(args.ref_text)
            cmd += ["--ref-text", ref_txt]
        wav = os.path.join(td, "out.wav")
        cmd += ["-o", wav]
        proc = subprocess.run(cmd, input=spoken.encode(),
                              capture_output=True, timeout=1800)
        if proc.returncode != 0 or not os.path.exists(wav):
            print(proc.stderr.decode(errors="replace")[-2000:],
                  file=sys.stderr)
            return 1
        if args.out.endswith(".mp3"):
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", wav,
                            "-codec:a", "libmp3lame", "-q:a", "4", args.out],
                           check=True)
        else:
            os.replace(wav, args.out)
    print(f"ok mode={args.mode} instruct={instruct!r} chars={len(spoken)} "
          f"out={args.out} bytes={os.path.getsize(args.out)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
