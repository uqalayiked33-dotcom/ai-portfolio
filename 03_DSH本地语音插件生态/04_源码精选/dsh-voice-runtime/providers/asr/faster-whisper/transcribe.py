#!/usr/bin/env python3
"""faster-whisper 推理脚本（被 Node 端 FasterWhisperProvider 以子进程调用）。

用法:
    python transcribe.py --file <audio.wav|audio.mp3> \
        --model <tiny|base|small|medium|large-v3> \
        [--language zh] [--device cpu] [--compute-type int8] [--beam-size 1]

输出: 一行 JSON（ASRResult 形状），错误时退出码非 0。
支持格式: wav / mp3（faster-whisper 内部经 PyAV 自动解码）。
"""
import argparse
import json
import sys

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", required=True, help="音频文件路径（wav/mp3）")
    parser.add_argument("--model", default="small", help="Whisper 模型名/路径")
    parser.add_argument("--language", default=None, help="识别语言代码，如 zh / en")
    parser.add_argument("--device", default="cpu", choices=["cpu", "cuda"], help="推理设备")
    parser.add_argument("--compute-type", default="int8", help="CTranslate2 计算精度")
    parser.add_argument("--beam-size", type=int, default=1, help="beam 搜索宽度")
    args = parser.parse_args()

    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print(json.dumps({"error": "faster-whisper 未安装（见 README/verify 依赖说明）"}, ensure_ascii=False))
        return 2

    try:
        model = WhisperModel(args.model, device=args.device, compute_type=args.compute_type)
        segments_iter, info = model.transcribe(
            args.file,
            language=args.language,
            beam_size=args.beam_size,
            vad_filter=True,
        )
        segments = []
        text_parts = []
        logprobs = []
        for segment in segments_iter:
            segments.append({
                "start": float(segment.start),
                "end": float(segment.end),
                "text": segment.text.strip(),
                "confidence": float(segment.avg_logprob),
            })
            text_parts.append(segment.text)
            logprobs.append(float(segment.avg_logprob))
        avg_logprob = sum(logprobs) / len(logprobs) if logprobs else 0.0
        # avg_logprob 是负对数概率（越接近 0 越自信），映射到 0..1
        confidence = __import__("math").exp(max(avg_logprob, -10.0))
        result = {
            "text": "".join(text_parts).strip(),
            "confidence": confidence,
            "language": info.language,
            "language_probability": float(info.language_probability),
            "segments": segments,
            "meta": {"avg_logprob": avg_logprob, "duration": float(info.duration)},
        }
        print(json.dumps(result, ensure_ascii=False))
        sys.stdout.flush()
        return 0
    except Exception as error:  # noqa: BLE001 —— 把任何失败反馈给 Node 侧
        print(json.dumps({"error": str(error)}, ensure_ascii=False))
        return 1

if __name__ == "__main__":
    sys.exit(main())
