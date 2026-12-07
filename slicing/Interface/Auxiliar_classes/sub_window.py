import tkinter as tk  # biblioteca padrão de GUI do Python
# widgets mais modernos (botões, frames, etc.)
from tkinter import ttk
# renderização gráfica (GPU), área de desenho 3D
from vispy.scene import visuals, SceneCanvas
from vispy.scene.visuals import Plane
from vispy.scene.cameras import TurntableCamera
from vispy.visuals.transforms import MatrixTransform
from vispy.app import use_app  # integra VisPy com Tkinter
import numpy as np  # arrays eficientes
from Auxiliar_classes.label_container import Label_Container


class SubWindow:
    def __init__(self, notebook: ttk.Notebook, mainwindow: tk.Tk):
        self.subwindow = ttk.Frame(notebook)
        self.mainwindow = mainwindow
        self.vispyCanvas = None
        self.vispy_view = None
        self.build_volume_visual = []
        self.plot_frame = None

    def clear_build_volume(self):
        """limpa de forma segura toda a estrutura de dados que compõe a visualização do build volume"""
        if self.build_volume_visual is not None:
            for item in self.build_volume_visual:
                item.parent = None
                item = None
            self.build_volume_visual = []

    def generate_build_volume(self, side_frame: str, label_container: Label_Container, frame_ref_entry_X: int = 2, frame_ref_entry_Y: int = 3, frame_ref_entry_Z: int = 4):
        """metodo p/ construir a visualização do build_volume/stl/gcode
        "side_frame" -> posição em que o frame que vai armazenar o buildvolume vai ficar na subwindow\n
        "X", "Y" e "Z" maximos do build volume """

        # Acessa de forma segura o valor do parametro X_build_volume digitado no entry do respectivo sub-frame do frame labelcontainer contido no dicionario que os endereça
        try:
            X_max = float(
                label_container.entry[(frame_ref_entry_X, 0)].get())
        except (ValueError, KeyError):
            print("Digite um valor númerico para o parâmetro X_build_volume")
            return

        # Acessa de forma segura o valor do parametro Y_build_volume digitado no entry do respectivo sub-frame do frame labelcontainer contido no dicionario que os endereça
        try:
            Y_max = float(
                label_container.entry[(frame_ref_entry_Y, 0)].get())
        except (ValueError, KeyError):
            print("Digite um valor númerico para o parâmetro Y_build_volume")
            return

        # Acessa de forma segura o valor do parametro Z_build_volume digitado no entry do respectivo sub-frame do frame labelcontainer contido no dicionario que os endereça
        try:
            Z_max = float(
                label_container.entry[(frame_ref_entry_Z, 0)].get())
        except (ValueError, KeyError):
            print("Digite um valor númerico para o parâmetro Z_build_volume")
            return

        # limpa de forma segura toda a estrutura de dados do build volume caso tenha uma anterior
        self.clear_build_volume()

        # Garante que o Frame que conterá o VispyCanvas e o proprio VispyCanvas seja criado uma vez só (ambiente de visualização com camera de movimentação)
        if self.plot_frame is None:
            # tela-container para: visualização do build_volume/stl/gcode
            self.plot_frame = ttk.Frame(self.subwindow)
            self.plot_frame.pack(side=side_frame, fill='both',
                                 expand=True, padx=5, pady=5)

            # integra VisPy com Tkinter
            use_app('tkinter')

            # visualização da animação do gcode (cria canvas 3D)
            self.vispyCanvas = SceneCanvas(
                keys='interactive', bgcolor='white', parent=self.plot_frame)
            self.vispyCanvas.native.pack(side=tk.TOP, fill=tk.BOTH, expand=1)

            # controle de camera da visualização
            self.vispy_view = self.vispyCanvas.central_widget.add_view()

        # Atualiza a posição da camera
        self.vispy_view.camera = TurntableCamera(
            fov=45,
            distance=600,
            center=(X_max/2, Y_max/2, Z_max/2),
            up='+z',
            translate_speed=25
        )

        # Gerando a visualização da BED/build volume
        # criando a bed como um plano
        bed = Plane(width=X_max,
                    height=Y_max,
                    direction='+z',
                    color=(0.6, 0.6, 0.6, 1),  # cinza claro
                    parent=self.vispy_view.scene)

        # centralizando a bed
        bed.transform = MatrixTransform()
        bed.transform.translate((X_max/2.0, Y_max/2.0, 0))

        # adicionando a estrutura de dados de visualizaçao da bed
        self.build_volume_visual.append(bed)

        # criando as grades da bed
        grid_points = []
        step = 10

        # grade base da mesa
        for x in range(0, int(X_max) + 1, step):
            grid_points.append([x, 0.0, 0.0])
            grid_points.append([x, Y_max, 0.0])

        for y in range(0, int(Y_max) + 1, step):
            grid_points.append([0.0, y, 0.0])
            grid_points.append([X_max, y, 0.0])

        # grade altura da mesa
        for x in range(0, int(X_max) + 1, int(X_max)):
            grid_points.append([x, 0.0, Z_max])
            grid_points.append([x, Y_max, Z_max])
            grid_points.append([x, 0.0, 0.0])
            grid_points.append([x, 0.0, Z_max])
            grid_points.append([x, Y_max, 0.0])
            grid_points.append([x, Y_max, Z_max])

        for y in range(0, int(Y_max) + 1, int(Y_max)):
            grid_points.append([0.0, y, Z_max])
            grid_points.append([X_max, y, Z_max])
            grid_points.append([0.0, y, 0.0])
            grid_points.append([0.0, y, Z_max])
            grid_points.append([X_max, y, 0.0])
            grid_points.append([X_max, y, Z_max])

        # convertendo em np array para visualização
        grid_points = np.array(grid_points, dtype=np.float32)
        bed_grid = visuals.Line(pos=grid_points,
                                color=(0.7, 0.7, 0.7, 1),
                                connect='segments',
                                parent=self.vispy_view.scene)

        # adicionando a estrutura de dados de visualizaçao da grid da bed
        self.build_volume_visual.append(bed_grid)
