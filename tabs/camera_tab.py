from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, 
    QComboBox, QSlider, QFormLayout, QFrame, QStackedWidget
)
from PySide6.QtCore import Qt, Slot
from widgets import MplCanvas
from threads import CameraThread
from utils import convert_cv_to_qpixmap

class CameraTab(QWidget):
    def __init__(self):
        super().__init__(); self.thread = None; self.main_layout = QHBoxLayout(self); control_widget = QWidget(); control_layout = QVBoxLayout(control_widget); control_widget.setFixedWidth(350)
        control_layout.addWidget(QLabel("<h3>1. Controle da Câmera</h3>")); self.btn_toggle_camera = QPushButton("Iniciar Câmera"); control_layout.addWidget(self.btn_toggle_camera)
        control_layout.addWidget(QLabel("<h3>2. Filtros em Tempo Real</h3>")); self.combo_operacoes = QComboBox()
        self.combo_operacoes.addItems(["Nenhuma", "Conversão: Níveis de Cinza", "Conversão: Negativo", "Conversão: Binarização (Otsu)", "Filtro: Suavização (Média)", "Filtro: Suavização (Mediana)", "Detector: Bordas (Canny)", "Morfologia: Operações", "Análise: Histograma"])
        control_layout.addWidget(self.combo_operacoes); self.create_param_widgets(); control_layout.addWidget(self.param_stack); control_layout.addStretch(); self.main_layout.addWidget(control_widget)
        video_panel_layout = QVBoxLayout(); video_panel_layout.addWidget(QLabel("<h3>Feed da Câmera</h3>")); self.display_stack = QStackedWidget()
        self.label_processada = QLabel("Câmera desligada."); self.label_processada.setAlignment(Qt.AlignCenter); self.label_processada.setMinimumSize(600, 400); self.label_processada.setFrameShape(QFrame.StyledPanel); self.display_stack.addWidget(self.label_processada)
        self.histogram_canvas = MplCanvas(self, width=5, height=4, dpi=100); self.display_stack.addWidget(self.histogram_canvas); video_panel_layout.addWidget(self.display_stack); self.main_layout.addLayout(video_panel_layout, 1)
        self.btn_toggle_camera.clicked.connect(self.slot_toggle_camera); self.combo_operacoes.currentTextChanged.connect(self.slot_update_param_widgets)
    def create_param_widgets(self):
        self.param_stack = QStackedWidget(); self.param_stack.setMinimumHeight(120); self.param_stack.addWidget(QWidget())
        filter_widget = QWidget(); filter_layout = QFormLayout(filter_widget)
        self.slider_kernel_filter = QSlider(Qt.Horizontal); self.slider_kernel_filter.setMinimum(3); self.slider_kernel_filter.setMaximum(31); self.slider_kernel_filter.setSingleStep(2); self.slider_kernel_filter.setValue(5); self.label_kernel_filter_val = QLabel(str(self.slider_kernel_filter.value())); self.slider_kernel_filter.valueChanged.connect(lambda v: self.label_kernel_filter_val.setText(str(self.slider_kernel_filter.value() if v % 2 == 1 else v+1)))
        filter_layout.addRow("Tamanho do Kernel:", self.slider_kernel_filter); filter_layout.addRow("Valor (ímpar):", self.label_kernel_filter_val); self.param_stack.addWidget(filter_widget)
        canny_widget = QWidget(); canny_layout = QFormLayout(canny_widget)
        self.slider_canny_low = QSlider(Qt.Horizontal); self.slider_canny_low.setRange(0, 600); self.slider_canny_low.setValue(100); self.label_canny_low_val = QLabel(str(self.slider_canny_low.value())); self.slider_canny_low.valueChanged.connect(lambda v: self.label_canny_low_val.setText(str(v))); canny_layout.addRow("Limiar Inferior:", self.slider_canny_low); canny_layout.addRow("Valor:", self.label_canny_low_val)
        self.slider_canny_high = QSlider(Qt.Horizontal); self.slider_canny_high.setRange(0, 600); self.slider_canny_high.setValue(200); self.label_canny_high_val = QLabel(str(self.slider_canny_high.value())); self.slider_canny_high.valueChanged.connect(lambda v: self.label_canny_high_val.setText(str(v))); canny_layout.addRow("Limiar Superior:", self.slider_canny_high); canny_layout.addRow("Valor:", self.label_canny_high_val); self.param_stack.addWidget(canny_widget)
        morf_widget = QWidget(); morf_layout = QFormLayout(morf_widget); self.combo_morfologia_tipo = QComboBox(); self.combo_morfologia_tipo.addItems(["Erosão", "Dilatação", "Abertura", "Fechamento"]); morf_layout.addRow("Tipo de Operação:", self.combo_morfologia_tipo)
        self.slider_kernel_morf = QSlider(Qt.Horizontal); self.slider_kernel_morf.setMinimum(3); self.slider_kernel_morf.setMaximum(31); self.slider_kernel_morf.setSingleStep(2); self.slider_kernel_morf.setValue(5); self.label_kernel_morf_val = QLabel(str(self.slider_kernel_morf.value())); self.slider_kernel_morf.valueChanged.connect(lambda v: self.label_kernel_morf_val.setText(str(self.slider_kernel_morf.value() if v % 2 == 1 else v+1))); morf_layout.addRow("Tamanho do Kernel:", self.slider_kernel_morf); morf_layout.addRow("Valor (ímpar):", self.label_kernel_morf_val); self.param_stack.addWidget(morf_widget)
    def slot_update_param_widgets(self):
        op = self.combo_operacoes.currentText()
        if op.startswith("Filtro:"): self.param_stack.setCurrentIndex(1)
        elif op.startswith("Detector:"): self.param_stack.setCurrentIndex(2)
        elif op.startswith("Morfologia:"): self.param_stack.setCurrentIndex(3)
        else: self.param_stack.setCurrentIndex(0)
    @Slot()
    def slot_toggle_camera(self):
        if self.thread is None or not self.thread.isRunning():
            self.thread = CameraThread()
            self.thread.frame_signal.connect(self.slot_update_frame)
            self.combo_operacoes.currentTextChanged.connect(self.thread.set_operation)
            self.slider_kernel_filter.valueChanged.connect(self.thread.set_filter_kernel)
            self.slider_canny_low.valueChanged.connect(self.thread.set_canny_low)
            self.slider_canny_high.valueChanged.connect(self.thread.set_canny_high)
            self.combo_morfologia_tipo.currentTextChanged.connect(self.thread.set_morf_type)
            self.slider_kernel_morf.valueChanged.connect(self.thread.set_morf_kernel)
            self.thread.set_operation(self.combo_operacoes.currentText()); self.thread.set_filter_kernel(self.slider_kernel_filter.value()); self.thread.set_canny_low(self.slider_canny_low.value()); self.thread.set_canny_high(self.slider_canny_high.value()); self.thread.set_morf_type(self.combo_morfologia_tipo.currentText()); self.thread.set_morf_kernel(self.slider_kernel_morf.value())
            self.thread.start(); self.btn_toggle_camera.setText("Parar Câmera")
        else:
            self.thread.stop(); self.thread = None; self.btn_toggle_camera.setText("Iniciar Câmera")
            self.label_processada.setText("Câmera desligada."); self.display_stack.setCurrentIndex(0)
    @Slot(object, object)
    def slot_update_frame(self, frame, hist_data):
        if hist_data is not None:
            self.display_stack.setCurrentIndex(1); self.histogram_canvas.axes.cla(); data, legendas = hist_data
            for (hist, cor), leg in zip(data, legendas): self.histogram_canvas.axes.plot(hist, color=cor, alpha=0.9, label=leg)
            self.histogram_canvas.axes.set_title("Histograma (Tempo Real)"); self.histogram_canvas.axes.set_xlim([0, 256]); self.histogram_canvas.axes.legend(); self.histogram_canvas.draw()
        elif frame is not None:
            self.display_stack.setCurrentIndex(0); pixmap = convert_cv_to_qpixmap(frame)
            self.label_processada.setPixmap(pixmap.scaled(self.label_processada.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
    def stop_camera(self):
        if self.thread: self.thread.stop()