import numpy as np
import tkinter as tk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from tkinter import Label

def InterfazGrafica1(xDis_list, yValores_list, area):
    # Calcular promedios de cada columna del array 'area'
    promedios = np.mean(area, axis=0)

    root = tk.Tk()
    root.title("Gráfica Interactiva")

    fig, ax = plt.subplots(figsize=(6, 4))  # Ajustar tamaño

    # Definir grosores de línea para diferenciar cada par
    line_widths = [1, 1.5, 2, 2.5, 3]  

    for i, (xDis, (yMax, yMin)) in enumerate(zip(xDis_list, yValores_list)):
        xDis = np.array(xDis)
        yMax = np.array(yMax)
        yMin = np.array(yMin)

        width = line_widths[i % len(line_widths)]  # Ciclar entre grosores

        # Graficar máximo en azul (línea sólida)
        ax.plot(xDis, yMax, color='blue', linewidth=width)

        # Graficar mínimo en rojo (línea sólida)
        ax.plot(xDis, yMin, color='red', linewidth=width)

    # Línea horizontal en y=0
    ax.axhline(y=0, color='black', linestyle='--', linewidth=1.5)

    # Invertir el eje Y
    ax.invert_yaxis()

    ax.set_xlabel('$Distancia$ (m)')
    ax.set_ylabel('$Momento Flector$ (tonf.m)')

    # Leyenda clara y simple
    ax.plot([], [], color='blue', linewidth=2, label="Máximo")
    ax.plot([], [], color='red', linewidth=2, label="Mínimo")
    ax.legend()

    # Ajustar layout para evitar solapamientos
    fig.subplots_adjust(bottom=0.5)

    # Crear la tabla fuera del área de la gráfica
    table_fig = plt.figure(figsize=(6, 1))  # Tamaño reducido
    ax_table = table_fig.add_subplot(111, frame_on=False)
    ax_table.xaxis.set_visible(False)
    ax_table.yaxis.set_visible(False)

    # Crear tabla de datos
    cell_text = [[f"{val}" for val in promedios[:3]],
                 [f"{val}" for val in promedios[3:]]]

    table = ax_table.table(cellText=cell_text,
                           colLabels=["Promedio1", "Promedio2", "Promedio3"],
                           rowLabels=["Fila 1", "Fila 2"],
                           cellLoc='center',
                           loc='center')

    table.auto_set_font_size(False)
    table.set_fontsize(8)
    table.scale(0.8, 0.8)

    # Agregar título debajo de la tabla
    plt.figtext(0.5, 0.02, "Área de acero", ha="center", fontsize=12, fontweight='bold')

    # Crear un Label para mostrar coordenadas
    label = Label(root, text="Punto seleccionado (x, y)", font=("Arial", 12))
    label.pack()

    def onclick(event):
        if event.xdata is not None and event.ydata is not None:
            x0, y0 = event.xdata, event.ydata
            label.config(text=f"Punto seleccionado: ({x0:.2f}, {y0:.2f})")

    canvas = FigureCanvasTkAgg(fig, master=root)
    canvas.get_tk_widget().pack()
    canvas.draw()

    table_canvas = FigureCanvasTkAgg(table_fig, master=root)
    table_canvas.get_tk_widget().pack()
    table_canvas.draw()

    canvas.mpl_connect("button_press_event", onclick)
    root.mainloop()

