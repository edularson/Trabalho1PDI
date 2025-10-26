import os
import cv2
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, 
    QSlider, QFileDialog, QTextEdit, QFormLayout, 
    QFrame, QStackedWidget, QTabWidget
)
# --- ESTA É A LINHA CORRIGIDA ---
from PySide6.QtCore import Slot, QUrl, QRect, Qt
# --- FIM DA CORREÇÃO ---
from PySide6.QtMultimedia import QSoundEffect

from widgets import QCropperLabel
from threads import VideoProcessThread
from utils import convert_cv_to_qpixmap

class VideoFileTab(QWidget):
    """Aba para Rastreamento e Detecção."""
    
    def __init__(self):
        super().__init__()
        self.video_path = None
        self.template_img = None
        self.sound_file_path = None
        self.sound_effect = QSoundEffect()
        self.initial_bbox_rect = None
        self.video_thread = None

        main_layout = QHBoxLayout(self)

        # --- Painel de Controle ---
        control_widget = QWidget()
        control_layout = QVBoxLayout(control_widget)
        control_widget.setFixedWidth(350)
        
        control_layout.addWidget(QLabel("<h3>1. Arquivos</h3>"))
        self.btn_load_video = QPushButton("Carregar Vídeo")
        self.label_video_file = QLabel("Nenhum vídeo carregado.")
        control_layout.addWidget(self.btn_load_video)
        control_layout.addWidget(self.label_video_file)
        
        mode_tabs = QTabWidget()
        
        # --- Aba de Rastreamento ---
        track_widget = QWidget()
        track_layout = QVBoxLayout(track_widget)
        track_layout.addWidget(QLabel("<b>Rastreamento (Tracking)</b>"))
        track_layout.addWidget(QLabel("<i>Instruções: Carregue um vídeo.\nDesenhe um retângulo no frame inicial e clique 'Iniciar'.</i>"))
        self.btn_start_tracking = QPushButton("Iniciar Rastreamento")
        track_layout.addWidget(self.btn_start_tracking)
        mode_tabs.addTab(track_widget, "Rastreamento")
        
        # --- Aba de Detecção ---
        detect_widget = QWidget()
        detect_layout = QFormLayout(detect_widget)
        detect_layout.addWidget(QLabel("<b>Detecção (Template Matching)</b>"))
        self.btn_load_template = QPushButton("Carregar Template")
        self.label_template_file = QLabel("Nenhum template.")
        detect_layout.addRow(self.btn_load_template, self.label_template_file)
        
        self.btn_load_sound = QPushButton("Carregar Áudio")
        self.label_sound_file = QLabel("Nenhum áudio.")
        detect_layout.addRow(self.btn_load_sound, self.label_sound_file)
        
        self.slider_threshold = QSlider(Qt.Horizontal) # Agora 'Qt' é reconhecido
        self.slider_threshold.setRange(10, 95) # 0.10 a 0.95
        self.slider_threshold.setValue(80) # 0.80
        self.label_threshold = QLabel(f"{self.slider_threshold.value() / 100.0:.2f}")
        self.slider_threshold.valueChanged.connect(lambda v: self.label_threshold.setText(f"{v / 100.0:.2f}"))
        detect_layout.addRow("Limiar de Confiança:", self.slider_threshold)
        detect_layout.addRow("Valor:", self.label_threshold)
        
        self.btn_start_detection = QPushButton("Iniciar Detecção")
        detect_layout.addRow(self.btn_start_detection)
        mode_tabs.addTab(detect_widget, "Detecção")
        
        control_layout.addWidget(mode_tabs)
        
        self.btn_stop_processing = QPushButton("Parar Processamento")
        self.btn_stop_processing.setEnabled(False)
        control_layout.addWidget(self.btn_stop_processing)
        
        self.label_status = QTextEdit()
        self.label_status.setReadOnly(True)
        self.label_status.setPlaceholderText("O status do processamento aparecerá aqui...")
        self.label_status.setFixedHeight(100)
        control_layout.addWidget(QLabel("<b>Status:</b>"))
        control_layout.addWidget(self.label_status)
        
        control_layout.addStretch()
        main_layout.addWidget(control_widget)

        # --- Painel de Vídeo (Cropper e Player) ---
        video_panel_layout = QVBoxLayout()
        video_panel_layout.addWidget(QLabel("<h3>Visualizador</h3>"))
        
        self.video_stack = QStackedWidget()
        
        self.cropper_label = QCropperLabel()
        self.cropper_label.setText("Carregue um vídeo para selecionar a área de rastreio.")
        self.video_stack.addWidget(self.cropper_label)
        
        self.player_label = QLabel("O vídeo processado aparecerá aqui.")
        self.player_label.setAlignment(Qt.AlignCenter)
        self.player_label.setFrameShape(QFrame.StyledPanel)
        self.video_stack.addWidget(self.player_label)
        
        video_panel_layout.addWidget(self.video_stack)
        main_layout.addLayout(video_panel_layout, 1)

        # --- Conectar Sinais ---
        self.btn_load_video.clicked.connect(self.slot_load_video)
        self.cropper_label.bbox_selected.connect(self.slot_bbox_selected)
        
        self.btn_load_template.clicked.connect(self.slot_load_template)
        self.btn_load_sound.clicked.connect(self.slot_load_sound)
        
        self.btn_start_tracking.clicked.connect(self.slot_start_tracking)
        self.btn_start_detection.clicked.connect(self.slot_start_detection)
        self.btn_stop_processing.clicked.connect(self.stop_processing)

    @Slot()
    def slot_load_video(self):
        self.stop_processing() 
        path, _ = QFileDialog.getOpenFileName(self, "Escolher Vídeo", "", "Vídeos (*.mp4 *.avi *.mov)")
        if path:
            self.video_path = path
            self.label_video_file.setText(os.path.basename(path))
            self.label_status.setText(f"Vídeo '{os.path.basename(path)}' carregado.")
            
            cap = cv2.VideoCapture(self.video_path)
            ret, first_frame = cap.read()
            cap.release()
            
            if ret:
                pixmap = convert_cv_to_qpixmap(first_frame)
                self.cropper_label.setPixmap(pixmap)
                self.video_stack.setCurrentWidget(self.cropper_label)
            else:
                self.label_status.append("<font color='red'>Erro: Não foi possível ler o primeiro frame do vídeo.</font>")
                self.video_path = None

    @Slot(QRect)
    def slot_bbox_selected(self, bbox):
        self.initial_bbox_rect = (bbox.x(), bbox.y(), bbox.width(), bbox.height())
        self.label_status.append(f"Área de rastreio selecionada: {self.initial_bbox_rect}")
        
    @Slot()
    def slot_load_template(self):
        path, _ = QFileDialog.getOpenFileName(self, "Escolher Template", "", "Imagens (*.png *.jpg *.jpeg)")
        if path:
            self.template_img = cv2.imread(path)
            if self.template_img is not None:
                self.label_template_file.setText(os.path.basename(path))
            else:
                self.label_template_file.setText("Erro ao ler.")
                
    @Slot()
    def slot_load_sound(self):
        filter = "Áudio Suportado (*.wav *.mp3);;Áudio WAV (*.wav);;Áudio MP3 (*.mp3);;Todos os Arquivos (*)"
        path, _ = QFileDialog.getOpenFileName(self, "Escolher Áudio", "", filter)
        
        if path:
            self.sound_file_path = path
            self.sound_effect.setSource(QUrl.fromLocalFile(path))
            
            if self.sound_effect.status() == QSoundEffect.Error:
                 self.label_sound_file.setText("Erro ao carregar!")
                 self.label_status.append(
                     "<font color='orange'><b>Aviso de Áudio:</b> Ocorreu um erro ao carregar "
                     f"'{os.path.basename(path)}'. O formato pode não ser suportado. "
                     "<b>Tente usar um arquivo .wav para garantir a compatibilidade.</b></font>"
                 )
            else:
                self.label_sound_file.setText(os.path.basename(path))
                self.label_status.append(f"Áudio '{os.path.basename(path)}' carregado.")
                self.sound_effect.setVolume(1.0)

    @Slot()
    def slot_start_tracking(self):
        if self.video_thread and self.video_thread.isRunning():
            self.label_status.append("Outro processamento já está em execução."); return
        if not self.video_path:
            self.label_status.setText("Erro: Carregue um vídeo primeiro."); return
        if not self.initial_bbox_rect:
            self.label_status.setText("Erro: Selecione uma área para rastrear primeiro."); return
            
        self.video_stack.setCurrentWidget(self.player_label)
        self.player_label.setText("Iniciando rastreamento...")
        self.btn_stop_processing.setEnabled(True)
        
        self.video_thread = VideoProcessThread(mode='track', video_path=self.video_path)
        self.video_thread.initial_bbox = self.initial_bbox_rect
        
        self.video_thread.frame_signal.connect(self.slot_update_video_frame)
        self.video_thread.finished_signal.connect(self.slot_processing_finished)
        self.video_thread.start()
        
    @Slot()
    def slot_start_detection(self):
        if self.video_thread and self.video_thread.isRunning():
            self.label_status.append("Outro processamento já está em execução."); return
        if not self.video_path:
            self.label_status.setText("Erro: Carregue um vídeo primeiro."); return
        if self.template_img is None:
            self.label_status.setText("Erro: Carregue um template primeiro."); return
        if not self.sound_file_path:
            self.label_status.setText("Aviso: Áudio não carregado. A detecção ocorrerá sem som.")
            
        self.video_stack.setCurrentWidget(self.player_label)
        self.player_label.setText("Iniciando detecção...")
        self.btn_stop_processing.setEnabled(True)

        self.video_thread = VideoProcessThread(mode='detect', video_path=self.video_path)
        self.video_thread.template_img = self.template_img
        self.video_thread.threshold = self.slider_threshold.value() / 100.0
        self.video_thread.sound_effect = self.sound_effect
        
        self.video_thread.frame_signal.connect(self.slot_update_video_frame)
        self.video_thread.finished_signal.connect(self.slot_processing_finished)
        self.video_thread.start()
        
    @Slot(object, bool)
    def slot_update_video_frame(self, frame, status_flag):
        pixmap = convert_cv_to_qpixmap(frame)
        self.player_label.setPixmap(pixmap.scaled(
            self.player_label.size(), 
            Qt.KeepAspectRatio, 
            Qt.SmoothTransformation
        ))
        
    @Slot(str)
    def slot_processing_finished(self, message):
        self.label_status.append(message)
        self.video_thread = None
        self.btn_stop_processing.setEnabled(False)
        self.video_stack.setCurrentWidget(self.cropper_label) 
        self.cropper_label.setText("Processamento concluído. Carregue um novo vídeo ou selecione nova área.")

    def stop_processing(self):
        if self.video_thread and self.video_thread.isRunning():
            self.video_thread.stop()
            self.label_status.append("Processamento interrompido pelo usuário.")
            self.btn_stop_processing.setEnabled(False)