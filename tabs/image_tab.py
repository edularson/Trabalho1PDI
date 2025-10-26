import cv2
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, 
    QComboBox, QSlider, QFileDialog, QTextEdit, QFormLayout, 
    QFrame, QStackedWidget
)
from PySide6.QtCore import Qt
from widgets import MplCanvas
from utils import convert_cv_to_qpixmap
from processing_logic import gui_calcular_metricas, gui_contar_objetos

class ImageProcessorTab(QWidget):
    def __init__(self):
        super().__init__(); self.imagem_original_bgr = None; self.main_layout = QHBoxLayout(self)
        self.create_control_panel(); self.create_image_panel(); self.connect_signals()
        self.slot_update_param_widgets()
    def create_control_panel(self):
        control_widget = QWidget(); control_layout = QVBoxLayout(control_widget); control_widget.setFixedWidth(350)
        control_layout.addWidget(QLabel("<h3>1. Aquisição de Imagem</h3>"))
        self.btn_load_image = QPushButton("Carregar Imagem de Arquivo"); control_layout.addWidget(self.btn_load_image)
        control_layout.addWidget(QLabel("<h3>2. Filtros e Conversões</h3>"))
        self.combo_operacoes = QComboBox()
        self.combo_operacoes.addItems(["Nenhuma", "Conversão: Níveis de Cinza", "Conversão: Negativo", "Conversão: Binarização (Otsu)", "Filtro: Suavização (Média)", "Filtro: Suavização (Mediana)", "Detector: Bordas (Canny)", "Morfologia: Operações", "Análise: Histograma"])
        control_layout.addWidget(self.combo_operacoes)
        self.create_param_widgets(); control_layout.addWidget(self.param_stack)
        control_layout.addWidget(QLabel("<h3>3. Análises de Imagem</h3>"))
        self.btn_metricas = QPushButton("Calcular Métricas"); self.btn_contagem = QPushButton("Contar Objetos")
        control_layout.addWidget(self.btn_metricas); control_layout.addWidget(self.btn_contagem)
        control_layout.addWidget(QLabel("<b>Resultados da Análise:</b>"))
        self.text_resultados = QTextEdit(); self.text_resultados.setReadOnly(True); self.text_resultados.setPlaceholderText("Os resultados da análise aparecerão aqui..."); self.text_resultados.setFixedHeight(150)
        control_layout.addWidget(self.text_resultados); control_layout.addStretch(); self.main_layout.addWidget(control_widget)
    def create_param_widgets(self):
        self.param_stack = QStackedWidget(); self.param_stack.setMinimumHeight(120); self.param_stack.addWidget(QWidget())
        filter_widget = QWidget(); filter_layout = QFormLayout(filter_widget)
        self.slider_kernel_filter = QSlider(Qt.Horizontal); self.slider_kernel_filter.setMinimum(3); self.slider_kernel_filter.setMaximum(31); self.slider_kernel_filter.setSingleStep(2); self.slider_kernel_filter.setValue(5)
        self.label_kernel_filter_val = QLabel(str(self.slider_kernel_filter.value())); self.slider_kernel_filter.valueChanged.connect(lambda v: self.label_kernel_filter_val.setText(str(self.slider_kernel_filter.value() if v % 2 == 1 else v+1)))
        filter_layout.addRow("Tamanho do Kernel:", self.slider_kernel_filter); filter_layout.addRow("Valor (ímpar):", self.label_kernel_filter_val); self.param_stack.addWidget(filter_widget)
        canny_widget = QWidget(); canny_layout = QFormLayout(canny_widget)
        self.slider_canny_low = QSlider(Qt.Horizontal); self.slider_canny_low.setRange(0, 600); self.slider_canny_low.setValue(100); self.label_canny_low_val = QLabel(str(self.slider_canny_low.value())); self.slider_canny_low.valueChanged.connect(lambda v: self.label_canny_low_val.setText(str(v)))
        canny_layout.addRow("Limiar Inferior:", self.slider_canny_low); canny_layout.addRow("Valor:", self.label_canny_low_val)
        self.slider_canny_high = QSlider(Qt.Horizontal); self.slider_canny_high.setRange(0, 600); self.slider_canny_high.setValue(200); self.label_canny_high_val = QLabel(str(self.slider_canny_high.value())); self.slider_canny_high.valueChanged.connect(lambda v: self.label_canny_high_val.setText(str(v)))
        canny_layout.addRow("Limiar Superior:", self.slider_canny_high); canny_layout.addRow("Valor:", self.label_canny_high_val); self.param_stack.addWidget(canny_widget)
        morf_widget = QWidget(); morf_layout = QFormLayout(morf_widget)
        self.combo_morfologia_tipo = QComboBox(); self.combo_morfologia_tipo.addItems(["Erosão", "Dilatação", "Abertura", "Fechamento"]); morf_layout.addRow("Tipo de Operação:", self.combo_morfologia_tipo)
        self.slider_kernel_morf = QSlider(Qt.Horizontal); self.slider_kernel_morf.setMinimum(3); self.slider_kernel_morf.setMaximum(31); self.slider_kernel_morf.setSingleStep(2); self.slider_kernel_morf.setValue(5); self.label_kernel_morf_val = QLabel(str(self.slider_kernel_morf.value())); self.slider_kernel_morf.valueChanged.connect(lambda v: self.label_kernel_morf_val.setText(str(self.slider_kernel_morf.value() if v % 2 == 1 else v+1)))
        morf_layout.addRow("Tamanho do Kernel:", self.slider_kernel_morf); morf_layout.addRow("Valor (ímpar):", self.label_kernel_morf_val); self.param_stack.addWidget(morf_widget)
    def create_image_panel(self):
        image_widget = QWidget(); image_layout = QHBoxLayout(image_widget); col1_layout = QVBoxLayout(); col1_layout.addWidget(QLabel("<h3>Imagem Original</h3>"))
        self.label_original = QLabel("Carregue uma imagem..."); self.label_original.setAlignment(Qt.AlignCenter); self.label_original.setMinimumSize(400, 400); self.label_original.setFrameShape(QFrame.StyledPanel); col1_layout.addWidget(self.label_original)
        col2_layout = QVBoxLayout(); col2_layout.addWidget(QLabel("<h3>Imagem Processada</h3>")); self.display_stack = QStackedWidget()
        self.label_processada = QLabel("O resultado aparecerá aqui..."); self.label_processada.setAlignment(Qt.AlignCenter); self.label_processada.setMinimumSize(400, 400); self.label_processada.setFrameShape(QFrame.StyledPanel); self.display_stack.addWidget(self.label_processada)
        self.histogram_canvas = MplCanvas(self, width=5, height=4, dpi=100); self.display_stack.addWidget(self.histogram_canvas); col2_layout.addWidget(self.display_stack); image_layout.addLayout(col1_layout, 1); image_layout.addLayout(col2_layout, 1); self.main_layout.addWidget(image_widget)
    def connect_signals(self):
        self.btn_load_image.clicked.connect(self.slot_load_image); self.btn_metricas.clicked.connect(self.slot_run_metricas); self.btn_contagem.clicked.connect(self.slot_run_contagem)
        self.combo_operacoes.currentTextChanged.connect(self.slot_update_param_widgets); self.combo_operacoes.currentTextChanged.connect(self.slot_process_image)
        self.slider_kernel_filter.valueChanged.connect(self.slot_process_image); self.slider_canny_low.valueChanged.connect(self.slot_process_image); self.slider_canny_high.valueChanged.connect(self.slot_process_image)
        self.combo_morfologia_tipo.currentTextChanged.connect(self.slot_process_image); self.slider_kernel_morf.valueChanged.connect(self.slot_process_image)
    def resizeEvent(self, event): super().resizeEvent(event); self.slot_display_original_image(); self.slot_process_image()
    def slot_load_image(self):
        arquivo, _ = QFileDialog.getOpenFileName(self, "Escolher Imagem", "", "Imagens (*.png *.jpg *.jpeg *.bmp)")
        if arquivo:
            self.imagem_original_bgr = cv2.imread(arquivo)
            if self.imagem_original_bgr is not None: self.slot_display_original_image(); self.label_processada.clear(); self.text_resultados.clear(); self.combo_operacoes.setCurrentIndex(0) 
            else: self.text_resultados.setHtml("<font color='red'>Erro: Não foi possível carregar a imagem.</font>")
    def slot_display_original_image(self):
        if self.imagem_original_bgr is not None: pixmap = convert_cv_to_qpixmap(self.imagem_original_bgr); self.label_original.setPixmap(pixmap.scaled(self.label_original.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
    def slot_update_param_widgets(self):
        op = self.combo_operacoes.currentText()
        if op.startswith("Filtro:"): self.param_stack.setCurrentIndex(1)
        elif op.startswith("Detector:"): self.param_stack.setCurrentIndex(2)
        elif op.startswith("Morfologia:"): self.param_stack.setCurrentIndex(3)
        else: self.param_stack.setCurrentIndex(0)
    def slot_process_image(self, _=None):
        if self.imagem_original_bgr is None: return 
        op = self.combo_operacoes.currentText(); img = self.imagem_original_bgr.copy(); res = None; self.display_stack.setCurrentIndex(0) 
        try:
            if op == "Nenhuma": self.label_processada.clear(); self.text_resultados.clear(); return
            elif op == "Conversão: Níveis de Cinza": res = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            elif op == "Conversão: Negativo": res = cv2.bitwise_not(img)
            elif op == "Conversão: Binarização (Otsu)": gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY); _, res = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            elif op == "Filtro: Suavização (Média)": k = self.slider_kernel_filter.value(); k = k if k%2==1 else k+1; res = cv2.blur(img, (k, k))
            elif op == "Filtro: Suavização (Mediana)": k = self.slider_kernel_filter.value(); k = k if k%2==1 else k+1; res = cv2.medianBlur(img, k)
            elif op == "Detector: Bordas (Canny)": low, high = (self.slider_canny_low.value(), self.slider_canny_high.value()); low, high = (low, high) if low < high else (high, low); gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY); blurred = cv2.GaussianBlur(gray, (5, 5), 0); res = cv2.Canny(blurred, low, high)
            elif op.startswith("Morfologia:"): 
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY); _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU); k = self.slider_kernel_morf.value(); k = k if k%2==1 else k+1; kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (k, k)); tipo = self.combo_morfologia_tipo.currentText()
                if tipo == "Erosão": res = cv2.erode(binary, kernel, iterations=1)
                elif tipo == "Dilatação": res = cv2.dilate(binary, kernel, iterations=1)
                elif tipo == "Abertura": res = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)
                elif tipo == "Fechamento": res = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
            elif op.startswith("Análise: Histograma"): 
                self.display_stack.setCurrentIndex(1); self.histogram_canvas.axes.cla(); canais = cv2.split(img); cores = ('b', 'g', 'r'); legendas = ['Azul', 'Verde', 'Vermelho'];
                for (canal, cor, leg) in zip(canais, cores, legendas): hist = cv2.calcHist([canal], [0], None, [256], [0, 256]); self.histogram_canvas.axes.plot(hist, color=cor, alpha=0.9, label=leg)
                self.histogram_canvas.axes.set_title("Histograma Colorido (R-G-B)"); self.histogram_canvas.axes.set_xlabel("Nível"); self.histogram_canvas.axes.set_ylabel("Pixels"); self.histogram_canvas.axes.set_xlim([0, 256]); self.histogram_canvas.axes.legend(); self.histogram_canvas.draw(); self.text_resultados.setText(f"Resultado: {op}"); return
        except Exception as e: print(f"Erro processar: {e}"); self.text_resultados.setHtml(f"<font color='red'>Erro ao processar {op}.</font>")
        if res is not None: pixmap = convert_cv_to_qpixmap(res); self.label_processada.setPixmap(pixmap.scaled(self.label_processada.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)); self.text_resultados.setText(f"Resultado: {op}")
    def slot_run_metricas(self):
        if self.imagem_original_bgr is None: self.text_resultados.setHtml("<font color='red'>Carregue imagem.</font>"); return
        total, img_res, detalhes = gui_calcular_metricas(self.imagem_original_bgr.copy()); self.display_stack.setCurrentIndex(0); pixmap = convert_cv_to_qpixmap(img_res)
        self.label_processada.setPixmap(pixmap.scaled(self.label_processada.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)); self.text_resultados.setHtml(f"{total}<br>{'<br>'.join(detalhes)}")
    def slot_run_contagem(self):
        if self.imagem_original_bgr is None: self.text_resultados.setHtml("<font color='red'>Carregue imagem.</font>"); return
        total_string = gui_contar_objetos(self.imagem_original_bgr.copy()); self.text_resultados.setHtml(total_string)
        self.display_stack.setCurrentIndex(0); self.label_processada.setText("Contagem não altera exibição.")