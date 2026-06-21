#!/usr/bin/env python3

import sys
import time
import random
import threading
import tkinter as tk
from tkinter import ttk

fondos_iniciales = 1000.0
porcentaje_operacion = 10.0
porcentaje_acierto = 30.0
tiempo_entre_operacion = 10
relacion_riesgo_beneficio = 3
tipo_operacion = 0

ejecutando = False
mutex_estadisticas = threading.Lock()
total_operaciones = 0
operaciones_ganadas = 0
operaciones_perdidas = 0
balance_actual = 0.0
balance_maximo = 0.0
drawdown_actual = 0.0
drawdown_maximo = 0.0
racha_actual = 0
primera_operacion = True
historial_balance = []

class AplicacionTrading:
    def __init__(self, root):
        self.root = root
        self.root.title("Bot de Trading - Simulador")
        self.root.geometry("1000x750")
        self.root.minsize(800, 600)

        self.hilo_simulacion = None
        self.ejecutando = False

        self.crear_widgets()

    def crear_widgets(self):
        self.frame_principal = ttk.Frame(self.root)
        self.frame_principal.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.frame_config = ttk.LabelFrame(self.frame_principal, text="Configuracion")
        self.frame_config.pack(fill=tk.X, pady=(0, 10))

        self.frame_parametros = ttk.Frame(self.frame_config)
        self.frame_parametros.pack(fill=tk.X, padx=10, pady=10)

        columna1 = ttk.Frame(self.frame_parametros)
        columna1.pack(side=tk.LEFT, fill=tk.X, expand=True)

        columna2 = ttk.Frame(self.frame_parametros)
        columna2.pack(side=tk.LEFT, fill=tk.X, expand=True)

        columna3 = ttk.Frame(self.frame_parametros)
        columna3.pack(side=tk.LEFT, fill=tk.X, expand=True)

        ttk.Label(columna1, text="Capital inicial (USD):").pack(anchor=tk.W)
        self.entry_capital = ttk.Entry(columna1, width=15)
        self.entry_capital.insert(0, str(fondos_iniciales))
        self.entry_capital.pack(anchor=tk.W, pady=(0, 5))

        ttk.Label(columna1, text="Riesgo por operacion (%):").pack(anchor=tk.W)
        self.entry_riesgo = ttk.Entry(columna1, width=15)
        self.entry_riesgo.insert(0, str(porcentaje_operacion))
        self.entry_riesgo.pack(anchor=tk.W, pady=(0, 5))

        ttk.Label(columna2, text="Probabilidad de acierto (%):").pack(anchor=tk.W)
        self.entry_acierto = ttk.Entry(columna2, width=15)
        self.entry_acierto.insert(0, str(porcentaje_acierto))
        self.entry_acierto.pack(anchor=tk.W, pady=(0, 5))

        ttk.Label(columna2, text="Tiempo entre ops (ms):").pack(anchor=tk.W)
        self.entry_tiempo = ttk.Entry(columna2, width=15)
        self.entry_tiempo.insert(0, str(tiempo_entre_operacion))
        self.entry_tiempo.pack(anchor=tk.W, pady=(0, 5))

        ttk.Label(columna3, text="Relacion riesgo/beneficio:").pack(anchor=tk.W)
        self.entry_rr = ttk.Entry(columna3, width=15)
        self.entry_rr.insert(0, str(relacion_riesgo_beneficio))
        self.entry_rr.pack(anchor=tk.W, pady=(0, 5))

        ttk.Label(columna3, text="Tipo de operacion:").pack(anchor=tk.W)
        self.combo_tipo = ttk.Combobox(columna3, values=["Aleatorio", "Solo Compra", "Solo Venta"], width=13, state="readonly")
        self.combo_tipo.current(0)
        self.combo_tipo.pack(anchor=tk.W, pady=(0, 5))

        self.frame_botones = ttk.Frame(self.frame_config)
        self.frame_botones.pack(fill=tk.X, padx=10, pady=(0, 10))

        self.boton_iniciar = ttk.Button(self.frame_botones, text="Iniciar Simulacion", command=self.iniciar_simulacion)
        self.boton_iniciar.pack(side=tk.LEFT, padx=5)

        self.boton_detener = ttk.Button(self.frame_botones, text="Detener Simulacion", command=self.detener_simulacion, state=tk.DISABLED)
        self.boton_detener.pack(side=tk.LEFT, padx=5)

        self.boton_limpiar = ttk.Button(self.frame_botones, text="Limpiar Datos", command=self.limpiar_datos)
        self.boton_limpiar.pack(side=tk.LEFT, padx=5)

        self.label_estado = ttk.Label(self.frame_botones, text="Detenido", foreground="red")
        self.label_estado.pack(side=tk.LEFT, padx=20)

        self.frame_grafico = ttk.LabelFrame(self.frame_principal, text="Curva de Balance")
        self.frame_grafico.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        self.canvas = tk.Canvas(self.frame_grafico, bg="white", highlightthickness=1, highlightbackground="#cccccc")
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.canvas.bind("<Configure>", self.on_canvas_resize)

        self.frame_indicadores = ttk.LabelFrame(self.frame_principal, text="Indicadores de Rendimiento")
        self.frame_indicadores.pack(fill=tk.X, pady=(0, 10))

        self.frame_izquierda = ttk.Frame(self.frame_indicadores)
        self.frame_izquierda.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=5)

        self.frame_derecha = ttk.Frame(self.frame_indicadores)
        self.frame_derecha.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=5)

        self.label_balance = ttk.Label(self.frame_izquierda, text="Balance actual: 0.00 USD", font=("Arial", 10))
        self.label_balance.pack(anchor=tk.W, pady=2)

        self.label_rendimiento = ttk.Label(self.frame_izquierda, text="Rendimiento neto: 0.00 USD (0.00%)", font=("Arial", 10))
        self.label_rendimiento.pack(anchor=tk.W, pady=2)

        self.label_total_ops = ttk.Label(self.frame_izquierda, text="Total operaciones: 0", font=("Arial", 10))
        self.label_total_ops.pack(anchor=tk.W, pady=2)

        self.label_acierto = ttk.Label(self.frame_derecha, text="% Acierto real: 0.00%", font=("Arial", 10))
        self.label_acierto.pack(anchor=tk.W, pady=2)

        self.label_drawdown = ttk.Label(self.frame_derecha, text="Drawdown actual: 0.00%", font=("Arial", 10))
        self.label_drawdown.pack(anchor=tk.W, pady=2)

        self.label_racha = ttk.Label(self.frame_derecha, text="Racha actual: 0", font=("Arial", 10))
        self.label_racha.pack(anchor=tk.W, pady=2)

        self.label_drawdown_max = ttk.Label(self.frame_derecha, text="Drawdown maximo: 0.00%", font=("Arial", 10))
        self.label_drawdown_max.pack(anchor=tk.W, pady=2)

        self.frame_log = ttk.LabelFrame(self.frame_principal, text="Log de Operaciones")
        self.frame_log.pack(fill=tk.BOTH, expand=True)

        self.text_log = tk.Text(self.frame_log, height=8, font=("Courier", 9))
        self.text_log.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        scroll_log = ttk.Scrollbar(self.text_log)
        scroll_log.pack(side=tk.RIGHT, fill=tk.Y)
        self.text_log.config(yscrollcommand=scroll_log.set)
        scroll_log.config(command=self.text_log.yview)

        self.text_log.config(state=tk.DISABLED)

    def on_canvas_resize(self, event):
        with mutex_estadisticas:
            historial_local = list(historial_balance)
        self.dibujar_curva_balance(historial_local)

    def iniciar_simulacion(self):
        global fondos_iniciales, porcentaje_operacion, porcentaje_acierto
        global tiempo_entre_operacion, relacion_riesgo_beneficio, tipo_operacion
        global balance_actual, balance_maximo, historial_balance
        global total_operaciones, operaciones_ganadas, operaciones_perdidas
        global ejecutando

        try:
            fondos_iniciales = float(self.entry_capital.get())
            porcentaje_operacion = float(self.entry_riesgo.get())
            porcentaje_acierto = float(self.entry_acierto.get())
            tiempo_entre_operacion = int(self.entry_tiempo.get())
            relacion_riesgo_beneficio = int(self.entry_rr.get())
            tipo_operacion = self.combo_tipo.current()
        except ValueError:
            self.label_estado.config(text="Error en parametros", foreground="red")
            return

        if fondos_iniciales <= 0:
            self.label_estado.config(text="Capital debe ser > 0", foreground="red")
            return
        if porcentaje_operacion <= 0 or porcentaje_operacion > 100:
            self.label_estado.config(text="Riesgo entre 0 y 100", foreground="red")
            return
        if porcentaje_acierto < 0 or porcentaje_acierto > 100:
            self.label_estado.config(text="Acierto entre 0 y 100", foreground="red")
            return
        if tiempo_entre_operacion < 0:
            self.label_estado.config(text="Tiempo no negativo", foreground="red")
            return
        if relacion_riesgo_beneficio < 1 or relacion_riesgo_beneficio > 9:
            self.label_estado.config(text="RR entre 1 y 9", foreground="red")
            return

        with mutex_estadisticas:
            balance_actual = fondos_iniciales
            balance_maximo = fondos_iniciales
            total_operaciones = 0
            operaciones_ganadas = 0
            operaciones_perdidas = 0
            historial_balance = [fondos_iniciales]
            drawdown_actual = 0.0
            drawdown_maximo = 0.0
            racha_actual = 0
            primera_operacion = True

        self.text_log.config(state=tk.NORMAL)
        self.text_log.delete(1.0, tk.END)
        self.text_log.config(state=tk.DISABLED)

        self.ejecutando = True
        ejecutando = True

        self.boton_iniciar.config(state=tk.DISABLED)
        self.boton_detener.config(state=tk.NORMAL)
        self.boton_limpiar.config(state=tk.DISABLED)
        self.label_estado.config(text="Ejecutando...", foreground="green")

        self.actualizar_interfaz()

        self.hilo_simulacion = threading.Thread(target=self.ejecutar_simulacion, daemon=True)
        self.hilo_simulacion.start()

    def detener_simulacion(self):
        global ejecutando
        ejecutando = False
        self.ejecutando = False
        self.label_estado.config(text="Deteniendo...", foreground="orange")

    def limpiar_datos(self):
        global balance_actual, balance_maximo, historial_balance
        global total_operaciones, operaciones_ganadas, operaciones_perdidas
        global drawdown_actual, drawdown_maximo, racha_actual, primera_operacion

        with mutex_estadisticas:
            balance_actual = 0.0
            balance_maximo = 0.0
            historial_balance = []
            total_operaciones = 0
            operaciones_ganadas = 0
            operaciones_perdidas = 0
            drawdown_actual = 0.0
            drawdown_maximo = 0.0
            racha_actual = 0
            primera_operacion = True

        self.text_log.config(state=tk.NORMAL)
        self.text_log.delete(1.0, tk.END)
        self.text_log.config(state=tk.DISABLED)

        self.label_balance.config(text="Balance actual: 0.00 USD", foreground="black")
        self.label_rendimiento.config(text="Rendimiento neto: 0.00 USD (0.00%)", foreground="black")
        self.label_total_ops.config(text="Total operaciones: 0")
        self.label_acierto.config(text="% Acierto real: 0.00%", foreground="black")
        self.label_drawdown.config(text="Drawdown actual: 0.00%", foreground="black")
        self.label_racha.config(text="Racha actual: 0", foreground="black")
        self.label_drawdown_max.config(text="Drawdown maximo: 0.00%", foreground="black")

        self.canvas.delete("all")

        self.label_estado.config(text="Detenido", foreground="red")

    def obtener_tipo_operacion(self):
        tipo = tipo_operacion
        if tipo == 0:
            tipo_elegido = random.randint(0, 1)
        elif tipo == 1:
            tipo_elegido = 0
        else:
            tipo_elegido = 1

        return "Compra" if tipo_elegido == 0 else "Venta"

    def actualizar_estadisticas(self, es_ganadora):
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

    def ejecutar_simulacion(self):
        global balance_actual, total_operaciones, operaciones_ganadas, operaciones_perdidas
        global ejecutando

        while ejecutando and balance_actual > 0.0:
            cantidad_arriesgada = balance_actual * (porcentaje_operacion / 100.0)

            probabilidad = random.uniform(0.0, 100.0)
            es_ganadora = probabilidad < porcentaje_acierto

            if es_ganadora:
                resultado = cantidad_arriesgada * relacion_riesgo_beneficio
                operaciones_ganadas += 1
            else:
                resultado = -cantidad_arriesgada
                operaciones_perdidas += 1

            balance_actual += resultado
            total_operaciones += 1

            self.actualizar_estadisticas(es_ganadora)

            tipo_op = self.obtener_tipo_operacion()
            signo = "+" if es_ganadora else "-"
            resultado_abs = resultado if es_ganadora else -resultado
            tipo_res = "GANANCIA" if es_ganadora else "PERDIDA"

            mensaje = f"Op #{total_operaciones:>7} | {tipo_op} | R:{porcentaje_operacion:>5.2f}% | {signo}${cantidad_arriesgada:>9.2f} | {tipo_res} {signo}${resultado_abs:>9.2f} | Balance: ${balance_actual:>11.2f}\n"

            self.root.after(0, lambda m=mensaje, g=es_ganadora: self.agregar_log(m, g))

            time.sleep(tiempo_entre_operacion / 1000.0)

        if balance_actual <= 0.0:
            self.root.after(0, lambda: self.label_estado.config(text="QUEBRO", foreground="red"))

        self.root.after(0, self.finalizar_simulacion)

    def agregar_log(self, mensaje, es_ganadora):
        self.text_log.config(state=tk.NORMAL)
        tag = "ganancia" if es_ganadora else "perdida"
        if tag == "ganancia":
            self.text_log.insert(tk.END, mensaje, ("ganancia",))
        else:
            self.text_log.insert(tk.END, mensaje, ("perdida",))
        self.text_log.see(tk.END)
        self.text_log.config(state=tk.DISABLED)

        self.text_log.tag_config("ganancia", foreground="green")
        self.text_log.tag_config("perdida", foreground="red")

    def finalizar_simulacion(self):
        self.ejecutando = False
        ejecutando = False
        self.boton_iniciar.config(state=tk.NORMAL)
        self.boton_detener.config(state=tk.DISABLED)
        self.boton_limpiar.config(state=tk.NORMAL)

        if balance_actual <= 0.0:
            self.label_estado.config(text="QUEBRO - Balance agotado", foreground="red")
        else:
            self.label_estado.config(text="Detenido", foreground="red")

        self.mostrar_reporte_final()

    def mostrar_reporte_final(self):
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

        mensaje = "\n" + "=" * 70 + "\n"
        mensaje += "REPORTE FINAL\n"
        mensaje += "=" * 70 + "\n"
        mensaje += f"Balance inicial: {fondos_iniciales:>12.2f} USD\n"
        mensaje += f"Balance final:   {balance_copy:>12.2f} USD\n"
        signo = "+" if rendimiento_porcentaje >= 0 else ""
        mensaje += f"Rendimiento:     {rendimiento_neto:>12.2f} USD ({signo}{rendimiento_porcentaje:.2f}%)\n"
        mensaje += "-" * 70 + "\n"
        mensaje += f"Total ops:       {total_ops_copy:>12}\n"
        pct_g = (ops_ganadas_copy / total_ops_copy * 100.0) if total_ops_copy > 0 else 0.0
        pct_p = (ops_perdidas_copy / total_ops_copy * 100.0) if total_ops_copy > 0 else 0.0
        mensaje += f"  Ganadas:       {ops_ganadas_copy:>12} ({pct_g:>7.2f}%)\n"
        mensaje += f"  Perdidas:      {ops_perdidas_copy:>12} ({pct_p:>7.2f}%)\n"
        mensaje += "-" * 70 + "\n"
        mensaje += f"% Acierto real:  {porcentaje_acierto_real:>11.2f}%\n"
        mensaje += f"% Acierto conf:  {porcentaje_acierto:>11.2f}%\n"
        mensaje += f"RR:              1:{relacion_riesgo_beneficio}\n"
        mensaje += f"Drawdown max:    {drawdown_max_copy:>11.2f}%\n"
        mensaje += "=" * 70 + "\n"

        if balance_copy <= 0.0:
            mensaje += "EL BOT HA QUEBRADO: Balance agotado.\n"
        else:
            mensaje += "Simulacion detenida.\n"

        self.agregar_log(mensaje, True)

    def actualizar_interfaz(self):
        if not self.ejecutando and not ejecutando:
            return

        with mutex_estadisticas:
            total_ops_copy = total_operaciones
            ops_ganadas_copy = operaciones_ganadas
            balance_copy = balance_actual
            drawdown_copy = drawdown_actual
            drawdown_max_copy = drawdown_maximo
            racha_copy = racha_actual
            historial_local = list(historial_balance)

        porcentaje_acierto_real = 0.0
        if total_ops_copy > 0:
            porcentaje_acierto_real = (ops_ganadas_copy / total_ops_copy) * 100.0

        rendimiento_neto = balance_copy - fondos_iniciales
        rendimiento_porcentaje = (rendimiento_neto / fondos_iniciales * 100.0) if fondos_iniciales > 0 else 0.0

        color_balance = "green" if rendimiento_neto >= 0 else "red"
        self.label_balance.config(text=f"Balance actual: {balance_copy:.2f} USD", foreground=color_balance)
        self.label_rendimiento.config(
            text=f"Rendimiento neto: {rendimiento_neto:.2f} USD ({rendimiento_porcentaje:.2f}%)",
            foreground=color_balance
        )

        self.label_total_ops.config(text=f"Total operaciones: {total_ops_copy}")

        color_acierto = "green" if porcentaje_acierto_real >= porcentaje_acierto else "red"
        self.label_acierto.config(text=f"% Acierto real: {porcentaje_acierto_real:.2f}%", foreground=color_acierto)

        color_drawdown = "red" if drawdown_copy > 5.0 else "green"
        self.label_drawdown.config(text=f"Drawdown actual: {drawdown_copy:.2f}%", foreground=color_drawdown)

        if racha_copy > 0:
            self.label_racha.config(text=f"Racha actual: +{racha_copy} ganancias", foreground="green")
        elif racha_copy < 0:
            self.label_racha.config(text=f"Racha actual: {racha_copy} perdidas", foreground="red")
        else:
            self.label_racha.config(text="Racha actual: 0", foreground="black")

        color_ddmax = "red" if drawdown_max_copy > 10.0 else "orange" if drawdown_max_copy > 5.0 else "green"
        self.label_drawdown_max.config(text=f"Drawdown maximo: {drawdown_max_copy:.2f}%", foreground=color_ddmax)

        self.dibujar_curva_balance(historial_local)

        if self.ejecutando or ejecutando:
            self.root.after(100, self.actualizar_interfaz)

    def dibujar_curva_balance(self, historial_local):
        self.canvas.delete("all")

        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()

        if w < 20 or h < 20:
            return

        margen_izq = 70
        margen_der = 30
        margen_sup = 30
        margen_inf = 40

        area_ancho = w - margen_izq - margen_der
        area_alto = h - margen_sup - margen_inf

        if area_ancho < 20 or area_alto < 20:
            return

        self.canvas.create_rectangle(margen_izq, margen_sup, margen_izq + area_ancho, margen_sup + area_alto, outline="#666666", width=1)

        self.canvas.create_text(margen_izq + 10, margen_sup - 5, text="Curva de Balance", anchor="nw", font=("Arial", 10, "bold"))

        if not historial_local or len(historial_local) < 2:
            self.canvas.create_text(margen_izq + area_ancho // 2, margen_sup + area_alto // 2, text="Sin datos", font=("Arial", 12), fill="gray")
            return

        min_balance = min(historial_local)
        max_balance = max(historial_local)

        rango = max_balance - min_balance
        if rango == 0.0:
            rango = 1.0
        min_balance -= rango * 0.1
        max_balance += rango * 0.1

        num_puntos = len(historial_local)

        if fondos_iniciales >= min_balance and fondos_iniciales <= max_balance:
            y_inicial = margen_sup + area_alto - int(((fondos_iniciales - min_balance) / (max_balance - min_balance)) * area_alto)
            self.canvas.create_line(margen_izq, y_inicial, margen_izq + area_ancho, y_inicial, fill="#aaaaaa", dash=(4, 4))
            self.canvas.create_text(margen_izq - 5, y_inicial, text=f"{fondos_iniciales:.0f}", anchor="e", font=("Arial", 8), fill="#666666")

        self.canvas.create_line(margen_izq, margen_sup + area_alto, margen_izq + area_ancho, margen_sup + area_alto, fill="#333333", width=1)
        self.canvas.create_line(margen_izq, margen_sup, margen_izq, margen_sup + area_alto, fill="#333333", width=1)

        self.canvas.create_text(margen_izq - 5, margen_sup + 5, text=f"{max_balance:.0f}", anchor="ne", font=("Arial", 8))
        self.canvas.create_text(margen_izq - 5, margen_sup + area_alto - 5, text=f"{min_balance:.0f}", anchor="se", font=("Arial", 8))

        self.canvas.create_text(margen_izq - 25, margen_sup + area_alto // 2, text="Balance (USD)", angle=90, font=("Arial", 9))

        if num_puntos > 1:
            self.canvas.create_text(margen_izq + area_ancho - 30, margen_sup + area_alto + 15, text=str(num_puntos), font=("Arial", 8))
            self.canvas.create_text(margen_izq + 10, margen_sup + area_alto + 15, text="0", font=("Arial", 8))
            self.canvas.create_text(margen_izq + area_ancho // 2, margen_sup + area_alto + 15, text="Operaciones", font=("Arial", 8))

        balance_final = historial_local[-1]
        color_curva = "#00aa00" if balance_final >= fondos_iniciales else "#cc0000"

        puntos = []
        for i in range(num_puntos):
            x = margen_izq + (i / (num_puntos - 1)) * area_ancho
            y = margen_sup + area_alto - ((historial_local[i] - min_balance) / (max_balance - min_balance)) * area_alto
            puntos.append((x, y))

        for i in range(len(puntos) - 1):
            self.canvas.create_line(puntos[i][0], puntos[i][1], puntos[i + 1][0], puntos[i + 1][1], fill=color_curva, width=2)

        if num_puntos > 0:
            x_ultimo = puntos[-1][0]
            y_ultimo = puntos[-1][1]
            self.canvas.create_oval(x_ultimo - 4, y_ultimo - 4, x_ultimo + 4, y_ultimo + 4, fill=color_curva, outline=color_curva)

def main():
    root = tk.Tk()
    app = AplicacionTrading(root)

    def on_closing():
        global ejecutando
        ejecutando = False
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()
    return 0

if __name__ == "__main__":
    sys.exit(main())