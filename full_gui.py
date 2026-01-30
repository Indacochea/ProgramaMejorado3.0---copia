import pandas as pd
import numpy as np
import comtypes.client
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg  # Corrección en el nombre del módulo
import tkinter as tk
from tkinter import Label,Button
from tkinter import messagebox,ttk
from matplotlib.gridspec import GridSpec
import math
import os






myetabsobject = comtypes.client.GetActiveObject("CSI.ETABS.API.ETABSObject")
SapModel = myetabsobject.SapModel
table = SapModel.DatabaseTables.GetTableForDisplayArray("Element Forces - Beams", GroupName=" ")
cols, nofrows = table[2], table[3]
SapModel.SetPresentUnits(12)

root = tk.Tk()
left_frame = tk.Frame(root)

def plots(myetabsobject,SapModel,table,cols, nofrows,root,left_frame):

    # Definir las columnas de interés
    grupos_df0 = ["UniqueName", "StepType", "OutputCase", "M3", "V2", "Station"]
    grupos_df1 = ["UniqueName", "totBotRebar", "totTopRebar"]

    # 🔹 Extraer "Element Forces - Beams" solo una vez


    if nofrows > 0:
        df0 = pd.DataFrame(np.reshape(table[4], (nofrows, len(cols))), columns=cols)
        df0 = df0[grupos_df0]  # Filtrar solo las columnas necesarias
    else:
        df0 = pd.DataFrame(columns=grupos_df0)

    # 🔹 Extraer "Concrete Beam Design Summary - ACI 318-08" solo una vez
    name_table = "Concrete Beam Design Summary - ACI 318-08"
    table1 = SapModel.DatabaseTables.GetTableForDisplayArray(name_table, GroupName=" ")
    cols1, noOfRows = table1[2], table1[3]

    if noOfRows > 0:
        df1 = pd.DataFrame(np.reshape(table1[4], (noOfRows, len(cols1))), columns=cols1)
        df1 = df1[grupos_df1]  # Filtrar solo las columnas necesarias
    else:
        df1 = pd.DataFrame(columns=grupos_df1)
    # Verificar df1 con los grupos filtrados


    def get_selected_frame_names(SapModel):
        """Obtiene los nombres de los marcos seleccionados en ETABS."""
        NumberItems = 0
        ObjectType = []
        ObjectName = []
        ret = SapModel.SelectObj.GetSelected(NumberItems, ObjectType, ObjectName)
        return list(ret[2])  # Convertir a lista

    def extract_data(SapModel, df0, df1):
        """Extrae los datos de las vigas seleccionadas."""
        labels1 = get_selected_frame_names(SapModel)

        if not labels1:  # Si la lista está vacía
            return [], [], [], []  # Devuelve listas vacías

        xDis_list, yValores_list, area , yValores_listV = [], [], [], []

        for label in labels1:
            datanew1 = df0[(df0['UniqueName'] == label) & (df0['StepType'] == 'Min') & (df0['OutputCase'] == 'ENV')]
            datanew2 = df0[(df0['UniqueName'] == label) & (df0['StepType'] == 'Max') & (df0['OutputCase'] == 'ENV')]
            datanew11 = pd.to_numeric(df1[df1['UniqueName'] == label]['totBotRebar'], errors='coerce')
            datanew12 = pd.to_numeric(df1[df1['UniqueName'] == label]['totTopRebar'], errors='coerce')

            T1 = len(datanew11)
            area.append([
                max(datanew11[:int(T1 * 0.25)]),
                max(datanew11[int(T1 * 0.25):int(T1 * 0.75)]),
                max(datanew11[int(T1 * 0.75):]),
                max(datanew12[:int(T1 * 0.25)]),
                max(datanew12[int(T1 * 0.25):int(T1 * 0.75)]),
                max(datanew12[int(T1 * 0.75):])
            ])

            xDis_list.append(datanew1["Station"].astype(float).values)
            yValores_list.append((datanew2["M3"].astype(float).values, datanew1["M3"].astype(float).values))
            yValores_listV.append((datanew2["V2"].astype(float).values, datanew1["V2"].astype(float).values))

        return np.array(xDis_list, dtype=object), np.array(yValores_list, dtype=object), np.array(area, dtype=object), np.array(yValores_listV, 
            dtype=object)

    def update_plot(SapModel, df0, df1, fig, ax1, ax2, table_fig, table_ax, label, canvas, table_canvas, msg_label):
        """Actualiza las gráficas y la tabla cuando se selecciona un nuevo grupo de vigas."""
        ax1.clear()
        ax2.clear()
        table_ax.clear()

        xDis_list, yValores_list, area, yValores_listV = extract_data(SapModel, df0, df1)

        if len(xDis_list) == 0:  # Si no hay datos, mostrar mensaje
            msg_label.config(text="⚠️ Por favor seleccione una viga.", fg="red")
            canvas.draw()
            return

        # Si hay datos, ocultar el mensaje
        msg_label.config(text="")

        promedios = np.mean(area, axis=0) * 10**6

        # Graficar Momento Flector
        for xDis, (yMax, yMin) in zip(xDis_list, yValores_list):
            ax1.plot(xDis, yMax, color='blue', linewidth=2)
            ax1.plot(xDis, yMin, color='red', linewidth=2)
        ax1.axhline(y=0, color='black', linestyle='--', linewidth=1.5)
        ax1.invert_yaxis()
        ax1.set_ylabel('$Momento Flector$ (tonf.m)')
        ax1.legend(["Máximo", "Mínimo"], loc='upper right')

        # Graficar Fuerza Cortante
        for xDis, (yMax, yMin) in zip(xDis_list, yValores_listV):
            ax2.plot(xDis, yMax, color='blue', linewidth=2)
            ax2.plot(xDis, yMin, color='red', linewidth=2)
        ax2.axhline(y=0, color='black', linestyle='--', linewidth=1.5)
        ax2.set_xlabel('$Distancia$ (m)')
        ax2.set_ylabel('$Fuerza Cortante$ (tonf)')

        # Configurar tabla en una figura separada
        table_ax.xaxis.set_visible(False)
        table_ax.yaxis.set_visible(False)
        table_ax.table(cellText=[[f"{val}" for val in promedios[3:]], [f"{val}" for val in promedios[:3]]],
                    colLabels=["Promedio1", "Promedio2", "Promedio3"],
                    rowLabels=["Fila 1", "Fila 2"],
                    cellLoc='center', loc='center')

        canvas.draw()
        table_canvas.draw()

    def main(SapModel, df0, df1,root):
        """Crea la interfaz gráfica con dos gráficas y la tabla de promedios."""
        root.title("Gráfica Interactiva")

        # Frame contenedor alineado a la izquierda
        left_frame.pack(side="left", fill="y", padx=10, pady=10)

        # Figura principal con dos gráficas
        fig = plt.figure(figsize=(6, 6))
        gs = GridSpec(2, 1, height_ratios=[2, 2])
        ax1 = fig.add_subplot(gs[0])
        ax2 = fig.add_subplot(gs[1])

        # Figura para la tabla
        table_fig, table_ax = plt.subplots(figsize=(6, 1))

        # Etiquetas
        label = tk.Label(left_frame, text="Punto seleccionado (x, y)", font=("Arial", 12))
        label.pack()

        msg_label = tk.Label(left_frame, text="", font=("Arial", 12), fg="red")
        msg_label.pack()

        # Canvas para las gráficas
        canvas = FigureCanvasTkAgg(fig, master=left_frame)
        canvas.get_tk_widget().pack()

        table_canvas = FigureCanvasTkAgg(table_fig, master=left_frame)
        table_canvas.get_tk_widget().pack()

        def onclick(event):
            if event.xdata is not None and event.ydata is not None:
                label.config(text=f"Punto seleccionado: ({event.xdata:.2f}, {event.ydata:.2f})")

        canvas.mpl_connect("button_press_event", onclick)

        # Botón de actualización
        btn_actualizar = tk.Button(left_frame, text="Actualizar", command=lambda: update_plot(
            SapModel, df0, df1, fig, ax1, ax2, table_fig, table_ax, label, canvas, table_canvas, msg_label))
        #btn_actualizar.pack()
        return btn_actualizar
    btn_actualizar=main(SapModel, df0, df1,root)
    return btn_actualizar

btn_actualizar=plots(myetabsobject,SapModel,table,cols, nofrows,root,left_frame)

SapObject = comtypes.client.GetActiveObject("CSI.ETABS.API.ETABSObject")
SapModel = SapObject.SapModel

table12 = SapModel.DatabaseTables.GetTableForDisplayArray("Frame Assignments - Summary", GroupName=" ")
cols12, nofrows12 = table12[2], table12[3]

table123 = SapModel.DatabaseTables.GetTableForDisplayArray("Element Forces - Beams", GroupName=" ")
cols123, nofrows123 = table123[2], table123[3]


def sp_sheet(SapObject,SapModel,table12,cols12, nofrows12,table123,cols123, nofrows123,root,left_frame):
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(BASE_DIR, "datos_vigas.csv")

    df = pd.read_csv(csv_path)
    
    grupos_df12 = ["UniqueName", "Length"]
    grupos_df123 = ["UniqueName", "OutputCase", "V2"]

    # Listas para almacenar DataFrames temporalmente
    df12_list = []
    df123_list = []

    # 🔹 Obtener unidades actuales de ETABS

    current_units = SapModel.GetPresentUnits()  # Unidades actuales del modelo

    # 🔹 Extraer toda la tabla de "Frame Assignments - Summary" una sola vez
    if nofrows12 > 0:
        df12 = pd.DataFrame(np.reshape(table12[4], (nofrows12, len(cols12))), columns=cols12)
        df12 = df12[grupos_df12]  # Filtrar solo las columnas necesarias
        
        # 🟢 Convertir Length a metros (según las unidades del modelo)
        df12["Length"] = df12["Length"].astype(float)  # Asegurar que sea numérico
        if current_units == 6:  # cm
            df12["Length"] /= 100
        elif current_units == 9:  # mm
            df12["Length"] /= 1000
        elif current_units == 10:  # pulgadas
            df12["Length"] *= 0.0254
        elif current_units == 11:  # pies
            df12["Length"] *= 0.3048
        # Si ya está en metros, no se hace nada
        
        df12_list.append(df12)


    if nofrows123 > 0:
        df123 = pd.DataFrame(np.reshape(table123[4], (nofrows123, len(cols123))), columns=cols123)
        df123 = df123[grupos_df123]  # Filtrar solo las columnas necesarias

        # 🟢 Convertir V2 a Tonf (si es necesario)
        df123["V2"] = df123["V2"].astype(float)  # Asegurar que sea numérico
        if current_units == 6:  # kgf
            df123["V2"] /= 1000
        elif current_units == 9:  # N
            df123["V2"] /= 9806.65
        elif current_units == 10:  # kN
            df123["V2"] /= 9.80665
        # Si ya está en Tonf, no se hace nada
        
        df123_list.append(df123)

    # Combinar todos los DataFrames en uno solo
    df12_total = pd.concat(df12_list, ignore_index=True) if df12_list else pd.DataFrame(columns=grupos_df12)
    df123_total = pd.concat(df123_list, ignore_index=True) if df123_list else pd.DataFrame(columns=grupos_df123)

    # Mostrar los DataFrames resultantes (Opcional)
    print(df12_total.head())  # Verificar df12 con los grupos filtrados (Longitudes en metros)
    print(df123_total.head())  # Verificar df123 con los grupos filtrados (V2 en Tonf)

    df12 = df12_total
    df123 = df123_total

    class DataFrameEditor:
        def __init__(self, root, df):
            self.root = root
            self.df = df.round(3)
            self.root.title("Hoja de Cálculo")
            # Crear un frame a la derecha
            self.right_frame = tk.Frame(root)
            self.right_frame.pack(side="right", fill="both", expand=True)

            # Crear Treeview dentro del nuevo frame
            self.tree = ttk.Treeview(self.right_frame, columns=list(df.columns), show="headings")
            self.style = ttk.Style()
            self.style.configure("Red.TLabel", foreground="red") 
            # Definir las celdas bloqueadas
            self.locked_cells = [(row, col) for row in range(15, 30) for col in range(1, 6)] + \
                                [(34, col) for col in range(1, 6)] + \
                                [(36, col) for col in range(1, 6)] + \
                                [(40, col) for col in range(1, 6)] + \
                                [(row, col) for row in range(42, 47) for col in range(1, 6)] + \
                                [(row, col) for row in range(49, 54) for col in range(1, 6)]

            # Configurar encabezados y columnas
            for col in df.columns:
                self.tree.heading(col, text=col)
                self.tree.column(col, width=100)

            #self.load_data()
            self.tree.pack(expand=True, fill="both")
            self.update_button = tk.Button(left_frame, text="Actualizar Viga", 
                                command=lambda: (self.load_data(), self.recalculate_columns()))
                                #command=lambda: ( self.recalculate_columns()))

            #self.update_button.pack()
            self.tree.tag_configure("red", background="red", foreground="white")

            # Vincular evento de doble clic para editar celdas
            self.tree.bind("<Double-1>", self.on_double_click)
        def CuantiaBalanceada(self, C3, C4):
            """Calcula la cuantía balanceada con base en C3 y C4"""
            if (0.85 - (0.05 * (C4 - 280) / 70)) < 0.65:
                ajuste = 0.65
            else:
                ajuste = 0.85 if C4 <= 280 else 0.85 - (0.05 * (C4 - 280) / 70)

            return ajuste * 0.85 * C4 * (6117 / (C3 + 6117)) / C3
        def load_data(self):
            """Carga los datos del DataFrame en la tabla"""
            self.tree.delete(*self.tree.get_children())
            for item in self.tree.get_children():
                self.tree.delete(item)
            #for _, row in self.df.round(3).iterrows():
            #    self.tree.insert("", "end", values=list(row))

            SapObject = comtypes.client.GetActiveObject("CSI.ETABS.API.ETABSObject")
            SapModel = SapObject.SapModel
            NumberItems = 0
            ObjectType = []
            ObjectName = []
            ret = SapModel.SelectObj.GetSelected(NumberItems, ObjectType, ObjectName)
            ObjectType = ret[2]
            ObjectType = list(ObjectType)
            print(ObjectType)
            selected_frames = [str(frame) for frame in ret[2]] 
            if not selected_frames:
                messagebox.showwarning("Selección Vacía", "No hay vigas seleccionadas en ETABS.")
                return
            contanum1=0
            contanum2=0
            # Convertir a lista de strings
            ListaL=[]
            MAXV=[]

            for frame in selected_frames:
            
                ret, section_name, _ = SapModel.FrameObj.GetSection(frame)
                s = ret  # Puede ser "V30X50" o "V30x50"
            
                _, dims = s.split("V")  # Ignorar la 'V'
                num1, num2 = map(int, dims.lower().split("x"))# Convertir "X" a "x"
                contanum1=num1+contanum1
                contanum2=num2+contanum2
                #extrayendo L
                datanew1 = df12[(df12['UniqueName'] == frame)]
                ListaL.append(datanew1['Length'].astype(float).values)
                datanew2 = df123[(df123['UniqueName'] == frame) &(df123['OutputCase'] == 'VUDIS')]
                MAXV.append(max(abs(datanew2['V2'].astype(float))))
            Viso=max(MAXV)
            Longi=sum(ListaL)/(len(selected_frames))
            h=contanum1/len(selected_frames)
            b=contanum2/len(selected_frames)
            
            self.df.iloc[3, 1:5] = h
            self.df.iloc[4, 1:5] = b
            self.df.iloc[33,1]=Longi
            self.df.iloc[33,3]=Longi
            self.df.iloc[35,1]=Viso
            self.df.iloc[35,3]=Viso
            for i, row in self.df.iterrows():
                tags = []  # Lista de etiquetas para cada fila

                # Aplicar reglas de resaltado
                if i == 49 and any(self.df.iloc[49, 1:5] > self.df.iloc[50, 1:5]):
                    tags.append("red")

                if i == 18 and (any(self.df.iloc[18, 1:5] > self.df.iloc[22, 1:5]) or any(self.df.iloc[18, 1:5] > 0.011)):
                    tags.append("red")

                self.tree.insert("", "end", values=list(row), tags=tags)

        def update_beam_data(self):
            """Actualiza los datos de la viga seleccionada en ETABS"""
            SapObject = comtypes.client.GetActiveObject("CSI.ETABS.API.ETABSObject")
            SapModel = SapObject.SapModel
            NumberItems = 0
            ObjectType = []
            ObjectName = []
            ret = SapModel.SelectObj.GetSelected(NumberItems, ObjectType, ObjectName)
            ObjectType = ret[2]
            ObjectType = list(ObjectType)
            print(ObjectType)
            selected_frames = [str(frame) for frame in ret[2]] 
            if not selected_frames:
                messagebox.showwarning("Selección Vacía", "No hay vigas seleccionadas en ETABS.")
                return
            contanum1=0
            contanum2=0
            ListaL=[]
            MAXV=[]

            for frame in selected_frames:
                ret, section_name, _ = SapModel.FrameObj.GetSection(frame)
                s = ret
                _, dims = s.split("V")
                num1, num2 = map(int, dims.lower().split("x"))
                contanum1=num1+contanum1
                contanum2=num2+contanum2
                datanew1 = df12[(df12['UniqueName'] == frame)]
                ListaL.append(datanew1['Length'].astype(float).values)
                datanew2 = df123[(df123['UniqueName'] == frame) &(df123['OutputCase'] == 'VUDIS')]
                MAXV.append(max(abs(datanew2['V2'].astype(float))))
            Viso=max(MAXV)
            Longi=sum(ListaL)/len(selected_frames)
            h=contanum1/len(selected_frames)
            b=contanum2/len(selected_frames)
            
            print(h,b)
            
            self.df.iloc[3, 1:5] = h
            self.df.iloc[4, 1:5] = b
            self.df.iloc[33,1]=Longi
            self.df.iloc[33,3]=Longi
            self.df.iloc[35,1]=Viso
            self.df.iloc[35,3]=Viso
            self.refresh_table()
    


        def on_double_click(self, event):
            """Permite editar una celda al hacer doble clic"""
            item = self.tree.selection()[0]  # Obtener la fila seleccionada
            col = self.tree.identify_column(event.x)  # Obtener la columna clickeada
            col_index = int(col[1:]) - 1  # Convertir columna a índice
            row_index = self.tree.index(item)
            
            if (row_index, col_index) in self.locked_cells:
                messagebox.showwarning("Celda bloqueada", "No puedes editar esta celda.")
                return

            # Obtener coordenadas de la celda seleccionada
            x, y, width, height = self.tree.bbox(item, col_index)

            # Obtener el valor actual de la celda
            current_value = self.tree.item(item, "values")[col_index]

            # Crear entrada de texto sobre la celda
            self.entry = tk.Entry(self.root)
            self.entry.insert(0, current_value)
            self.entry.place(x=x, y=y + self.tree.winfo_rooty() - self.root.winfo_rooty(), width=width, height=height)

            # Cuando presione Enter, actualizar el valor y recalcular
            self.entry.bind("<Return>", lambda e: self.update_cell(item, col_index))

        def update_cell(self, item, col_index):
            """Actualiza el valor de la celda en la tabla y en el DataFrame"""
            new_value = self.entry.get()
            values = list(self.tree.item(item, "values"))

            # Intentar convertir el valor al tipo correcto
            try:
                column_name = self.df.columns[col_index]
                new_value = self.df[column_name].dtype.type(new_value)
            except ValueError:
                pass  # Si falla, se mantiene como string

            values[col_index] = new_value
            self.tree.item(item, values=values)
            self.entry.destroy()  # Eliminar el campo de entrada

            # Actualizar el DataFrame
            row_index = self.tree.index(item)
            self.df.iloc[row_index, col_index] = new_value

            # Recalcular valores dependientes en tiempo real
            self.recalculate_columns()

        def recalculate_columns(self):
            """Recalcula valores de ciertas columnas según una fórmula"""
            df = self.df
            df.iloc[15, 1:5] = (
                df.iloc[6, 1:5] * 0.28
                + df.iloc[7, 1:5] * 0.5
                + df.iloc[8, 1:5] * 1.13
                + df.iloc[9, 1:5] * 0.32
                + df.iloc[10, 1:5] * 0.71
                + df.iloc[11, 1:5] * 1.29
                + df.iloc[12, 1:5] * 2
                + df.iloc[13, 1:5] * 2.84
                + df.iloc[14, 1:5] * 5.1
            )
            df.iloc[16, 1:5] = df.iloc[3, 1:5] - df.iloc[5, 1:5]
            df.iloc[17, 1:5] = (
                df.iloc[15, 1:5] * df.iloc[1, 1:5]
                / (0.85 * df.iloc[2, 1:5] * df.iloc[4, 1:5])
            )
            df.iloc[18, 1:5] = df.iloc[15, 1:5] / (df.iloc[4, 1:5] * df.iloc[16, 1:5])
            df.iloc[19,1]=self.CuantiaBalanceada(df.iloc[1,1],df.iloc[2,1])
            df.iloc[19,2]=self.CuantiaBalanceada(df.iloc[1,2],df.iloc[2,2])
            df.iloc[19,3]=self.CuantiaBalanceada(df.iloc[1,3],df.iloc[2,3])
            df.iloc[19,4]=self.CuantiaBalanceada(df.iloc[1,4],df.iloc[2,4])
            df.iloc[20,1:5]=0.75*df.iloc[19,1:5]
            df.iloc[21,1:5]=df.iloc[20,1:5]*df.iloc[4,1:5]*df.iloc[16,1:5]
            df.iloc[22,1:5]=0.5*df.iloc[19,1:5]
            df.iloc[23,1:5]=df.iloc[22,1:5]*df.iloc[4,1:5]*df.iloc[16,1:5]
            df.iloc[24,1:5]=0.7*df.iloc[2,1:5].pow(0.5)/df.iloc[1,1:5]
            df.iloc[25,1:5]=df.iloc[24,1:5]*df.iloc[4,1:5]*df.iloc[16,1:5]
            df.iloc[26,1:5]=(0.9*df.iloc[15,1:5]*df.iloc[1,1:5]*(df.iloc[16,1:5]-(df.iloc[17,1:5]/2)))/100000
            df.iloc[28,1:5]=df.iloc[26,1:5]/0.9
            # MuroseSTRUCTURALES
            for col in [1, 3]:
                df.iloc[34, col] = (
                    df.iloc[28, col] + df.iloc[28, col + 1]
                ) / df.iloc[33, col]
            df.iloc[36, 1:11] = df.iloc[34, 1:11] + df.iloc[35, 1:11]

            # Pórtico
            df.iloc[40, 1] = 1.25 * (df.iloc[28, 1] + df.iloc[28, 2]) / df.iloc[39, 1]
            for col in [3]:
                df.iloc[40, col] = (
                    df.iloc[34, col] + df.iloc[34, col + 1]
                ) / df.iloc[39, col]
            df.iloc[42, 1:5] = df.iloc[40, 1:5] + df.iloc[41, 1:5]
            df.iloc[44, 1:5] = (
                0.85
                * 0.53
                * df.iloc[2, 1:5].pow(0.5)
                * df.iloc[4, 1:5]
                * df.iloc[16, 1:5]
                / 1000
            )
            df.iloc[45, 1:5] = df.iloc[44, 1:5] / 2
            df.iloc[49, 1:5] = (
                df.iloc[47, 1:5]
                * df.iloc[1, 1:5]
                * df.iloc[16, 1:5]
                / (df.iloc[48, 1:5] * 1000)
            )
            df.iloc[50, 1:5] = (
                2.1
                * df.iloc[2, 1:5].pow(0.5)
                * df.iloc[4, 1:5]
                * df.iloc[16, 1:5]
                / 1000
            )
            df.iloc[51, 1:5] = df.iloc[49, 1:5] + df.iloc[44, 1:5] / 0.85
            df.iloc[52, 1:5] = df.iloc[51, 1:5] * 0.85

            # Refrescar la tabla en la interfaz
            self.refresh_table()

        def refresh_table(self):
            """Refresca los datos en la tabla"""
            for item in self.tree.get_children():
                self.tree.delete(item)
            self.df = self.df.round(3)
            self.load_data()

    app = DataFrameEditor(root, df)
    return app.update_button


btn_upd_sheet=sp_sheet(SapObject,SapModel,table12,cols12, nofrows12,table123,cols123, nofrows123,root,left_frame)




btn_maestro = tk.Button(left_frame, text="Actualizar viga", command=lambda: (btn_actualizar.invoke(),btn_upd_sheet.invoke()))
btn_maestro.pack()


root.mainloop()
