# 免费语音条（克隆/设计 + 情绪指令，Edge 兜底）

Fish Audio `s3-pro-free` 免费档 2026-12-31 结束后、不切付费时的免费替代，
两档引擎：

1. **主力（有表演）**：本地 Qwen3-TTS GGUF（qwentts.cpp，CPU 离线）。
   - `design` 模式：1.7B VoiceDesign，自然语言描述音色+情绪
     （「年轻甜美女声，带点撒娇」），不需要参考音频，不克隆任何具体人。
   - `clone` 模式：0.6B Base，参考音频零样本克隆（+参考文字稿）。
     只克隆自己或已获授权的音色；禁止拿 Fish 等商用 TTS 的输出
     去克隆其预置音色。
   - Fish 式标签 `[更甜一点、带点撒娇]`、`<whisper>` 会被翻译成
     情绪 instruct 并从朗读文本中剥掉。
2. **兜底（快但平）**：微软 Edge 神经音色（晓晓/晓伊），无表演控制，
   用户已评价无法与 Fish 媲美，只在本地引擎不可用/赶时间时用，
   且要明说降级。

## 选型依据（2026-12-30 调研）

能同时做到「参考音频克隆 + 情绪控制」的开源模型都有，瓶颈是本机
无 GPU、CPU 有限：

| 模型 | 克隆 | 情绪控制 | 许可 | 本机可行性 |
| --- | --- | --- | --- | --- |
| Qwen3-TTS 0.6B/1.7B | 零样本 | instruct 描述 | Apache-2.0 | GGUF Q4 CPU 可跑（已装） |
| Fun-CosyVoice3 0.5B | 3s 零样本 | instruct 指令 | Apache-2.0 | CPU 可跑但 PyTorch 依赖重、慢 |
| IndexTTS-2.5 0.8B | 零样本 | 情感向量/描述/参考音频，最细 | B站自定义许可 | 需 GPU 才流畅 |
| VoxCPM2 2B | 可控克隆+音色设计 | 风格指令 | Apache-2.0 | 2B，CPU 太重 |
| Fish Speech S2 Pro 4B | 零样本 | 自然语言标签，最接近原版 | 非商用研究许可 | 需 GPU 服务器 |

结论：Qwen3-TTS GGUF 是本机唯一「克隆+情绪+离线免费」全占的；
学校服务器 GPU 7 或免费云 GPU 上可再上 IndexTTS-2.5 / CosyVoice3
追求更细情绪。阿里云百炼 CosyVoice API 有免费额度但要实名绑卡
且额度有限，不作主力。

## 主力引擎用法

一次性安装（已装在 `~/workspace/qwentts.cpp`）：

```bash
git clone --recurse-submodules https://github.com/ServeurpersoCom/qwentts.cpp.git
cd qwentts.cpp && cmake -B build -DCMAKE_BUILD_TYPE=Release -DGGML_BLAS=OFF
cmake --build build -j4
# 模型放 models/（Hugging Face Serveurperso/Qwen3-TTS-GGUF）：
# qwen-talker-1.7b-voicedesign-Q4_K_M.gguf（design）
# qwen-talker-0.6b-base-Q4_K_M.gguf（clone）
# qwen-tokenizer-12hz-Q4_K_M.gguf（共用）
```

生成：

```bash
python3 ~/workspace/custom-skills/free-tts-voice/scripts/clone_tts.py \
  "[更甜一点、带点撒娇]要说的话<whisper>结尾耳语</whisper>" \
  --out ~/workspace/your_files/<descriptive-name>.mp3
# 克隆模式：--mode clone --ref-wav ref.wav --ref-text "参考音频文字稿"
```

- CPU 生成慢（短句约分钟级），提前生成、不要卡在对话里现等；
  长回复拆段逐段生成。
- 同一 seed + 同一 instruct 音色基本稳定；换 seed 等于换一张脸，
  定版后固定 seed。

## Edge 兜底用法

- 依赖：`edge-tts`（`uv tool install edge-tts`，无账号、无 API Key）。
- `~/.local/share/uv/tools/edge-tts/bin/python scripts/free_tts.py
  "要说的话" --out out.mp3 --voice xiaoxiao --style sweet`
- 非官方通道，微软随时可能限流或关停；个人使用，不商用转售、
  不批量抓取。

## 边界（必须如实告诉用户）

- 引擎断了/太慢就如实报告，不要默默降级假装同等质量，也不要改走
  付费 Fish，除非用户当场同意。
- 实时语音通话仍是系统音色，与本 skill 无关。
- 交付前确认文件存在且非空，MP3 单独一行附上，聊天里留一句短标题。
