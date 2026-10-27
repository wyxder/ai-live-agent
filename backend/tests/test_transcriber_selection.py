import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'backend'))

from app.services import transcriber


class TranscriberSelectionTests(unittest.TestCase):
    def setUp(self):
        self._original_provider = transcriber.settings.asr_provider

    def tearDown(self):
        transcriber.settings.asr_provider = self._original_provider

    def test_volc_provider_returns_volc_transcriber(self):
        transcriber.settings.asr_provider = "volc"
        result = transcriber.get_transcriber()
        self.assertIsInstance(result, transcriber.VolcASRTranscriber)

    def test_groq_provider_returns_groq_transcriber(self):
        transcriber.settings.asr_provider = "groq"
        result = transcriber.get_transcriber()
        self.assertIsInstance(result, transcriber.GroqASRTranscriber)

    def test_unknown_provider_raises(self):
        transcriber.settings.asr_provider = "baidu"
        with self.assertRaises(RuntimeError):
            transcriber.get_transcriber()


if __name__ == '__main__':
    unittest.main()
