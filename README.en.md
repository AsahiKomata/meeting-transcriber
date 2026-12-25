# meeting-transcriber

[日本語](README.md) | English

Transcribe recordings of in-person meetings on your own PC's GPU. Your audio is never sent anywhere; the only downloads are the libraries and the speech recognition model on first use.

It is set up for Japanese by default. For other languages, change `language` in `config.toml` (for example, `"en"`). On-screen messages, code comments and the analysis guide are in Japanese.

## Requirements
- Windows with an NVIDIA GPU (runs Whisper large-v3 in float16)
- Python 3.10–3.13

## Usage
1. Copy `config.example.toml` to `config.toml` and edit it (optional for Japanese recordings)
2. Drag and drop a recording onto `run.bat`
3. Find the results in a `transcript` folder next to the recording

The first run downloads about 1.3 GB of libraries and a 3 GB model.

To check the quality first, transcribe only three 5-minute excerpts:

    run.bat recording.m4a --trial

To keep separate settings for different kinds of meetings, pass another config file:

    run.bat recording.m4a --config config.project-a.toml

## Settings
Keep anything personal or project-specific in `config.toml`, which is not tracked by git.

| Key | Description | Default |
|---|---|---|
| `terms` | Technical terms and names that are often misrecognized. Keep it to about 30; too many can make them appear where they were not said | none |
| `output_dir` | Output folder. Put Windows paths in single quotes, such as `'D:\meetings\out'` | `transcript` next to the recording |
| `model` | Whisper model name | `large-v3` |
| `language` | Language code of the recording | `ja` |
| `device` | `cuda`, or `cpu` if you have no GPU (much slower) | `cuda` |

## Output
- `*.txt`: transcript with timestamps
- `*.jsonl`: timestamps for each utterance, plus timestamps and probabilities for each word

For how to analyze a transcript, see [docs/analysis-guide.md](docs/analysis-guide.md) (in Japanese).

## Limitations
- It does not identify speakers
- Technical terms may be misrecognized. Listing them in `terms` helps, but you still need to proofread

## Handling recordings
- Get participants' consent to the recording and how it will be used beforehand
- `.gitignore` tracks only explicitly allowed files, so recordings, transcripts and `config.toml` are not committed

## License
[MIT License](LICENSE)
