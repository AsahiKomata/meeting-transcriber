# meeting-transcriber

日本語 | [English](README.en.md)

対面の打ち合わせの録音を、自分のPCのGPUで文字起こしするツール。音声は外部に送信しません（初回のみモデルをダウンロードします）。

## 必要なもの
- Windows、NVIDIA GPU（large-v3をfloat16で使用）
- Python 3.10〜3.13

## 使い方
1. `config.example.toml` を `config.toml` にコピーし、用語などを書く（省略可）
2. 録音ファイルを `run.bat` にドラッグ＆ドロップする
3. 録音と同じ場所の `transcript` フォルダに結果が出る

初回はライブラリ約1.3GBとモデル約3GBをダウンロードします。

先に品質を確かめるなら、3か所を5分ずつ処理します。

    run.bat 録音.m4a --trial

打ち合わせの種類ごとに設定を分けるなら、別の設定ファイルを指定します。

    run.bat 録音.m4a --config config.project-a.toml

## 設定
個人や案件に関わる内容は、すべて `config.toml` に書きます。このファイルはgitに入りません。項目は `config.example.toml` を見てください。

## 出力
- `*.txt`：時刻付きの文字起こし
- `*.jsonl`：発言ごとの時刻、単語ごとの時刻と確率

解析の手順は [docs/analysis-guide.md](docs/analysis-guide.md) にあります。

## 制限
- 話者の区別はしません
- 専門用語は誤変換されることがあります。用語リストで減らせますが、読み直しは必要です

## 録音の扱い
- 録音と利用目的について、事前に参加者の了解を得てください
- `.gitignore` は許可したファイルだけを追跡します。録音、文字起こし、`config.toml` はコミットされません

## ライセンス
[MIT License](LICENSE)
