from __future__ import annotations

from collections.abc import Callable

from .config import model_name
from .formatters import format_reels, format_youtube
from .models import (
    Language,
    OutputProfile,
    Quality,
    TimedWord,
    TranscriptSegment,
    TranscriptionResult,
)


class Transcriber:
    def __init__(self, progress: Callable[[int, str], None] | None = None) -> None:
        self.progress = progress or (lambda _value, _message: None)
        self._model = None
        self._model_key: tuple[str, str, str] | None = None

    @staticmethod
    def _device() -> tuple[str, str]:
        try:
            import ctranslate2

            if ctranslate2.get_cuda_device_count() > 0:
                return "cuda", "float16"
        except Exception:
            pass
        return "cpu", "int8"

    def run(
        self,
        video_path: str,
        language: Language,
        quality: Quality,
        profile: OutputProfile,
    ) -> TranscriptionResult:
        from faster_whisper import WhisperModel

        selected_model = model_name(language, quality)
        device, compute_type = self._device()
        model_key = (selected_model, device, compute_type)
        if self._model is None or self._model_key != model_key:
            self.progress(5, f"Carregando o modelo {selected_model}…")
            self._model = WhisperModel(
                selected_model,
                device=device,
                compute_type=compute_type,
            )
            self._model_key = model_key
        else:
            self.progress(5, f"Reutilizando o modelo {selected_model}…")

        self.progress(12, "Analisando e transcrevendo o áudio…")
        raw_segments, info = self._model.transcribe(
            video_path,
            language=None if language is Language.AUTO else language.value,
            beam_size=5,
            vad_filter=True,
            word_timestamps=True,
            condition_on_previous_text=True,
        )

        segments: list[TranscriptSegment] = []
        for index, segment in enumerate(raw_segments, start=1):
            words = [
                TimedWord(float(word.start), float(word.end), word.word)
                for word in (segment.words or [])
                if word.start is not None and word.end is not None
            ]
            segments.append(
                TranscriptSegment(
                    float(segment.start),
                    float(segment.end),
                    segment.text.strip(),
                    words,
                )
            )
            self.progress(min(75, 12 + index), f"Transcrevendo trecho {index}…")

        captions = (
            format_reels(segments)
            if profile is OutputProfile.REELS
            else format_youtube(segments)
        )
        self.progress(78, "Transcrição concluída.")
        return TranscriptionResult(
            language=info.language,
            language_probability=float(info.language_probability),
            captions=captions,
        )
