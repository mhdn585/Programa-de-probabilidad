#!/usr/bin/env python3

import sys
import time
import random
import signal
import threading
from datetime import datetime

from PyQt5.QtWidgets import QApplication, QMainWindow, QWidget
from PyQt5.QtGui import QPainter, QPen, QFont, QColor
from PyQt5.QtCore import QTimer, QRect, QPointF, Qt

fondos_iniciales = 1000.0
porcentaje_operacion = 0.1
porcentaje_acierto = 30
tiempo_entre_operacion = 10
relacion_riesgo_beneficio = 3
tipo_operacion = 0
ventana_en_tiempo_real = True

COLOR_VERDE = "\033[1;32m"
COLOR_ROJO = "\033[1;31m"
COLOR_BLANCO = "\033[0;37m"
COLOR_RESET = "\033[0m"

ejecutando = True
mutex_estadisticas = threading.Lock()
total_operaciones = 0
operaciones_ganadas = 0
operaciones_perdidas = 0
balance_actual = 0.0
balance_maximo = 0.0
drawdown_actual = 0.0
drawdown_maximo = 0.0
racha_actual = 0
ultima_ganadora = False
primera_operacion = True

historial_balance = []


def manejador_sigint(signum, frame):
    global ejecutando
    ejecutando = False


def obtener_tipo_operacion():
    if tipo_operacion == 0:
        tipo_elegido = random.randint(0, 1)
    elif tipo_operacion == 1:
        tipo_elegido = 0
    else:
        tipo_elegido = 1

    if tipo_elegido == 0:
        return "Compra"
    else:
        return "Venta "


def actualizar_estadisticas_grafica(es_ganadora):
    global balance_maximo, drawdown_actual, drawdown_maximo
    global racha_actual, primera_operacion

    with mutex_estadisticas:
        if balance_actual > balance_maximo:
            balance_maximo = balance_actual

        if balance_maximo > 0.0:
            drawdown_actual = ((balance_maximo - balance_actual) / balance_maximo) * 100.0

            if drawdown_actual > drawdown_maximo:
                drawdown_maximo = drawdown_actual

        if primera_operacion:
            racha_actual = 1 if es_ganadora else -1
            primera_operacion = False
        else:
            if es_ganadora:
                if racha_actual > 0:
                    racha_actual += 1
                else:
                    racha_actual = 1
            else:
                if racha_actual < 0:
                    racha_actual -= 1
                else:
                    racha_actual = -1

        historial_balance.append(balance_actual)


class VentanaGrafica(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Bot de Trading - Estadisticas")
        self.resize(800, 600)
        self.setMinimumSize(400, 300)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(100)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        painter.fillRect(self.rect(), Qt.white)

        w = self.width()
        h = self.height()

        margen_izq = 80
        margen_der = 30
        margen_sup = 30
        margen_inf = 50

        area_grafico_alto = int((h - margen_sup - margen_inf) * 0.60)
        area_grafico = QRect(margen_izq, margen_sup, w - margen_izq - margen_der, area_grafico_alto)

        area_indicadores_y = margen_sup + area_grafico_alto + 10
        area_indicadores_alto = h - area_indicadores_y - 10
        area_indicadores = QRect(margen_izq, area_indicadores_y, w - margen_izq - margen_der, area_indicadores_alto)

        self.dibujar_curva_balance(painter, area_grafico)
        self.dibujar_indicadores(painter, area_indicadores)

    def dibujar_curva_balance(self, painter, area):
        with mutex_estadisticas:
            historial_local = list(historial_balance)

        painter.setPen(QPen(Qt.black, 1))
        painter.drawRect(area)

        painter.setPen(Qt.black)
        font_titulo = QFont("Arial", 10, QFont.Bold)
        painter.setFont(font_titulo)
        painter.drawText(area.left() + 10, area.top() - 5, "Curva de Balance")

        if not historial_local:
            return

        min_balance = min(historial_local)
        max_balance = max(historial_local)

        rango = max_balance - min_balance
        if rango == 0.0:
            rango = 1.0
        min_balance -= rango * 0.1
        max_balance += rango * 0.1

        num_puntos = len(historial_local)

        y_inicial = area.bottom() - int(((fondos_iniciales - min_balance) / (max_balance - min_balance)) * area.height())
        y_inicial = int(y_inicial)
        painter.setPen(QPen(Qt.gray, 1, Qt.DashLine))
        painter.drawLine(area.left(), y_inicial, area.right(), y_inicial)
        painter.drawText(area.left() - 75, y_inicial + 5, f"{fondos_iniciales:.2f}")

        painter.setPen(QPen(Qt.black, 2))
        painter.drawLine(area.left(), area.bottom(), area.right(), area.bottom())
        painter.drawLine(area.left(), area.top(), area.left(), area.bottom())

        font_ejes = QFont("Arial", 8)
        painter.setFont(font_ejes)

        painter.drawText(area.left() - 75, area.top() + 10, f"{max_balance:.2f}")
        painter.drawText(area.left() - 75, area.bottom() - 5, f"{min_balance:.2f}")
        painter.save()
        painter.translate(area.left() - 20, area.center().y())
        painter.rotate(-90)
        painter.drawText(-20, 0, "Balance (USD)")
        painter.restore()

        painter.drawText(area.right() - 30, area.bottom() + 20, str(num_puntos))
        painter.drawText(area.left() + 10, area.bottom() + 20, "0")
        painter.drawText(area.center().x() - 20, area.bottom() + 20, "Operaciones")

        if num_puntos > 1:
            pen_curva = QPen()
            balance_final = historial_local[-1]
            if balance_final >= fondos_iniciales:
                pen_curva.setColor(QColor(0, 180, 0))
            else:
                pen_curva.setColor(QColor(220, 0, 0))
            pen_curva.setWidth(2)
            painter.setPen(pen_curva)

            for i in range(1, num_puntos):
                x1 = area.left() + ((i - 1) / (num_puntos - 1)) * area.width()
                y1 = area.bottom() - ((historial_local[i - 1] - min_balance) / (max_balance - min_balance)) * area.height()
                x2 = area.left() + (i / (num_puntos - 1)) * area.width()
                y2 = area.bottom() - ((historial_local[i] - min_balance) / (max_balance - min_balance)) * area.height()

                painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))

    def dibujar_indicadores(self, painter, area):
        with mutex_estadisticas:
            total_ops_copy = total_operaciones
            ops_ganadas_copy = operaciones_ganadas
            balance_copy = balance_actual
            drawdown_copy = drawdown_actual
            racha_copy = racha_actual

        painter.setPen(QPen(Qt.black, 1))
        painter.drawRect(area)

        font_titulo = QFont("Arial", 10, QFont.Bold)
        painter.setFont(font_titulo)
        painter.setPen(Qt.black)
        painter.drawText(area.left() + 10, area.top() + 20, "Indicadores de Rendimiento")

        porcentaje_acierto_real = 0.0
        if total_ops_copy > 0:
            porcentaje_acierto_real = (ops_ganadas_copy / total_ops_copy) * 100.0

        rendimiento_neto = balance_copy - fondos_iniciales
        rendimiento_porcentaje = (rendimiento_neto / fondos_iniciales * 100.0) if fondos_iniciales > 0 else 0.0

        font_indicadores = QFont("Arial", 9)
        painter.setFont(font_indicadores)

        x_izq = area.left() + 20
        x_der = area.left() + area.width() // 2 + 20
        y = area.top() + 50
        espacio = 25

        painter.setPen(Qt.black)
        painter.drawText(x_izq, y, "Balance actual:")
        color_balance = QColor(0, 150, 0) if rendimiento_neto >= 0 else QColor(200, 0, 0)
        painter.setPen(color_balance)
        painter.drawText(x_izq + 150, y, f"{balance_copy:.2f} USD")

        painter.setPen(Qt.black)
        painter.drawText(x_izq, y + espacio, "Rendimiento neto:")
        color_rendimiento = QColor(0, 150, 0) if rendimiento_neto >= 0 else QColor(200, 0, 0)
        painter.setPen(color_rendimiento)
        painter.drawText(x_izq + 150, y + espacio, f"{rendimiento_neto:.2f} USD ({rendimiento_porcentaje:.2f}%)")

        painter.setPen(Qt.black)
        painter.drawText(x_izq, y + espacio * 2, "Total operaciones:")
        painter.setPen(Qt.black)
        painter.drawText(x_izq + 150, y + espacio * 2, str(total_ops_copy))

        painter.setPen(Qt.black)
        painter.drawText(x_der, y, "% Acierto real:")
        color_acierto = QColor(0, 150, 0) if porcentaje_acierto_real >= porcentaje_acierto else QColor(200, 0, 0)
        painter.setPen(color_acierto)
        painter.drawText(x_der + 150, y, f"{porcentaje_acierto_real:.2f}%")

        painter.setPen(Qt.black)
        painter.drawText(x_der, y + espacio, "Drawdown actual:")
        color_drawdown = QColor(200, 0, 0) if drawdown_copy > 5.0 else QColor(0, 150, 0)
        painter.setPen(color_drawdown)
        painter.drawText(x_der + 150, y + espacio, f"{drawdown_copy:.2f}%")

        painter.setPen(Qt.black)
        painter.drawText(x_der, y + espacio * 2, "Racha actual:")
        if racha_copy > 0:
            painter.setPen(QColor(0, 150, 0))
            painter.drawText(x_der + 150, y + espacio * 2, f"+{racha_copy} ganancias")
        elif racha_copy < 0:
            painter.setPen(QColor(200, 0, 0))
            painter.drawText(x_der + 150, y + espacio * 2, f"{racha_copy} perdidas")
        else:
            painter.setPen(Qt.black)
            painter.drawText(x_der + 150, y + espacio * 2, "0")


def mostrar_reporte(tiempo_inicio):
    tiempo_fin = time.time()
    duracion = tiempo_fin - tiempo_inicio

    with mutex_estadisticas:
        total_ops_copy = total_operaciones
        ops_ganadas_copy = operaciones_ganadas
        ops_perdidas_copy = operaciones_perdidas
        balance_copy = balance_actual
        drawdown_max_copy = drawdown_maximo

    rendimiento_neto = balance_copy - fondos_iniciales
    rendimiento_porcentaje = (rendimiento_neto / fondos_iniciales * 100.0) if fondos_iniciales > 0 else 0.0
    porcentaje_acierto_real = 0.0

    if total_ops_copy > 0:
        porcentaje_acierto_real = (ops_ganadas_copy / total_ops_copy) * 100.0

    ops_por_segundo = total_ops_copy / duracion if duracion > 0.0 else 0.0

    if tipo_operacion == 0:
        modo_operacion = "Aleatorio (Compra/Venta)"
    elif tipo_operacion == 1:
        modo_operacion = "Solo Compra"
    else:
        modo_operacion = "Solo Venta"

    print()
    print(COLOR_BLANCO)
    print("----------------------------------------------------------------------")
    print("REPORTE FINAL")
    print("----------------------------------------------------------------------")
    print(f"Balance inicial:            {fondos_iniciales:>12.2f} USD")
    print(f"Balance final:              {balance_copy:>12.2f} USD")
    signo_porcentaje = "+" if rendimiento_porcentaje >= 0 else ""
    print(f"Rendimiento neto:           {rendimiento_neto:>12.2f} USD ({signo_porcentaje}{rendimiento_porcentaje:.2f}%)")
    print()
    print(f"Total de operaciones:       {total_ops_copy:>12}")
    pct_ganadas = (ops_ganadas_copy / total_ops_copy * 100.0) if total_ops_copy > 0 else 0.0
    pct_perdidas = (ops_perdidas_copy / total_ops_copy * 100.0) if total_ops_copy > 0 else 0.0
    print(f"  Ganadas:                  {ops_ganadas_copy:>12} ({pct_ganadas:>7.2f}%)")
    print(f"  Perdidas:                 {ops_perdidas_copy:>12} ({pct_perdidas:>7.2f}%)")
    print()
    print(f"Porcentaje de acierto real: {porcentaje_acierto_real:>11.2f}%")
    print(f"Porcentaje de acierto conf: {porcentaje_acierto:>11.2f}%")
    print(f"Relacion riesgo/beneficio:  1:{relacion_riesgo_beneficio}")
    print(f"Modo de operacion:          {modo_operacion}")
    print(f"Drawdown maximo:            {drawdown_max_copy:>11.2f}%")
    print()
    print(f"Tiempo total de ejecucion:  {duracion:>12.2f} segundos")
    print(f"Operaciones por segundo:    {ops_por_segundo:>12.2f}")
    print("----------------------------------------------------------------------")

    if balance_copy <= 0.0:
        print("EL BOT HA QUEBRADO: Balance agotado.")
    else:
        print("Ejecucion detenida por el usuario (Ctrl+C).")
    print(COLOR_RESET)


def main():
    global balance_actual, balance_maximo, historial_balance
    global total_operaciones, operaciones_ganadas, operaciones_perdidas

    app = QApplication(sys.argv)

    signal.signal(signal.SIGINT, manejador_sigint)

    balance_actual = fondos_iniciales
    balance_maximo = fondos_iniciales

    with mutex_estadisticas:
        historial_balance.append(balance_actual)

    if fondos_iniciales <= 0.0:
        print("ERROR: fondos_iniciales debe ser mayor que 0", file=sys.stderr)
        return 1
    if porcentaje_operacion <= 0.0 or porcentaje_operacion > 100.0:
        print("ERROR: porcentaje_operacion debe estar entre 0 y 100", file=sys.stderr)
        return 1
    if porcentaje_acierto < 0.0 or porcentaje_acierto > 100.0:
        print("ERROR: porcentaje_acierto debe estar entre 0 y 100", file=sys.stderr)
        return 1
    if tiempo_entre_operacion < 0:
        print("ERROR: tiempo_entre_operacion no puede ser negativo", file=sys.stderr)
        return 1
    if relacion_riesgo_beneficio < 1 or relacion_riesgo_beneficio > 9:
        print("ERROR: relacion_riesgo_beneficio debe estar entre 1 y 9", file=sys.stderr)
        return 1
    if tipo_operacion < 0 or tipo_operacion > 2:
        print("ERROR: tipo_operacion debe ser 0, 1 o 2", file=sys.stderr)
        return 1

    tiempo_inicio = time.time()

    print(f"{COLOR_BLANCO}Bot de operaciones financieras iniciado.{COLOR_RESET}")
    print(f"{COLOR_BLANCO}Balance inicial: ${balance_actual:.2f} USD{COLOR_RESET}")

    if ventana_en_tiempo_real:
        print(f"{COLOR_BLANCO}Ventana grafica: EN VIVO{COLOR_RESET}")
    else:
        print(f"{COLOR_BLANCO}Ventana grafica: AL FINALIZAR{COLOR_RESET}")

    print(f"{COLOR_BLANCO}Pulse Ctrl+C para detener y ver el reporte.{COLOR_RESET}")
    print()

    ventana_grafica = None
    if ventana_en_tiempo_real:
        ventana_grafica = VentanaGrafica()
        ventana_grafica.show()

    while ejecutando and balance_actual > 0.0:
        if ventana_en_tiempo_real and ventana_grafica:
            app.processEvents()

        cantidad_arriesgada = balance_actual * (porcentaje_operacion / 100.0)

        probabilidad = random.uniform(0.0, 100.0)
        es_ganadora = probabilidad < porcentaje_acierto

        if es_ganadora:
            resultado = cantidad_arriesgada * relacion_riesgo_beneficio
            tipo_resultado = "GANANCIA"
            color_resultado = COLOR_VERDE
            operaciones_ganadas += 1
        else:
            resultado = -cantidad_arriesgada
            tipo_resultado = "PERDIDA "
            color_resultado = COLOR_ROJO
            operaciones_perdidas += 1

        balance_actual += resultado
        total_operaciones += 1

        actualizar_estadisticas_grafica(es_ganadora)

        tipo_op = obtener_tipo_operacion()

        signo = "+" if es_ganadora else "-"
        resultado_abs = resultado if es_ganadora else -resultado
        print(f"{COLOR_BLANCO}Op #{total_operaciones:>7} | "
              f"{tipo_op} | "
              f"R:{porcentaje_operacion:>5.2f}% | "
              f"{signo}${cantidad_arriesgada:>9.2f} USD | "
              f"{color_resultado}{tipo_resultado} "
              f"{signo}${resultado_abs:>9.2f} USD"
              f"{COLOR_BLANCO} | Balance: ${balance_actual:>11.2f} USD{COLOR_RESET}")

        time.sleep(tiempo_entre_operacion / 1000.0)

    mostrar_reporte(tiempo_inicio)

    if not ventana_en_tiempo_real:
        ventana_grafica = VentanaGrafica()
        ventana_grafica.show()
        print(f"{COLOR_BLANCO}\nVentana grafica abierta. Cierrela para terminar el programa.{COLOR_RESET}")
        app.exec_()
    else:
        if ventana_grafica:
            print(f"{COLOR_BLANCO}\nBot detenido. Cierre la ventana grafica para terminar el programa.{COLOR_RESET}")
            app.exec_()

    return 0


if __name__ == "__main__":
    sys.exit(main())