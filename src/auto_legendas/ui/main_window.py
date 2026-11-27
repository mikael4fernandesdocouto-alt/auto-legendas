from __future__ import annotations

import traceback
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from auto_legendas.core.batch import VIDEO_EXTENSIONS, discover_videos, is_video, output_paths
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


class ProcessingThread(QThread):
    progress_changed = Signal(int, str)
    item_started = Signal(str)
    item_finished = Signal(str, str)
    item_failed = Signal(str, str)
    batch_finished = Signal(int, int, str)

    def __init__(
        self,
        video_paths: list[str],
        output_dir: str,
        language: Language,
        profile: OutputProfile,
        quality: Quality,
    ) -> None:
        super().__init__()
        self.video_paths = video_paths
        self.output_dir = output_dir
        self.language = language
        self.profile = profile
        self.quality = quality

    def run(self) -> None:
        output_dir = Path(self.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        suffix = "reels" if self.profile is OutputProfile.REELS else "youtube"
        transcriber = Transcriber()
        reserved: set[str] = set()
        completed = 0
        failed = 0
        total = len(self.video_paths)

        for index, source_text in enumerate(self.video_paths):
            source = Path(source_text)
            self.item_started.emit(source_text)

            def report(value: int, message: str, current: int = index) -> None:
                overall = round(((current + (value / 100)) / total) * 100)
                self.progress_changed.emit(
                    overall,
                    f"[{current + 1}/{total}] {source.name} — {message}",
                )

            transcriber.progress = report
            srt_path, ass_path, video_path = output_paths(
                source,
                output_dir,
                suffix,
                reserved,
            )
            try:
                result = transcriber.run(
                    source_text,
                    self.language,
                    self.quality,
                    self.profile,
                )
                report(80, "Gerando os arquivos de legenda…")
                write_srt(result.captions, srt_path)
                write_ass(result.captions, ass_path, self.profile)
                export_video(
                    source,
                    ass_path,
                    video_path,
                    self.profile,
                    report,
                )
                ass_path.unlink(missing_ok=True)
                completed += 1
                self.item_finished.emit(source_text, str(video_path))
            except Exception as error:
                traceback.print_exc()
                ass_path.unlink(missing_ok=True)
                video_path.unlink(missing_ok=True)
                failed += 1
                self.item_failed.emit(source_text, str(error))

        self.progress_changed.emit(100, "Fila finalizada.")
        self.batch_finished.emit(completed, failed, str(output_dir))


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.worker: ProcessingThread | None = None
        self.video_paths: list[str] = []
        self.queue_items: dict[str, QListWidgetItem] = {}
        self.setWindowTitle("Auto Legendas — V2")
        self.setMinimumSize(760, 680)
        self.setAcceptDrops(True)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(36, 26, 36, 26)
        layout.setSpacing(14)

        title = QLabel("Auto Legendas")
        title.setObjectName("title")
        subtitle = QLabel(
            "Adicione vários vídeos ou uma pasta. Eles serão legendados um por vez."
        )
        subtitle.setWordWrap(True)

        self.drop_label = QLabel(
            "Arraste vídeos ou uma pasta aqui\nou use os botões abaixo"
        )
        self.drop_label.setObjectName("dropArea")
        self.drop_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.drop_label.setMinimumHeight(84)

        queue_buttons = QHBoxLayout()
        self.add_videos_button = QPushButton("Adicionar vídeos")
        self.add_videos_button.clicked.connect(self._choose_videos)
        self.add_folder_button = QPushButton("Adicionar pasta")
        self.add_folder_button.clicked.connect(self._choose_folder)
        self.remove_button = QPushButton("Remover selecionados")
        self.remove_button.clicked.connect(self._remove_selected)
        self.clear_button = QPushButton("Limpar fila")
        self.clear_button.clicked.connect(self._clear_queue)
        queue_buttons.addWidget(self.add_videos_button)
        queue_buttons.addWidget(self.add_folder_button)
        queue_buttons.addStretch()
        queue_buttons.addWidget(self.remove_button)
        queue_buttons.addWidget(self.clear_button)

        self.queue_label = QLabel("Fila: 0 vídeos")
        self.queue = QListWidget()
        self.queue.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.queue.setMinimumHeight(150)

        output_row = QHBoxLayout()
        self.output_input = QLineEdit()
        self.output_input.setPlaceholderText("Pasta onde os resultados serão salvos")
        self.output_input.setReadOnly(True)
        self.choose_output_button = QPushButton("Escolher pasta de saída")
        self.choose_output_button.clicked.connect(self._choose_output)
        output_row.addWidget(self.output_input, 1)
        output_row.addWidget(self.choose_output_button)

        form = QFormLayout()
        self.language_combo = QComboBox()
        self.language_combo.addItems(LANGUAGES)
        self.profile_combo = QComboBox()
        self.profile_combo.addItems(PROFILES)
        self.quality_combo = QComboBox()
        self.quality_combo.addItems(QUALITIES)
        self.quality_combo.setCurrentText("Equilibrada")
        form.addRow("Idioma de toda a fila:", self.language_combo)
        form.addRow("Formato de toda a fila:", self.profile_combo)
        form.addRow("Qualidade:", self.quality_combo)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.status = QLabel("Pronto para começar.")
        self.status.setWordWrap(True)

        self.start_button = QPushButton("Processar fila")
        self.start_button.setObjectName("primaryButton")
        self.start_button.setMinimumHeight(46)
        self.start_button.clicked.connect(self._start)

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(self.drop_label)
        layout.addLayout(queue_buttons)
        layout.addWidget(self.queue_label)
        layout.addWidget(self.queue)
        layout.addLayout(output_row)
        layout.addLayout(form)
        layout.addWidget(self.progress)
        layout.addWidget(self.status)
        layout.addWidget(self.start_button)
        self.setCentralWidget(root)

    def _choose_videos(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Adicionar vídeos",
            "",
            "Vídeos (*.mp4 *.mov *.mkv *.avi *.webm *.m4v);;Todos os arquivos (*)",
        )
        self._add_paths(paths)

    def _choose_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Adicionar pasta com vídeos")
        if not folder:
            return
        videos = discover_videos(folder)
        if not videos:
            QMessageBox.information(
                self,
                "Nenhum vídeo",
                "Não foram encontrados vídeos diretamente nesta pasta.",
            )
            return
        self._add_paths([str(video) for video in videos])
        if not self.output_input.text():
            self.output_input.setText(str(Path(folder) / "Auto Legendas"))

    def _add_paths(self, paths: list[str]) -> None:
        existing = {str(Path(path).resolve()).casefold() for path in self.video_paths}
        added = 0
        for path in paths:
            candidate = Path(path)
            if candidate.is_dir():
                candidates = discover_videos(candidate)
            else:
                candidates = [candidate] if is_video(candidate) else []
            for video in candidates:
                resolved = str(video.resolve())
                if resolved.casefold() in existing:
                    continue
                existing.add(resolved.casefold())
                self.video_paths.append(resolved)
                item = QListWidgetItem(f"⏳ Aguardando — {video.name}")
                item.setData(Qt.ItemDataRole.UserRole, resolved)
                item.setToolTip(resolved)
                self.queue.addItem(item)
                self.queue_items[resolved] = item
                added += 1

        if added and not self.output_input.text():
            self.output_input.setText(
                str(Path(self.video_paths[0]).parent / "Auto Legendas")
            )
        self._update_queue_label()

    def _remove_selected(self) -> None:
        for item in self.queue.selectedItems():
            path = item.data(Qt.ItemDataRole.UserRole)
            self.video_paths.remove(path)
            self.queue_items.pop(path, None)
            self.queue.takeItem(self.queue.row(item))
        self._update_queue_label()

    def _clear_queue(self) -> None:
        self.video_paths.clear()
        self.queue_items.clear()
        self.queue.clear()
        self._update_queue_label()

    def _update_queue_label(self) -> None:
        total = len(self.video_paths)
        self.queue_label.setText(f"Fila: {total} vídeo{'s' if total != 1 else ''}")

    def _choose_output(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Escolher pasta de saída")
        if path:
            self.output_input.setText(path)

    def _set_controls_enabled(self, enabled: bool) -> None:
        for control in (
            self.add_videos_button,
            self.add_folder_button,
            self.remove_button,
            self.clear_button,
            self.choose_output_button,
            self.language_combo,
            self.profile_combo,
            self.quality_combo,
            self.start_button,
        ):
            control.setEnabled(enabled)

    def _start(self) -> None:
        if not self.video_paths:
            QMessageBox.warning(
                self,
                "Fila vazia",
                "Adicione pelo menos um vídeo ou uma pasta.",
            )
            return
        output = self.output_input.text()
        if not output:
            QMessageBox.warning(self, "Pasta necessária", "Escolha uma pasta de saída.")
            return

        for path, item in self.queue_items.items():
            item.setText(f"⏳ Aguardando — {Path(path).name}")
            item.setToolTip(path)
        self._set_controls_enabled(False)
        self.progress.setValue(0)
        self.status.setText(
            "Preparando a fila… No primeiro uso, o modelo será baixado."
        )
        self.worker = ProcessingThread(
            list(self.video_paths),
            output,
            LANGUAGES[self.language_combo.currentText()],
            PROFILES[self.profile_combo.currentText()],
            QUALITIES[self.quality_combo.currentText()],
        )
        self.worker.progress_changed.connect(self._update_progress)
        self.worker.item_started.connect(self._item_started)
        self.worker.item_finished.connect(self._item_finished)
        self.worker.item_failed.connect(self._item_failed)
        self.worker.batch_finished.connect(self._batch_finished)
        self.worker.start()

    def _update_progress(self, value: int, message: str) -> None:
        self.progress.setValue(value)
        self.status.setText(message)

    def _item_started(self, path: str) -> None:
        item = self.queue_items[path]
        item.setText(f"⚙ Processando — {Path(path).name}")
        self.queue.scrollToItem(item)

    def _item_finished(self, path: str, output: str) -> None:
        item = self.queue_items[path]
        item.setText(f"✓ Concluído — {Path(path).name}")
        item.setToolTip(f"Origem: {path}\nResultado: {output}")

    def _item_failed(self, path: str, error: str) -> None:
        item = self.queue_items[path]
        item.setText(f"✕ Erro — {Path(path).name}")
        item.setToolTip(f"{path}\n\n{error}")

    def _batch_finished(self, completed: int, failed: int, output_dir: str) -> None:
        self._set_controls_enabled(True)
        self.progress.setValue(100)
        self.status.setText(
            f"Fila finalizada: {completed} concluído(s), {failed} com erro."
        )
        QMessageBox.information(
            self,
            "Fila finalizada",
            f"Concluídos: {completed}\n"
            f"Com erro: {failed}\n\n"
            f"Resultados salvos em:\n{output_dir}",
        )

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        paths = [Path(url.toLocalFile()) for url in event.mimeData().urls()]
        if any(path.is_dir() or path.suffix.lower() in VIDEO_EXTENSIONS for path in paths):
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:
        paths = [url.toLocalFile() for url in event.mimeData().urls()]
        self._add_paths(paths)
        event.acceptProposedAction()
