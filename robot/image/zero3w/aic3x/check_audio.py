"""Offline smoke tests inside the ARM64 AIC3X image. No physical outputs."""
import threading
from unittest.mock import patch
import numpy as np
from api.interaction import VoiceSession
import aic3x_audio as audio
import esp32_link as esp

assert esp.AIC3X_AUDIO and VoiceSession._route({"route": "esp32"}) == "pi"
data = b"".join(audio.tones([(440, 100)], 20))
out, _, db, zcr = audio.render(data, 0.)
frames = np.frombuffer(out, dtype="<i2").reshape(-1, 2)
assert frames.shape == (4800, 2) and not frames[:, 0].any()
assert np.array_equal(frames[1::2, 1], np.frombuffer(data, dtype="<i2"))
assert db > 40 and .03 < zcr < .04
sink = audio.Alsa(b"null")
sink.write(out)
sink.close(True)
started = threading.Event()
with patch.object(esp._Esp32SerialLink, "__init__", return_value=None), patch.object(esp._Esp32SerialLink, "close"), patch.object(esp.Esp32UsbLink, "_send") as usb, patch.object(audio, "AIC3XSpeaker", lambda cb, cls=audio.AIC3XSpeaker: cls(cb, lambda: audio.Alsa(b"null"))):
    link = esp.Esp32UsbLink("/dev/null")
    link.on_speaker = lambda db, zcr: started.set()
    link.play([(440, 80)], 10)
    assert started.wait(2)
    started.clear()
    link.pcm(data)
    assert started.wait(2)
    link.pcm_flush()
    usb.assert_not_called()
    link.mic(True)
    assert usb.call_args.args[0] == esp.MSG_MIC
    link.close()
    assert not link.aic3x.worker.is_alive()
print("AIC3X tone, PCM, right channel, ALSA null, lip sync, voice routing, mic and teardown passed")
