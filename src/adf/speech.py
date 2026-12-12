"""Experimental, explicitly installed US English speech adapter."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

from .models import Extraction, Observation


def installed():
    try:
        return version("pocketsphinx")
    except PackageNotFoundError:
        return None


class Speech:
    """Feed 16 kHz mono s16 incrementally. Split on VAD endpoints or long utterances."""

    def __init__(self, out: Extraction):
        from pocketsphinx import Decoder, Endpointer

        self.out = out
        self.decoder = Decoder(loglevel="ERROR")
        self.vad = Endpointer(sample_rate=16000)
        self.pending = bytearray()
        self.start: int | None = None
        self.offset: int | None = None
        self.next_start: int | None = None
        self.size = 0
        self.received = 0
        self.out.metadata["asr"] = {
            "model": "pocketsphinx/en-us",
            "version": installed(),
            "segments": 0,
        }

    def feed(self, pcm: bytes, ms: int | None):
        if self.offset is None:
            self.offset = ms or 0
        elif ms is not None and abs(ms - (self.offset + self.received / 32)) > 100:
            # Do not silently align across discontinuous audio.
            self.finish()
            from pocketsphinx import Endpointer

            self.vad = Endpointer(sample_rate=16000)
            self.next_start = None
            self.offset = ms
            self.received = 0
        self.received += len(pcm)
        self.pending.extend(pcm)
        n = self.vad.frame_bytes
        while len(self.pending) >= n:
            chunk = self.vad.process(bytes(self.pending[:n]))
            del self.pending[:n]
            if chunk:
                self.consume(chunk)
            if self.start is not None and (not self.vad.in_speech or self.size >= 30 * 32000):
                self.emit()

    def consume(self, chunk):
        assert self.offset is not None
        if self.start is None:
            self.start = (
                self.next_start
                if self.next_start is not None
                else round(self.offset + self.vad.speech_start * 1000)
            )
            self.decoder.start_utt()
        self.decoder.process_raw(chunk, False, False)
        self.size += len(chunk)

    def emit(self):
        assert self.start is not None
        self.decoder.end_utt()
        hyp = self.decoder.hyp()
        if hyp and hyp.hypstr.strip():
            start = self.start
            end = round(start + self.size / 32)
            timings = []
            for word in self.decoder.seg():
                if not word.word.startswith(("<", "[")):
                    timings.append(
                        [start + 10 * word.start_frame, min(end, start + 10 * (word.end_frame + 1))]
                    )
            self.out.add(
                Observation(
                    hyp.hypstr,
                    {"start_ms": start, "end_ms": end, "word_ms": timings},
                    "speech",
                    "asr",
                    issues=["experimental-asr", "verify-transcript"],
                )
            )
            self.out.metadata["asr"]["segments"] += 1
        if self.vad.in_speech:
            self.next_start = round(self.start + self.size / 32)
        else:
            self.next_start = None
        self.size = 0
        self.start = None

    def finish(self):
        if self.vad.in_speech:
            chunk = self.vad.end_stream(bytes(self.pending))
            if chunk:
                self.consume(chunk)
        self.pending.clear()
        if self.start is not None:
            self.emit()
