import cv2
from PySide6.QtGui import QImage, QPixmap

def convert_cv_to_qpixmap(cv_img):
    try:
        if len(cv_img.shape) == 2:
            height, width = cv_img.shape; bytes_per_line = width
            q_img = QImage(cv_img.data, width, height, bytes_per_line, QImage.Format_Grayscale8)
        elif len(cv_img.shape) == 3:
            height, width, channel = cv_img.shape; bytes_per_line = 3 * width
            if (cv_img[0,0,0] == cv_img.item(0,0,2)): q_img = QImage(cv_img.data, width, height, bytes_per_line, QImage.Format_RGB888)
            else: q_img = QImage(cv_img.data, width, height, bytes_per_line, QImage.Format_BGR888)
        else: return QPixmap()
        return QPixmap.fromImage(q_img)
    except Exception: return QPixmap()