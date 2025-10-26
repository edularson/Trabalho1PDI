from PySide6.QtWidgets import QLabel, QSizePolicy
from PySide6.QtGui import QPixmap, QPainter, QPen, QMouseEvent
from PySide6.QtCore import Qt, Signal, QRect, QPoint
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure

# --- Widget Canvas do Matplotlib ---
class MplCanvas(FigureCanvasQTAgg):
    def __init__(self, parent=None, width=5, height=4, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi); self.axes = self.fig.add_subplot(111)
        super(MplCanvas, self).__init__(self.fig)

# --- WIDGET DE SELEÇÃO (Cropper) ---
class QCropperLabel(QLabel):
    """Um QLabel customizado que permite desenhar um retângulo de seleção."""
    
    # Sinal que emite o BBox (QRect) nas coordenadas DA IMAGEM
    bbox_selected = Signal(QRect)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.original_pixmap = QPixmap()
        self.selection_rect = QRect()
        self.start_point = QPoint()
        self.end_point = QPoint()
        self.is_drawing = False
        
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumSize(400, 300)
        self.setMouseTracking(True) 

    def setPixmap(self, pixmap):
        """Armazena o pixmap original e atualiza a exibição."""
        self.original_pixmap = pixmap
        self.selection_rect = QRect() # Reseta a seleção
        self.update() # Dispara o paintEvent

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            self.start_point = event.position().toPoint()
            self.selection_rect = QRect(self.start_point, self.start_point) 
            self.is_drawing = True
            self.update()

    def mouseMoveEvent(self, event: QMouseEvent):
        if self.is_drawing:
            self.end_point = event.position().toPoint()
            self.selection_rect = QRect(self.start_point, self.end_point).normalized()
            self.update() 

    def mouseReleaseEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton and self.is_drawing:
            self.is_drawing = False
            self.end_point = event.position().toPoint()
            self.selection_rect = QRect(self.start_point, self.end_point).normalized()
            self.update()
            self.bbox_selected.emit(self.get_original_bbox())

    def paintEvent(self, event):
        """Desenha a imagem escalonada e o retângulo de seleção."""
        if self.original_pixmap.isNull():
            super().paintEvent(event) 
            return

        painter = QPainter(self)
        target_rect = self.rect()
        pixmap_scaled = self.original_pixmap.scaled(target_rect.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        img_rect = pixmap_scaled.rect()
        img_rect.moveCenter(target_rect.center())
        painter.drawPixmap(img_rect, pixmap_scaled)
        
        if not self.selection_rect.isNull() and not self.selection_rect.isEmpty():
            pen = QPen(Qt.green, 2, Qt.SolidLine)
            painter.setPen(pen)
            painter.drawRect(self.selection_rect)

    def get_original_bbox(self):
        """Converte as coordenadas do widget para as coordenadas da imagem original."""
        if self.original_pixmap.isNull() or self.selection_rect.isNull() or self.selection_rect.isEmpty():
            return QRect()
            
        target_rect = self.rect()
        pixmap_scaled = self.original_pixmap.scaled(target_rect.size(), Qt.KeepAspectRatio)
        img_rect = pixmap_scaled.rect()
        img_rect.moveCenter(target_rect.center())

        widget_x1 = self.selection_rect.left()
        widget_y1 = self.selection_rect.top()
        widget_x2 = self.selection_rect.right()
        widget_y2 = self.selection_rect.bottom()
        
        scale_w = pixmap_scaled.width() / self.original_pixmap.width()
        scale_h = pixmap_scaled.height() / self.original_pixmap.height()
        
        if scale_w == 0 or scale_h == 0:
            return QRect()

        orig_x1 = (widget_x1 - img_rect.left()) / scale_w
        orig_y1 = (widget_y1 - img_rect.top()) / scale_h
        orig_x2 = (widget_x2 - img_rect.left()) / scale_w
        orig_y2 = (widget_y2 - img_rect.top()) / scale_h
        
        orig_x1 = max(0, min(orig_x1, self.original_pixmap.width()))
        orig_y1 = max(0, min(orig_y1, self.original_pixmap.height()))
        orig_x2 = max(0, min(orig_x2, self.original_pixmap.width()))
        orig_y2 = max(0, min(orig_y2, self.original_pixmap.height()))

        return QRect(int(orig_x1), int(orig_y1), int(orig_x2 - orig_x1), int(orig_y2 - orig_y1))