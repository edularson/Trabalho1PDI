from PySide6.QtWidgets import QMainWindow, QTabWidget
from tabs.image_tab import ImageProcessorTab
from tabs.camera_tab import CameraTab
from tabs.video_tab import VideoFileTab

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Trabalho Prático de PDI (PySide6)")
        self.setGeometry(100, 100, 1400, 800)
        
        self.tabs = QTabWidget()
        
        self.image_tab = ImageProcessorTab()
        self.tabs.addTab(self.image_tab, "Processador de Imagem")
        
        self.camera_tab = CameraTab()
        self.tabs.addTab(self.camera_tab, "Câmera em Tempo Real")
        
        self.video_tab = VideoFileTab()
        self.tabs.addTab(self.video_tab, "Processador de Vídeo")
        
        self.setCentralWidget(self.tabs)

    def closeEvent(self, event):
        """Garante que todas as threads parem ao fechar a janela."""
        self.camera_tab.stop_camera()
        self.video_tab.stop_processing()
        event.accept()