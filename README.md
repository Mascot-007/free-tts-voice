# free-tts-voice

免费中文语音条 skill：参考音频克隆 + 情绪指令表演，本地离线、零费用。
为替代付费 TTS（如 Fish Audio）免费档结束后的语音条而做。

## 两档引擎

1. **主力（有表演）**：本地 Qwen3-TTS GGUF（qwentts.cpp，CPU 离线，
   模型 Apache-2.0，引擎 MIT）。
   - 设计模式：1.7B VoiceDesign，自然语言描述音色+情绪，不克隆具体人。
     默认已定版为「二十岁左右清甜女声、真人聊天感、带笑意和撒娇、
     呼吸停顿自然、不要播音腔」（seed 7）。
   - 克隆模式：0.6B Base，参考音频零样本克隆。只克隆自己或已获授权
     的音色；禁止拿商用 TTS 输出克隆其预置音色。
   - Fish 式标签 `[更甜一点、带点撒娇]`、`<whisper>` 自动翻译成
     情绪指令并从朗读文本剥掉。
2. **兜底（快但平）**：微软 Edge 神经音色（晓晓/晓伊），无表演控制，
   非官方通道，随时可能限流或关停，个人使用、不商用转售。

## 快速开始

```bash
# 主力引擎一次性安装
git clone --recurse-submodules https://github.com/ServeurpersoCom/qwentts.cpp.git ~/qwentts.cpp
cd ~/qwentts.cpp && cmake -B build -DCMAKE_BUILD_TYPE=Release -DGGML_BLAS=OFF
cmake --build build -j4
mkdir -p models  # 从 Hugging Face Serveurperso/Qwen3-TTS-GGUF 下载：
# qwen-talker-1.7b-voicedesign-Q4_K_M.gguf
# qwen-talker-0.6b-base-Q4_K_M.gguf
# qwen-tokenizer-12hz-Q4_K_M.gguf
export QWENTTS_HOME=~/qwentts.cpp

python3 scripts/clone_tts.py "嗯……你好呀，我是 Mica。" --out voice.mp3
python3 scripts/clone_tts.py --mode clone --ref-wav ref.wav \
  --ref-text "参考音频的文字稿" "要说的话" --out voice.mp3

# Edge 兜底
uv tool install edge-tts
~/.local/share/uv/tools/edge-tts/bin/python scripts/free_tts.py \
  "要说的话" --out voice.mp3 --voice xiaoxiao --style sweet
```

CPU 生成慢：约 14 秒语音需 1–2 分钟，提前生成、长回复拆段。

## 选型说明

能做「克隆 + 情绪控制」的开源模型还有 CosyVoice3（指令控制）、
IndexTTS-2.5（情感向量最细）、VoxCPM2（音色设计+可控克隆）、
Fish Speech S2 Pro（标签表演最接近原版，非商用许可）；无 GPU 时
Qwen3-TTS GGUF 是唯一全占且 CPU 可跑的。有 GPU 可换 IndexTTS-2.5。

## 作为 Muse skill 调用

把本目录放进 skill 库（`SKILL.md` + `skill.yaml` + `scripts/`），
agent 按 `SKILL.md` 生成语音条并交付 MP3。
