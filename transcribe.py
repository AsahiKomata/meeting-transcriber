"""打ち合わせ録音の文字起こし（faster-whisper）。音声は外部に送信しない。

使い方:
    python transcribe.py 録音.m4a              全体
    python transcribe.py 録音.m4a --trial      3か所を5分ずつ試す

用語や出力先などの設定は config.toml から読む（config.example.toml をコピーして作る）。
"""
import argparse
import json
import os
import site
import sys
import time
from pathlib import Path

SR = 16000
ROOT = Path(__file__).resolve().parent
DEFAULTS = {
    "terms": [],
    "output_dir": "",
    "model": "large-v3",
    "language": "ja",
    "device": "cuda",
}


def add_cuda_dlls():
    """pipで入れたcuBLAS/cuDNNをWindowsが見つけられるようにする"""
    if os.name != "nt":
        return
    for base in site.getsitepackages():
        for d in Path(base).glob("nvidia/*/bin"):
            os.add_dll_directory(str(d))
            os.environ["PATH"] = f"{d}{os.pathsep}{os.environ['PATH']}"


def hms(sec):
    sec = int(sec)
    return f"{sec // 3600}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


def load_config(path, required):
    """設定を読む。ファイルがなければ既定値を使う（--config で指定したときはエラー）"""
    if not path.is_file():
        if required:
            sys.exit(f"設定ファイルが見つかりません: {path}")
        return dict(DEFAULTS)
    if sys.version_info >= (3, 11):
        import tomllib
    else:
        import tomli as tomllib
    try:
        loaded = tomllib.loads(path.read_text(encoding="utf-8-sig"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
        sys.exit(f"設定ファイルを読めません: {path}\n{e}")
    unknown = set(loaded) - set(DEFAULTS)
    if unknown:
        sys.exit(f"設定ファイルに知らない項目があります: {', '.join(sorted(unknown))}")
    for key, value in loaded.items():
        if not isinstance(value, type(DEFAULTS[key])):
            sys.exit(f"設定ファイルの {key} の形式が違います（config.example.toml を参照）")
    if not all(isinstance(t, str) for t in loaded.get("terms", [])):
        sys.exit("設定ファイルの terms には文字列だけを書いてください")
    return {**DEFAULTS, **loaded}


def load_audio(path):
    """音声を16kHzモノラルで読み、低い雑音を削って小さい声と大きい声の音量をそろえる"""
    import av
    import numpy as np

    parts = []
    with av.open(str(path)) as container:
        stream = container.streams.audio[0]
        graph = av.filter.Graph()
        nodes = [
            graph.add_abuffer(template=stream),
            graph.add("aformat", f"sample_fmts=flt:sample_rates={SR}:channel_layouts=mono"),
            graph.add("highpass", "f=80"),
            graph.add("dynaudnorm", "f=300:g=21:p=0.9:m=15"),
            graph.add("aformat", f"sample_fmts=flt:sample_rates={SR}:channel_layouts=mono"),
            graph.add("abuffersink"),
        ]
        graph.link_nodes(*nodes).configure()

        def drain():
            while True:
                try:
                    parts.append(graph.pull().to_ndarray().reshape(-1))
                except (av.error.BlockingIOError, av.error.EOFError):
                    return

        for frame in container.decode(stream):
            graph.push(frame)
            drain()
        graph.push(None)
        drain()
    if not parts:
        sys.exit("音声を読み取れませんでした")
    return np.concatenate(parts).astype(np.float32)


def trial_clips(total, length=300):
    """前半・中盤・後半から length 秒ずつ。短い録音は全体を使う"""
    if total <= length * 3:
        return [(0, total)]
    return [(total * r - length / 2, total * r + length / 2) for r in (0.15, 0.5, 0.85)]


def parse_args():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("audio", type=Path, help="録音ファイル（m4a, mp3, wav など）")
    p.add_argument("--trial", action="store_true", help="3か所を5分ずつだけ処理する")
    p.add_argument("--config", type=Path, help="設定ファイル（既定: このフォルダの config.toml）")
    return p.parse_args()


def main():
    args = parse_args()
    if not args.audio.is_file():
        sys.exit(f"録音が見つかりません: {args.audio}")

    config_path = args.config or ROOT / "config.toml"
    cfg = load_config(config_path, required=args.config is not None)
    print(f"設定: {config_path if config_path.is_file() else '既定値'} / 用語 {len(cfg['terms'])}語", flush=True)

    add_cuda_dlls()
    from faster_whisper import WhisperModel

    print("音声を読み込み中...", flush=True)
    audio = load_audio(args.audio)
    total = len(audio) / SR
    clips = trial_clips(total) if args.trial else [(0, total)]

    print("モデルを準備中（初回はダウンロードに時間がかかります）...", flush=True)
    model = WhisperModel(cfg["model"], device=cfg["device"],
                         compute_type="float16" if cfg["device"] == "cuda" else "int8")

    out_dir = Path(cfg["output_dir"]) if cfg["output_dir"] else args.audio.resolve().parent / "transcript"
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = args.audio.stem + ("_trial" if args.trial else "")
    out_txt, out_jsonl = out_dir / f"{stem}.txt", out_dir / f"{stem}.jsonl"

    start, count = time.time(), 0
    # 1発言ごとに書き出すので、途中で止まってもそこまでは残る
    with open(out_txt, "w", encoding="utf-8") as ft, open(out_jsonl, "w", encoding="utf-8") as fj:
        for a, b in clips:
            ft.write(f"===== {hms(a)} - {hms(b)} =====\n")
            segments, _ = model.transcribe(
                audio[int(a * SR):int(b * SR)],
                language=cfg["language"],
                beam_size=5,
                hotwords=" ".join(cfg["terms"]) or None,
                condition_on_previous_text=False,       # 同じ文の繰り返しを防ぐ
                word_timestamps=True,
                hallucination_silence_threshold=2.0,
                vad_filter=True,                        # 無音での架空の文を防ぐ
                vad_parameters=dict(threshold=0.35, min_silence_duration_ms=700, speech_pad_ms=300),
            )
            for s in segments:
                text = s.text.strip()
                line = f"[{hms(a + s.start)}] {text}"
                print(line, flush=True)
                ft.write(line + "\n")
                fj.write(json.dumps({
                    "start": round(a + s.start, 2),
                    "end": round(a + s.end, 2),
                    "text": text,
                    "avg_logprob": round(s.avg_logprob, 3),
                    "words": [[round(a + w.start, 2), round(a + w.end, 2), w.word, round(w.probability, 2)]
                              for w in (s.words or [])],
                }, ensure_ascii=False) + "\n")
                ft.flush()
                fj.flush()
                count += 1

    print(f"\n完了: {count}発言 / {(time.time() - start) / 60:.1f}分")
    print(f"結果: {out_txt}")


if __name__ == "__main__":
    main()
