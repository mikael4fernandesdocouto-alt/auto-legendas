from __future__ import annotations

import traceback
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from auto_legendas.core.exporter import export_video
from auto_legendas.core.models import Language, OutputProfile, Quality
from auto_legendas.core.subtitles import write_ass, write_srt
from auto_legendas.core.transcriber import Transcriber


LANGUAGES = {
    "Português": Language.PORTUGUESE,
    "Inglês": Language.ENGLISH,
    "Detectar automaticamente": Language.AUTO,
}
PROFILES = {
    "Reels / Shorts (9:16)": OutputProfile.REELS,
    "YouTube / formato original": OutputProfile.YOUTUBE,
}
QUALITIES = {
    "Rápida": Quality.FAST,
    "Equilibrada": Quality.BALANCED,
    "Melhor qualidade": Quality.BEST,
}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v"}


class ProcessingThread(QThread):
    progress_changed = Signal(int, str)
    succeeded = Signal(str, str)
    failed = Signal(str)

    def __init__(
        self,
        video_path: str,
        output_dir: str,
        language: Language,
        profile: OutputProfile,
        quality: Quality,
    ) -> None:
        super().__init__()
        self.video_path = video_path
        self.output_dir = output_dir
        self.language = language
        self.profile = profile
        self.quality = quality

    def _progress(self, value: int, message: str) -> None:
        self.progress_changed.emit(value, message)

    def run(self) -> None:
        try:
            source = Path(self.video_path)
            output_dir = Path(self.output_dir)
            output_dir.mkdir(parents=True, exist_ok=True)
            suffix = "reels" if self.profile is OutputProfile.REELS else "youtube"
            base_name = f"{source.stem}-{suffix}"
            srt_path = output_dir / f"{base_name}.srt"
            ass_path = output_dir / f"{base_name}.ass"
            video_path = output_dir / f"{base_name}.mp4"

            result = Transcriber(self._progress).run(
                self.video_path,
                self.language,
                self.quality,
                self.profile,
            )
            self._progress(80, "Gerando os arquivos de legenda…")
            write_srt(result.captions, srt_path)
            write_ass(result.captions, ass_path, self.profile)
            export_video(
                self.video_path,
                ass_path,
                video_path,
                self.profile,
                self._progress,
            )
            ass_path.unlink(missing_ok=True)
            language = result.language.upper()
            self.succeeded.emit(
                str(video_path),
                f"Idioma identificado: {language}\nLegenda SRT: {srt_path}",
            )
        except Exception as error:
            traceback.print_exc()
            self.failed.emit(str(error))


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.worker: ProcessingThread | None = None
        self.setWindowTitle("Auto Legendas")
        self.setMinimumSize(680, 500)
        self.setAcceptDrops(True)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(36, 30, 36, 30)
        layout.setSpacing(18)

        title = QLabel("Auto Legendas")
        title.setObjectName("title")
        subtitle = QLabel(
            "Crie legendas em português ou inglês sem enviar o vídeo para a internet."
        )
        subtitle.setWordWrap(True)

        self.drop_label = QLabel("Arraste um vídeo aqui\nou clique em Selecionar vídeo")
        self.drop_label.setObjectName("dropArea")
        self.drop_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.drop_label.setMinimumHeight(120)

        video_row = QHBoxLayout()
        self.video_input = QLineEdit()
        self.video_input.setPlaceholderText("Nenhum vídeo selecionado")
        self.video_input.setReadOnly(True)
        choose_video = QPushButton("Selecionar vídeo")
        choose_video.clicked.connect(self._choose_video)
        video_row.addWidget(self.video_input, 1)
        video_row.addWidget(choose_video)

        output_row = QHBoxLayout()
        self.output_input = QLineEdit()
        self.output_input.setPlaceholderText("Pasta onde os arquivos serão salvos")
        self.output_input.setReadOnly(True)
        choose_output = QPushButton("Escolher pasta")
        choose_output.clicked.connect(self._choose_output)
        output_row.addWidget(self.output_input, 1)
        output_row.addWidget(choose_output)

        form = QFormLayout()
        self.language_combo = QComboBox()
        self.language_combo.addItems(LANGUAGES)
        self.profile_combo = QComboBox()
        self.profile_combo.addItems(PROFILES)
        self.quality_combo = QComboBox()
        self.quality_combo.addItems(QUALITIES)
        self.quality_combo.setCurrentText("Equilibrada")
        form.addRow("Idioma:", self.language_combo)
        form.addRow("Formato:", self.profile_combo)
        form.addRow("Qualidade:", self.quality_combo)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.status = QLabel("Pronto para começar.")
        self.status.setWordWrap(True)

        self.start_button = QPushButton("Gerar legendas e vídeo")
        self.start_button.setObjectName("primaryButton")
        self.start_button.setMinimumHeight(46)
        self.start_button.clicked.connect(self._start)

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(self.drop_label)
        layout.addLayout(video_row)
        layout.addLayout(output_row)
        layout.addLayout(form)
        layout.addWidget(self.progress)
        layout.addWidget(self.status)
        layout.addWidget(self.start_button)
        self.setCentralWidget(root)

    def _choose_video(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Selecionar vídeo",
            "",
            "Vídeos (*.mp4 *.mov *.mkv *.avi *.webm *.m4v);;Todos os arquivos (*)",
        )
        if path:
            self._set_video(path)

    def _set_video(self, path: str) -> None:
        self.video_input.setText(path)
        if not self.output_input.text():
            self.output_input.setText(str(Path(path).parent / "Auto Legendas"))
        self.drop_label.setText(Path(path).name)

    def _choose_output(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Escolher pasta de saída")
        if path:
            self.output_input.setText(path)

    def _start(self) -> None:
        video = self.video_input.text()
        output = self.output_input.text()
        if not video or not Path(video).is_file():
            QMessageBox.warning(self, "Vídeo necessário", "Selecione um vídeo válido.")
            return
        if not output:
            QMessageBox.warning(self, "Pasta necessária", "Escolha uma pasta de saída.")
            return

        self.start_button.setEnabled(False)
        self.progress.setValue(1)
        self.status.setText(
            "Preparando… No primeiro uso, o modelo será baixado automaticamente."
        )
        self.worker = ProcessingThread(
            video,
            output,
            LANGUAGES[self.language_combo.currentText()],
            PROFILES[self.profile_combo.currentText()],
            QUALITIES[self.quality_combo.currentText()],
        )
        self.worker.progress_changed.connect(self._update_progress)
        self.worker.succeeded.connect(self._success)
        self.worker.failed.connect(self._failure)
        self.worker.start()

    def _update_progress(self, value: int, message: str) -> None:
        self.progress.setValue(value)
        self.status.setText(message)

    def _success(self, video_path: str, details: str) -> None:
        self.start_button.setEnabled(True)
        self.progress.setValue(100)
        self.status.setText(f"Concluído: {video_path}")
        QMessageBox.information(
            self,
            "Vídeo concluído",
            f"O vídeo legendado foi criado em:\n{video_path}\n\n{details}",
        )

    def _failure(self, message: str) -> None:
        self.start_button.setEnabled(True)
        self.progress.setValue(0)
        self.status.setText("Não foi possível concluir.")
        QMessageBox.critical(self, "Erro", message)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        urls = event.mimeData().urls()
        if urls and Path(urls[0].toLocalFile()).suffix.lower() in VIDEO_EXTENSIONS:
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:
        urls = event.mimeData().urls()
        if urls:
            self._set_video(urls[0].toLocalFile())
            event.acceptProposedAction()
