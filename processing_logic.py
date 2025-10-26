import cv2
import numpy as np
from collections import deque

def gui_calcular_metricas(imagem_bgr):
    gray_image = cv2.cvtColor(imagem_bgr, cv2.COLOR_BGR2GRAY)
    _, binary_image = cv2.threshold(gray_image, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    contours, _ = cv2.findContours(binary_image.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    output_image = imagem_bgr.copy()
    resultados_texto = []
    total_validos = 0
    for i, c in enumerate(contours):
        area = cv2.contourArea(c)
        if area < 10: continue
        total_validos += 1
        perimetro = cv2.arcLength(c, True)
        diametro = np.sqrt(4 * area / np.pi)
        cv2.drawContours(output_image, [c], -1, (0, 255, 0), 2)
        M = cv2.moments(c)
        if M["m00"] > 0: cX, cY = int(M["m10"] / M["m00"]), int(M["m01"] / M["m00"])
        else: cX, cY = c[0][0] 
        cv2.putText(output_image, f"#{total_validos}", (cX - 20, cY), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        resultados_texto.append(f"<b>Objeto #{total_validos}</b>: A: {area:.2f}px, P: {perimetro:.2f}px")
    output_image_rgb = cv2.cvtColor(output_image, cv2.COLOR_BGR2RGB)
    total_encontrados = f"<b>Total de objetos: {total_validos}</b>"
    return total_encontrados, output_image_rgb, resultados_texto

def gui_contar_objetos(imagem_bgr):
    gray_image = cv2.cvtColor(imagem_bgr, cv2.COLOR_BGR2GRAY)
    _, binary_image = cv2.threshold(gray_image, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    altura, largura = binary_image.shape
    visitado = np.zeros((altura, largura), dtype=bool)
    contador_objetos = 0
    fila = deque()
    for y in range(altura):
        for x in range(largura):
            if binary_image[y, x] == 255 and not visitado[y, x]:
                tamanho_regiao = 0; fila.append((x, y)); visitado[y, x] = True 
                while fila:
                    px, py = fila.popleft(); tamanho_regiao += 1 
                    for dy in [-1, 0, 1]:
                        for dx in [-1, 0, 1]:
                            if dx == 0 and dy == 0: continue 
                            viz_x, viz_y = px + dx, py + dy
                            if 0 <= viz_x < largura and 0 <= viz_y < altura:
                                if binary_image[viz_y, viz_x] == 255 and not visitado[viz_y, viz_x]:
                                    visitado[viz_y, viz_x] = True; fila.append((viz_x, viz_y)) 
                if tamanho_regiao > 10: contador_objetos += 1
    return f"<b>Total de objetos (Crescimento de Região): {contador_objetos}</b>"