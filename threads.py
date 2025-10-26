import cv2
from PySide6.QtCore import QThread, Signal, Slot

# --- Thread da Câmera ---
class CameraThread(QThread):
    frame_signal = Signal(object, object)
    def __init__(self):
        super().__init__(); self.is_running = True; self.cap = None
        self.op_name = "Nenhuma"; self.filter_kernel = 5; self.canny_low = 100
        self.canny_high = 200; self.morf_type = "Erosão"; self.morf_kernel = 5
    def run(self):
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened(): print("Erro: Câmera não abriu."); return
        while self.is_running and self.cap.isOpened():
            ret, frame = self.cap.read()
            if not ret: break
            frame = cv2.flip(frame, 1)
            processed, hist = self.apply_filter(frame); self.frame_signal.emit(processed, hist)
        self.cap.release()
    def apply_filter(self, frame):
        hist_data = None; processed_frame = frame
        try:
            if self.op_name == "Conversão: Níveis de Cinza": processed_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            elif self.op_name == "Conversão: Negativo": processed_frame = cv2.bitwise_not(frame)
            elif self.op_name == "Conversão: Binarização (Otsu)": gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY); _, processed_frame = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            elif self.op_name == "Filtro: Suavização (Média)": k = self.filter_kernel; processed_frame = cv2.blur(frame, (k, k))
            elif self.op_name == "Filtro: Suavização (Mediana)": k = self.filter_kernel; processed_frame = cv2.medianBlur(frame, k)
            elif self.op_name == "Detector: Bordas (Canny)":
                low, high = (self.canny_low, self.canny_high) if self.canny_low < self.canny_high else (self.canny_high, self.canny_low)
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY); blurred = cv2.GaussianBlur(gray, (5, 5), 0); processed_frame = cv2.Canny(blurred, low, high)
            elif self.op_name.startswith("Morfologia:"):
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY); _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
                k = self.morf_kernel; kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (k, k)); tipo = self.morf_type
                if tipo == "Erosão": processed_frame = cv2.erode(binary, kernel, iterations=1)
                elif tipo == "Dilatação": processed_frame = cv2.dilate(binary, kernel, iterations=1)
                elif tipo == "Abertura": processed_frame = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)
                elif tipo == "Fechamento": processed_frame = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
            elif self.op_name.startswith("Análise: Histograma"):
                canais = cv2.split(frame); cores = ('b', 'g', 'r'); legendas = ['Azul', 'Verde', 'Vermelho']; hist_data = []
                for (canal, cor) in zip(canais, cores): hist = cv2.calcHist([canal], [0], None, [256], [0, 256]); hist_data.append((hist, cor))
                return frame, (hist_data, legendas)
        except Exception as e: print(f"Erro filtro: {e}"); return frame, None
        return processed_frame, hist_data
    def stop(self): self.is_running = False; self.wait()
    @Slot(str)
    def set_operation(self, name): self.op_name = name
    @Slot(int)
    def set_filter_kernel(self, value): self.filter_kernel = value if value % 2 == 1 else value + 1
    @Slot(int)
    def set_canny_low(self, value): self.canny_low = value
    @Slot(int)
    def set_canny_high(self, value): self.canny_high = value
    @Slot(str)
    def set_morf_type(self, type_name): self.morf_type = type_name
    @Slot(int)
    def set_morf_kernel(self, value): self.morf_kernel = value if value % 2 == 1 else value + 1


# --- THREAD DE PROCESSAMENTO DE VÍDEO ---
class VideoProcessThread(QThread):
    """Thread versátil para Tracking ou Template Matching."""
    
    frame_signal = Signal(object, bool) 
    finished_signal = Signal(str) 
    
    def __init__(self, mode, video_path):
        super().__init__()
        self.mode = mode 
        self.video_path = video_path
        self.is_running = True
        
        self.initial_bbox = None
        
        self.template_img = None
        self.threshold = 0.8
        self.sound_effect = None
        
    def run(self):
        cap = cv2.VideoCapture(self.video_path)
        if not cap.isOpened():
            self.finished_signal.emit("Erro: Não foi possível abrir o vídeo.")
            return

        if self.mode == 'track':
            self.run_tracking(cap)
        elif self.mode == 'detect':
            self.run_detection(cap)
            
        cap.release()
        if self.is_running: 
            self.finished_signal.emit(f"Processamento ({self.mode}) concluído.")
        else:
            self.finished_signal.emit(f"Processamento ({self.mode}) interrompido.")

    def run_tracking(self, cap):
        """Lógica de Rastreamento."""
        
        tracker = cv2.legacy.TrackerKCF_create()
        
        ret, first_frame = cap.read()
        if not ret:
            self.finished_signal.emit("Erro: Não foi possível ler o primeiro frame.")
            return
            
        try:
            tracker.init(first_frame, self.initial_bbox)
        except Exception as e:
            self.finished_signal.emit(f"Erro ao iniciar rastreador. BBox inválido? {e}")
            return
            
        while self.is_running:
            ret, frame = cap.read()
            if not ret:
                break 
            
            success, new_bbox = tracker.update(frame)
            
            if success:
                (x, y, w, h) = [int(v) for v in new_bbox]
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            else:
                cv2.putText(frame, "RASTREAMENTO PERDIDO", (10, 30), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            
            self.frame_signal.emit(frame, success)

    def run_detection(self, cap):
        """Lógica de Template Matching."""
        if self.template_img is None:
            self.finished_signal.emit("Erro: Template não carregado.")
            return
            
        template_gray = cv2.cvtColor(self.template_img, cv2.COLOR_BGR2GRAY)
        w, h = template_gray.shape[::-1]
        
        musica_tocou = False

        while self.is_running:
            ret, frame = cap.read()
            if not ret:
                break 
            
            frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            res = cv2.matchTemplate(frame_gray, template_gray, cv2.TM_CCOEFF_NORMED)
            min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(res)

            found = False
            if max_val >= self.threshold:
                top_left = max_loc
                bottom_right = (top_left[0] + w, top_left[1] + h)
                cv2.rectangle(frame, top_left, bottom_right, (0, 255, 0), 2)
                
                if not musica_tocou and self.sound_effect:
                    self.sound_effect.play()
                    musica_tocou = True
                found = True
            else:
                musica_tocou = False
                
            self.frame_signal.emit(frame, found)

    def stop(self):
        self.is_running = False
        self.wait()