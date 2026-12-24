"""python -m unittest discover tests（音声認識ライブラリもGPUも使わない）"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import transcribe  # noqa: E402


class LoadConfigTest(unittest.TestCase):
    def load(self, text):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "config.toml"
            path.write_text(text, encoding="utf-8")
            return transcribe.load_config(path, required=True)

    def test_書いた項目だけが既定値を上書きする(self):
        cfg = self.load('terms = ["用語"]\n')
        self.assertEqual(cfg["terms"], ["用語"])
        self.assertEqual(cfg["model"], transcribe.DEFAULTS["model"])

    def test_既定の設定ファイルがなければ既定値を使う(self):
        self.assertEqual(transcribe.load_config(Path("no-such.toml"), required=False), transcribe.DEFAULTS)

    def test_指定した設定ファイルがなければ止まる(self):
        with self.assertRaises(SystemExit):
            transcribe.load_config(Path("no-such.toml"), required=True)

    def test_知らない項目と形式の違いで止まる(self):
        for text in ("unknown = 1\n", 'terms = "用語"\n', "terms = [1]\n", "terms = [\n"):
            with self.subTest(text=text), self.assertRaises(SystemExit):
                self.load(text)

    def test_見本の設定ファイルを読める(self):
        cfg = transcribe.load_config(transcribe.ROOT / "config.example.toml", required=True)
        self.assertEqual(set(cfg), set(transcribe.DEFAULTS))


class TrialClipsTest(unittest.TestCase):
    def test_長い録音は3か所を5分ずつ選ぶ(self):
        clips = transcribe.trial_clips(5400)
        self.assertEqual([round(b - a) for a, b in clips], [300, 300, 300])
        self.assertTrue(all(0 <= a and b <= 5400 for a, b in clips))

    def test_短い録音は全体を使う(self):
        self.assertEqual(transcribe.trial_clips(600), [(0, 600)])


if __name__ == "__main__":
    unittest.main()
