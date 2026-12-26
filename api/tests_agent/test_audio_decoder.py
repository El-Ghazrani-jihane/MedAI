"""Test réel du décodeur si l'image a été construite avec WITH_ASR=1."""
import importlib.util
import unittest

from app.diagnostics import check_audio_decoder


@unittest.skipUnless(importlib.util.find_spec("faster_whisper"),
                     "ASR facultatif non installé")
class AudioDecoderTests(unittest.TestCase):
    def test_decode_wav_without_model_or_network(self):
        result = check_audio_decoder()
        self.assertEqual(result["audio_decoder"], "ok")
        self.assertEqual(result["samples"], 16000)
        self.assertEqual(result["sampling_rate"], 16000)


if __name__ == "__main__":
    unittest.main()
