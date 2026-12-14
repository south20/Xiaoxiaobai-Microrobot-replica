# SPDX-License-Identifier: GPL-3.0-or-later
"""Optional AIC3X playback. Input is the robot's 24 kHz signed mono stream."""
import ctypes as c
import logging
import math
import threading
import time
from collections import deque

import numpy as np

RATE = 24000
CHUNK = RATE // 50
DEVICE = b"hw:CARD=XXBAIC3X,DEV=0"
log = logging.getLogger(__name__)


def tones(notes, volume):
    gain = 16000 * min(100, max(0, volume)) / 100
    for hz, ms in list(notes)[:32]:
        count = round(min(10000, max(0, ms)) * RATE / 1000)
        for start in range(0, count, CHUNK):
            t = np.arange(start, min(count, start + CHUNK))
            fade = np.minimum(1., np.minimum(t, count-1-t) / 96.)
            samples = np.sin(t * (math.tau * min(11000, max(0, hz)) / RATE))
            yield (gain * samples * fade).astype("<i2").tobytes()


def render(data, prev):
    x = np.frombuffer(data, dtype="<i2").astype(np.float32)
    db = 20 * math.log10(float(np.sqrt(np.mean(x*x))) + 1)
    zcr = np.count_nonzero(np.diff(np.signbit(x))) / len(x)
    # Interpolate to 48 kHz. J1 is fed by RIGHT_LOP only.
    stereo = np.zeros((len(x)*2, 2), dtype="<i2")
    stereo[1::2, 1] = x
    stereo[0, 1] = (prev + x[0]) * .5
    stereo[2::2, 1] = (x[:-1] + x[1:]) * .5
    return stereo.tobytes(), float(x[-1]), db, zcr


class Alsa:
    """Keep blocking ALSA operations on the audio thread, separate from USB."""
    def __init__(self, device=DEVICE):
        lib = c.CDLL("libasound.so.2")
        ptr, num = c.c_void_p, c.c_int
        def bind(name, ret, *args):
            fn = getattr(lib, "snd_" + name)
            fn.restype, fn.argtypes = ret, args
            return fn
        self.error = bind("strerror", c.c_char_p, num)
        self.handle = ptr()
        self._close = bind("pcm_close", num, ptr)
        self._drain = bind("pcm_drain", num, ptr)
        self._drop = bind("pcm_drop", num, ptr)
        self._write = bind("pcm_writei", c.c_long, ptr, ptr, c.c_ulong)
        self._recover = bind("pcm_recover", num, ptr, num, num)
        op = bind("pcm_open", num, c.POINTER(ptr), c.c_char_p, num, num)
        params = bind("pcm_set_params", num, ptr, num, num, num, num, num, num)
        self.check(op(c.byref(self.handle), device, 0, 0))
        try:
            # S16_LE, RW_INTERLEAVED, stereo, no software resampling, 60 ms.
            self.check(params(self.handle, 2, 3, 2, 48000, 0, 60000))
        except Exception:
            self._close(self.handle)
            raise

    def check(self, rc):
        if rc < 0:
            raise OSError(self.error(rc).decode())

    def write(self, buf):
        pos = 0
        while pos < len(buf):
            n = self._write(self.handle, buf[pos:], (len(buf)-pos)//4)
            if n < 0:
                self.check(self._recover(self.handle, n, 1))
                n = self._write(self.handle, buf[pos:], (len(buf)-pos)//4)
            self.check(n)
            if not n:
                raise OSError("AIC3X PCM stalled")
            pos += n*4

    def close(self, drain):
        (self._drain if drain else self._drop)(self.handle)
        self._close(self.handle)


class AIC3XSpeaker:
    def __init__(self, meter=None, factory=Alsa):
        self.factory, self.meter = factory, meter
        self.cv = threading.Condition()
        self.queue = deque()
        self.generation = 0
        self.closed = False
        self.worker = threading.Thread(target=self._run, name="aic3x-playback", daemon=True)
        self.worker.start()

    def _push(self, item):
        with self.cv:
            if self.closed:
                return
            if len(self.queue) >= 160:
                self.queue.popleft()
            self.queue.append(item)
            self.cv.notify()

    def pcm(self, samples):
        if samples and not len(samples) % 2:
            self._push(samples)

    def play(self, notes, volume):
        self._push(tones(notes, volume))

    def flush(self):
        with self.cv:
            self.queue.clear()
            self.generation += 1
            self.cv.notify()

    def close(self):
        with self.cv:
            self.closed = True
            self.flush()
        self.worker.join(timeout=1)

    def _run(self):
        sink, prev, gen = None, 0., 0
        retry = 0.
        try:
            while True:
                with self.cv:
                    self.cv.wait_for(lambda: self.closed or self.queue or gen != self.generation,
                                     .12 if sink else None)
                    if self.closed:
                        return
                    reset = gen != self.generation
                    gen = self.generation
                    item = self.queue.popleft() if self.queue else None
                if sink and (reset or item is None):
                    sink.close(not reset)
                    sink, prev = None, 0.
                if item is None or time.monotonic() < retry:
                    continue
                try:
                    for block in ([item] if isinstance(item, bytes) else item):
                        for i in range(0, len(block), CHUNK*2):
                            if gen != self.generation:
                                break
                            if sink is None:
                                sink = self.factory()
                            out, prev, db, zcr = render(block[i:i+CHUNK*2], prev)
                            sink.write(out)
                            if self.meter:
                                self.meter(db, zcr)
                        if gen != self.generation:
                            break
                except OSError as exc:
                    if sink:
                        sink.close(False)
                    sink, prev = None, 0.
                    retry = time.monotonic() + 2
                    log.error("AIC3X playback failed: %s. Check xxb-aic3x.service and /proc/asound/cards", exc)
        finally:
            if sink:
                sink.close(False)


if __name__ == "__main__":
    # Hardware-only test independent of the XIAO, Internet and display service.
    pcm = Alsa()
    try:
        prev = 0.
        for block in tones([(440, 300), (0, 100), (660, 300)], 20):
            data, prev, _, _ = render(block, prev)
            pcm.write(data)
    finally:
        pcm.close(True)
