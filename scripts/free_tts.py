#!/usr/bin/env python3
"""Free Chinese TTS voice notes via Microsoft Edge neural voices (edge-tts).

No API key, no account. This wraps the same read-aloud endpoint the Edge
browser uses; it is an unofficial route, so it can be rate-limited or break
without notice. Personal use only; do not resell the audio or bulk-scrape.

Usage:
    free_tts.py "要说的话" --out voice.mp3 [--voice xiaoxiao|xiaoyi]
                [--style sweet|gentle|warm|plain] [--rate +5%] [--pitch +8Hz]

Fish-Audio-style tone tags ([warm], [更甜一点...]) and <whisper>...</whisper>
wrappers are stripped before synthesis, so old prompts can be reused as-is.
Long text is split on sentence boundaries and concatenated into one MP3.
"""
import argparse
import asyncio
import os
import re
import ssl
import sys

VOICES = {
    "xiaoxiao": "zh-CN-XiaoxiaoNeural",  # warm, natural female (default)
    "xiaoyi": "zh-CN-XiaoyiNeural",      # younger, brighter female
    "xiaobei": "zh-CN-liaoning-XiaobeiNeural",
    "xiaoni": "zh-CN-shaanxi-XiaoniNeural",
    "yunxi": "zh-CN-YunxiNeural",        # young male
    "yunyang": "zh-CN-YunyangNeural",    # news male
}

# Edge voices have no emotion-tag control; style is approximated with
# pitch/rate offsets only. It will not match Fish Audio's acted delivery.
STYLES = {
    "sweet": {"rate": "+5%", "pitch": "+12Hz"},
    "gentle": {"rate": "-5%", "pitch": "+4Hz"},
    "warm": {"rate": "+0%", "pitch": "+4Hz"},
    "plain": {"rate": "+0%", "pitch": "+0Hz"},
}

TAG_RE = re.compile(r"\[[^\]]{1,60}\]")          # [warm] [更甜一点、带点撒娇]
WHISPER_RE = re.compile(r"</?whisper>", re.I)    # <whisper>...</whisper>


def clean(text: str) -> str:
    text = WHISPER_RE.sub("", TAG_RE.sub("", text))
    text = re.sub(r"[*_`#>]+", "", text)         # markdown symbols
    return re.sub(r"\s+", " ", text).strip()


def chunks(text: str, limit: int = 280):
    parts = re.split(r"(?<=[。！？!?；;…])", text)
    out, cur = [], ""
    for p in parts:
        if len(cur) + len(p) > limit and cur:
            out.append(cur)
            cur = p
        else:
            cur += p
    if cur.strip():
        out.append(cur)
    return out or [text]


def patch_ssl() -> None:
    """edge-tts pins certifi and ignores SSL_CERT_FILE; behind a TLS-
    intercepting egress proxy that fails verification. Point it at the
    system CA bundle when one is configured."""
    ca = os.environ.get("SSL_CERT_FILE")
    if not (ca and os.path.exists(ca)):
        return
    import edge_tts.communicate as communicate
    import edge_tts.network as network
    import edge_tts.voices as voices

    ctx = ssl.create_default_context(cafile=ca)
    network.SSL_CTX = voices.SSL_CTX = communicate.SSL_CTX = ctx


async def synth(text: str, voice: str, rate: str, pitch: str, out: str) -> None:
    import edge_tts

    patch_ssl()
    audio = b""
    for piece in chunks(text):
        for attempt in (1, 2):  # one serial retry, then report
            try:
                buf = b""
                comm = edge_tts.Communicate(piece, voice, rate=rate, pitch=pitch)
                async for msg in comm.stream():
                    if msg["type"] == "audio":
                        buf += msg["data"]
                if not buf:
                    raise RuntimeError("empty audio returned")
                audio += buf
                break
            except Exception:
                if attempt == 2:
                    raise
                await asyncio.sleep(2)
    with open(out, "wb") as f:
        f.write(audio)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("text")
    ap.add_argument("--out", required=True)
    ap.add_argument("--voice", default="xiaoxiao",
                    help="preset name or full Edge voice id")
    ap.add_argument("--style", default="sweet", choices=sorted(STYLES))
    ap.add_argument("--rate")
    ap.add_argument("--pitch")
    args = ap.parse_args()

    text = clean(args.text)
    if not text:
        print("error: nothing left to say after cleaning tags", file=sys.stderr)
        return 2
    voice = VOICES.get(args.voice, args.voice)
    rate = args.rate or STYLES[args.style]["rate"]
    pitch = args.pitch or STYLES[args.style]["pitch"]
    asyncio.run(synth(text, voice, rate, pitch, args.out))
    print(f"ok voice={voice} style={args.style} rate={rate} pitch={pitch} "
          f"chars={len(text)} out={args.out} bytes={os.path.getsize(args.out)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
