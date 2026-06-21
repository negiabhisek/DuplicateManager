"""Similar Photos/Videos review and actions tab widget for DuplicateManager GUI."""

from __future__ import annotations

import io
import logging
import os
import sys
import sqlite3
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView, QLabel, QComboBox, QGroupBox,
    QMessageBox, QSplitter, QMenu, QSlider, QCheckBox, QFrame
)
from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QAction, QPixmap, QImage

from PIL import Image

from duplicatemanager.core.similar_media import (
    SimilarGroupingEngine,
    SimilarCluster,
    SimilarCandidateFile,
)
from duplicatemanager.core.actions import ActionManager, ActionValidationError
from duplicatemanager.core.media_utils import (
    OPENCV_AVAILABLE,
    load_orientation_corrected_image,
)
from duplicatemanager.ui.exact_duplicates_tab import open_file_in_os, reveal_file_in_os
from duplicatemanager.ui.ui_helpers import (
    create_help_button, format_bytes,
    confirm_permanent_delete, show_action_confirmation,
)
from duplicatemanager.ui.help_content import HELP_SIMILAR_MEDIA

# Import cv2 if available for video thumbnails
if OPENCV_AVAILABLE:
    import cv2

logger = logging.getLogger(__name__)


def pil_to_qpixmap(pil_img: Image.Image) -> QPixmap:
    """Convert PIL image to QPixmap safely using an in-memory PNG buffer."""
    buf = io.BytesIO()
    pil_img.save(buf, format="PNG")
    qimg = QImage()
    qimg.loadFromData(buf.getvalue(), "PNG")
    return QPixmap.fromImage(qimg)


def generate_media_thumbnail(path: str, is_video: bool) -> QPixmap | None:
    """Generate an orientation-corrected thumbnail QPixmap for an image or video."""
    try:
        if is_video:
            if not OPENCV_AVAILABLE:
                return None
            cap = cv2.VideoCapture(path)
            if not cap.isOpened():
                return None
            try:
                total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                if total_frames > 0:
                    # Seek to 50%
                    cap.set(cv2.CAP_PROP_POS_FRAMES, total_frames // 2)
                    ret, frame = cap.read()
                    if ret and frame is not None:
                        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                        pil_img = Image.fromarray(frame_rgb)
                        pil_img.thumbnail((250, 250))
                        return pil_to_qpixmap(pil_img)
            finally:
                cap.release()
        else:
            # Image
            img = load_orientation_corrected_image(path)
            if img:
                img.thumbnail((250, 250))
                return pil_to_qpixmap(img)
    except Exception as e:
        logger.warning("Failed to generate thumbnail for %s: %s", path, e)
    return None


class SimilarMediaTab(QWidget):
    """Hosts master-detail similar candidate review tab."""

    def __init__(self, main_window) -> None:
        super().__init__()
        self.main_window = main_window
        self.connection: sqlite3.Connection = main_window.db_connection
        self.grouping_engine = SimilarGroupingEngine(self.connection)

        self.all_clusters: list[SimilarCluster] = []
        self.selected_cluster: SimilarCluster | None = None
        self.selected_file_id: int | None = None

        self._init_ui()
        self.reload_view()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # 1. Header & Threshold Slider
        header_layout = QHBoxLayout()
        header_title = QLabel("Similar Photos/Videos Review")
        header_title.setObjectName("headerTitle")
        header_layout.addWidget(header_title)

        header_layout.addWidget(create_help_button(self, "Similar Media", HELP_SIMILAR_MEDIA))

        header_layout.addStretch()

        # Threshold controls
        header_layout.addWidget(QLabel("Similarity Threshold:"))
        self.threshold_slider = QSlider(Qt.Horizontal)
        self.threshold_slider.setRange(50, 100)
        self.threshold_slider.setValue(75)
        self.threshold_slider.setFixedWidth(150)
        self.threshold_slider.valueChanged.connect(self._on_threshold_slider_changed)
        header_layout.addWidget(self.threshold_slider)

        self.threshold_lbl = QLabel("75%")
        self.threshold_lbl.setFixedWidth(40)
        header_layout.addWidget(self.threshold_lbl)

        layout.addLayout(header_layout)

        # Performance advisory warning label
        warning_lbl = QLabel(
            "⚠️ Note: Similar-media scans are computationally heavier than exact duplicate checks because they require visual indexing. "
            "For very large archives, consider scanning smaller folder ranges to optimize performance."
        )
        warning_lbl.setStyleSheet("color: #ffaa00; font-style: italic; font-size: 11px; padding: 4px 0;")
        warning_lbl.setWordWrap(True)
        layout.addWidget(warning_lbl)

        # 2. Main Master-Detail Splitter
        splitter = QSplitter(Qt.Horizontal)

        # Left Panel: Clusters List Table
        self.clusters_table = QTableWidget()
        self.clusters_table.setColumnCount(4)
        self.clusters_table.setHorizontalHeaderLabels(["Cluster ID", "Representative", "Count", "Max Score"])
        self.clusters_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.clusters_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.clusters_table.setSelectionMode(QTableWidget.SingleSelection)
        self.clusters_table.itemSelectionChanged.connect(self._on_cluster_selected)
        splitter.addWidget(self.clusters_table)

        # Right Panel: Selected Cluster Files Detail and Comparison
        self.detail_group = QGroupBox("Visual Similarity Cluster Details")
        detail_layout = QVBoxLayout(self.detail_group)

        self.detail_table = QTableWidget()
        self.detail_table.setColumnCount(6)
        self.detail_table.setHorizontalHeaderLabels(["Filename", "Role", "Priority", "Protected", "Details", "Path"])
        self.detail_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.detail_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.detail_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.detail_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.detail_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.detail_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.Stretch)

        # Right-click context menu trigger
        self.detail_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.detail_table.customContextMenuRequested.connect(self._on_detail_context_menu)
        self.detail_table.itemSelectionChanged.connect(self._on_detail_file_selected)

        detail_layout.addWidget(self.detail_table)

        # Comparative Previews (Side-by-Side)
        self.preview_card = QFrame()
        self.preview_card.setFrameShape(QFrame.StyledPanel)
        self.preview_card.setObjectName("card")
        preview_layout = QHBoxLayout(self.preview_card)
        preview_layout.setSpacing(12)

        # Left Preview: Reference File (First file in cluster)
        self.ref_preview_group = QGroupBox("Reference Copy")
        ref_layout = QVBoxLayout(self.ref_preview_group)
        self.ref_img_label = QLabel("Select a cluster to preview")
        self.ref_img_label.setAlignment(Qt.AlignCenter)
        self.ref_img_label.setFixedSize(250, 250)
        self.ref_img_label.setStyleSheet("border: 1px solid #444444; background: #1e1e1e;")
        ref_layout.addWidget(self.ref_img_label)

        self.ref_meta_label = QLabel("")
        self.ref_meta_label.setWordWrap(True)
        self.ref_meta_label.setStyleSheet("color: #aaaaaa; font-size: 11px;")
        ref_layout.addWidget(self.ref_meta_label)
        preview_layout.addWidget(self.ref_preview_group)

        # Right Preview: Selected File
        self.sel_preview_group = QGroupBox("Selected Candidate")
        sel_layout = QVBoxLayout(self.sel_preview_group)
        self.sel_img_label = QLabel("Select a candidate file to preview")
        self.sel_img_label.setAlignment(Qt.AlignCenter)
        self.sel_img_label.setFixedSize(250, 250)
        self.sel_img_label.setStyleSheet("border: 1px solid #444444; background: #1e1e1e;")
        sel_layout.addWidget(self.sel_img_label)

        self.sel_meta_label = QLabel("")
        self.sel_meta_label.setWordWrap(True)
        self.sel_meta_label.setStyleSheet("color: #aaaaaa; font-size: 11px;")
        sel_layout.addWidget(self.sel_meta_label)
        preview_layout.addWidget(self.sel_preview_group)

        detail_layout.addWidget(self.preview_card)

        # Action Buttons under Previews
        actions_layout = QHBoxLayout()

        self.ignore_btn = QPushButton("Mark as Not Similar")
        self.ignore_btn.clicked.connect(self._on_mark_not_similar)
        actions_layout.addWidget(self.ignore_btn)

        self.backup_btn = QPushButton("Backup Selected")
        self.backup_btn.clicked.connect(lambda: self._execute_similarity_action("backup"))
        actions_layout.addWidget(self.backup_btn)

        self.trash_btn = QPushButton("Send to Trash")
        self.trash_btn.clicked.connect(lambda: self._execute_similarity_action("trash"))
        actions_layout.addWidget(self.trash_btn)

        self.delete_btn = QPushButton("Permanent Delete")
        self.delete_btn.setObjectName("dangerBtn")
        self.delete_btn.clicked.connect(lambda: self._execute_similarity_action("delete"))
        actions_layout.addWidget(self.delete_btn)

        detail_layout.addLayout(actions_layout)
        splitter.addWidget(self.detail_group)

        # Set splitter proportions (40% left, 60% right)
        splitter.setSizes([350, 650])
        layout.addWidget(splitter)

    def reload_view(self) -> None:
        """Fetch similarity clusters using the current threshold and populate tables."""
        threshold = self.threshold_slider.value()
        self.threshold_lbl.setText(f"{threshold}%")

        self.connection = self.main_window.db_connection
        self.grouping_engine = SimilarGroupingEngine(self.connection)
        self.all_clusters = self.grouping_engine.get_similar_clusters(threshold)
        self._populate_clusters_table()

    def _populate_clusters_table(self) -> None:
        """Populate the left master clusters table."""
        self.clusters_table.setRowCount(0)
        self.detail_table.setRowCount(0)
        self.selected_cluster = None
        self.selected_file_id = None
        
        # Reset preview panels
        self.ref_img_label.clear()
        self.ref_img_label.setText("Select a cluster to preview")
        self.ref_meta_label.setText("")
        self.sel_img_label.clear()
        self.sel_img_label.setText("Select a candidate file to preview")
        self.sel_meta_label.setText("")

        for row_idx, cluster in enumerate(self.all_clusters):
            self.clusters_table.insertRow(row_idx)

            id_item = QTableWidgetItem(f"Group #{cluster.cluster_id}")
            id_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            id_item.setData(Qt.UserRole, cluster.cluster_id)

            # Use first file basename as visual tag
            rep_name = os.path.basename(cluster.all_files[0].canonical_path)
            rep_item = QTableWidgetItem(rep_name)
            rep_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)

            count_item = QTableWidgetItem(str(len(cluster.all_files)))
            count_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)

            # Max score in scores dictionary
            max_score = max(cluster.scores.values()) if cluster.scores else 100.0
            score_item = QTableWidgetItem(f"{max_score:.1f}%")
            score_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)

            self.clusters_table.setItem(row_idx, 0, id_item)
            self.clusters_table.setItem(row_idx, 1, rep_item)
            self.clusters_table.setItem(row_idx, 2, count_item)
            self.clusters_table.setItem(row_idx, 3, score_item)

    def _on_threshold_slider_changed(self) -> None:
        self.reload_view()

    def _on_cluster_selected(self) -> None:
        """Triggered when a cluster is selected in the master table."""
        selected_items = self.clusters_table.selectedItems()
        if not selected_items:
            return

        cluster_id = selected_items[0].data(Qt.UserRole)
        cluster = next((c for c in self.all_clusters if c.cluster_id == cluster_id), None)
        if not cluster:
            return

        self.selected_cluster = cluster
        self._populate_detail_table(cluster)
        self._load_reference_preview(cluster.all_files[0])

    def _populate_detail_table(self, cluster: SimilarCluster) -> None:
        """Populate file rows for the selected cluster."""
        self.detail_table.setRowCount(0)
        self.selected_file_id = None
        
        # Reset selected preview pane
        self.sel_img_label.clear()
        self.sel_img_label.setText("Select a candidate file to preview")
        self.sel_meta_label.setText("")

        for row_idx, f in enumerate(cluster.all_files):
            self.detail_table.insertRow(row_idx)

            filename = os.path.basename(f.canonical_path)
            fn_item = QTableWidgetItem(filename)
            fn_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            fn_item.setData(Qt.UserRole, f.file_id)
            self.detail_table.setItem(row_idx, 0, fn_item)

            role_item = QTableWidgetItem(f.folder_role or "N/A")
            role_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            self.detail_table.setItem(row_idx, 1, role_item)

            priority_item = QTableWidgetItem(str(f.priority))
            priority_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            self.detail_table.setItem(row_idx, 2, priority_item)

            prot_text = "Yes" if f.is_protected else "No"
            prot_item = QTableWidgetItem(prot_text)
            prot_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            self.detail_table.setItem(row_idx, 3, prot_item)

            # Details: Dimensions, Duration, etc.
            is_vid = f.duration_seconds is not None and f.duration_seconds >= 0.0
            if is_vid:
                detail_text = f"{f.width or 0}x{f.height or 0} | {f.duration_seconds:.1f}s | {f.video_codec or ''}"
            else:
                detail_text = f"{f.width or 0}x{f.height or 0} | {f.camera_model or ''}"
            detail_item = QTableWidgetItem(detail_text)
            detail_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            self.detail_table.setItem(row_idx, 4, detail_item)

            path_item = QTableWidgetItem(f.display_path)
            path_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            path_item.setToolTip(f.canonical_path)
            self.detail_table.setItem(row_idx, 5, path_item)

    def _load_reference_preview(self, file_rec: SimilarCandidateFile) -> None:
        """Load visual preview and metadata for the cluster reference copy."""
        is_vid = file_rec.duration_seconds is not None and file_rec.duration_seconds >= 0.0
        pix = generate_media_thumbnail(file_rec.canonical_path, is_vid)
        if pix:
            self.ref_img_label.setPixmap(pix)
        else:
            self.ref_img_label.clear()
            self.ref_img_label.setText("No Preview Available")

        meta = [
            f"Path: {file_rec.display_path}",
            f"Role: {file_rec.folder_role or 'N/A'} | Priority: {file_rec.priority}",
        ]
        if is_vid:
            meta.append(f"Format: Video | Codec: {file_rec.video_codec} | Duration: {file_rec.duration_seconds:.2f}s")
            meta.append(f"Resolution: {file_rec.width}x{file_rec.height}")
        else:
            meta.append(f"Format: Image | Resolution: {file_rec.width}x{file_rec.height}")
            if file_rec.camera_model:
                meta.append(f"Camera: {file_rec.camera_model}")
            if file_rec.exif_datetime:
                meta.append(f"EXIF Date: {file_rec.exif_datetime}")

        self.ref_meta_label.setText("\n".join(meta))

    def _on_detail_file_selected(self) -> None:
        """Triggered when a candidate row is selected in the details table."""
        selected_items = self.detail_table.selectedItems()
        if not selected_items or not self.selected_cluster:
            return

        row = self.detail_table.row(selected_items[0])
        # Retrieve the selected candidate file ID
        file_id = self.detail_table.item(row, 0).data(Qt.UserRole)
        self.selected_file_id = file_id

        file_rec = next((cf for cf in self.selected_cluster.all_files if cf.file_id == file_id), None)
        if not file_rec:
            return

        # Load candidate preview
        is_vid = file_rec.duration_seconds is not None and file_rec.duration_seconds >= 0.0
        pix = generate_media_thumbnail(file_rec.canonical_path, is_vid)
        if pix:
            self.sel_img_label.setPixmap(pix)
        else:
            self.sel_img_label.clear()
            self.sel_img_label.setText("No Preview Available")

        meta = [
            f"Path: {file_rec.display_path}",
            f"Role: {file_rec.folder_role or 'N/A'} | Priority: {file_rec.priority}",
        ]
        
        # Calculate similarity score with the reference file
        ref_id = self.selected_cluster.all_files[0].file_id
        if ref_id != file_id:
            pair_key = (min(ref_id, file_id), max(ref_id, file_id))
            score = self.selected_cluster.scores.get(pair_key, 0.0)
            meta.append(f"Visual Similarity to Reference: {score:.1f}%")

        if is_vid:
            meta.append(f"Format: Video | Codec: {file_rec.video_codec} | Duration: {file_rec.duration_seconds:.2f}s")
            meta.append(f"Resolution: {file_rec.width}x{file_rec.height}")
        else:
            meta.append(f"Format: Image | Resolution: {file_rec.width}x{file_rec.height}")
            if file_rec.camera_model:
                meta.append(f"Camera: {file_rec.camera_model}")
            if file_rec.exif_datetime:
                meta.append(f"EXIF Date: {file_rec.exif_datetime}")

        self.sel_meta_label.setText("\n".join(meta))

    def _on_detail_context_menu(self, pos: QPoint) -> None:
        """Right-click context menu options."""
        item = self.detail_table.itemAt(pos)
        if not item:
            return

        row = self.detail_table.row(item)
        path_item = self.detail_table.item(row, 5)
        if not path_item:
            return

        file_path = path_item.toolTip()

        menu = QMenu(self)
        open_action = QAction("Open File", self)
        open_action.triggered.connect(lambda: open_file_in_os(file_path))
        menu.addAction(open_action)

        reveal_action = QAction("Reveal in containing folder", self)
        reveal_action.triggered.connect(lambda: reveal_file_in_os(file_path))
        menu.addAction(reveal_action)

        menu.exec(self.detail_table.viewport().mapToGlobal(pos))

    def _on_mark_not_similar(self) -> None:
        """Mark the selected candidate as not similar to the reference file."""
        if not self.selected_cluster or self.selected_file_id is None:
            QMessageBox.warning(self, "No Selection", "Please select a candidate file from the details table first.")
            return

        ref_id = self.selected_cluster.all_files[0].file_id
        sel_id = self.selected_file_id

        if ref_id == sel_id:
            QMessageBox.warning(self, "Invalid Selection", "You cannot mark the reference file as not similar to itself.")
            return

        confirm = QMessageBox.question(
            self,
            "Confirm Ignored Similarity",
            "Are you sure you want to mark this candidate pair as NOT visually similar? This will ignore their visual similarity matching in the future.",
            QMessageBox.Yes | QMessageBox.No
        )
        if confirm != QMessageBox.Yes:
            return

        try:
            # Exclude pair from similar candidates
            self.grouping_engine.ignore_similarity_pair(ref_id, sel_id)
            QMessageBox.information(self, "Success", "Pair marked as not similar. Reloading cluster results.")
            self.reload_view()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Could not ignore similarity pair: {e}")

    def _execute_similarity_action(self, action_type: str) -> None:
        """Validates and runs the backup, trash, or delete action on selected candidate files."""
        if not self.selected_cluster:
            QMessageBox.warning(self, "No Selection", "Please select a cluster first.")
            return

        # Let the user select files by selecting rows in the detail table
        selected_indexes = self.detail_table.selectionModel().selectedRows()
        if not selected_indexes:
            QMessageBox.warning(self, "No Selection", "Please select one or more candidate rows in the details table to act upon.")
            return

        files_to_act = []
        cluster = self.selected_cluster
        
        for idx in selected_indexes:
            row = idx.row()
            file_id = self.detail_table.item(row, 0).data(Qt.UserRole)
            cf = next((f for f in cluster.all_files if f.file_id == file_id), None)
            if cf:
                files_to_act.append(cf)

        # Zero-Keeper Safety Check:
        # Enforce that the user cannot remove all files in the cluster.
        active_ids = {cf.file_id for cf in cluster.all_files}
        act_ids = {cf.file_id for cf in files_to_act}
        
        if len(active_ids - act_ids) == 0:
            QMessageBox.critical(
                self, 
                "Safety Violation", 
                "Zero-Keeper Guard: You cannot delete or backup all copies in a similarity cluster. At least one file must be kept."
            )
            return

        # Confirm before action — detailed and high-friction for delete
        total_size = 0
        for cf in files_to_act:
            try:
                total_size += self.connection.execute(
                    "SELECT size_bytes FROM files WHERE id = ?", (cf.file_id,)
                ).fetchone()["size_bytes"] or 0
            except Exception:
                pass

        if action_type == "delete":
            # High-friction permanent delete (REQ-SAFE-010)
            if not confirm_permanent_delete(
                self,
                file_count=len(files_to_act),
                total_size=total_size,
            ):
                return
        else:
            # Detailed bulk confirmation (REQ-SAFE-011)
            if not show_action_confirmation(
                self,
                action_type=action_type,
                file_count=len(files_to_act),
                total_size=total_size,
                group_count=1,
            ):
                return

        # Run action batch
        actions_list = [{"path": f.canonical_path, "action_type": action_type} for f in files_to_act]
        backup_root = self.main_window.settings.backup_root
        manager = ActionManager(self.connection)

        try:
            manager.execute_action_batch(actions_list, backup_root=backup_root)
            QMessageBox.information(self, "Success", f"Action {action_type} completed successfully.")
            
            # Reload application state
            self.reload_view()
            self.main_window.dashboard_tab.reload_view()
            self.main_window.history_tab.reload_view()
        except ActionValidationError as e:
            QMessageBox.critical(self, "Action Failed", f"Validation check failed: {e}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"An unexpected error occurred: {e}")
