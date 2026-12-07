import tkinter as tk  # biblioteca padrão de GUI do Python
# widgets mais modernos (botões, frames, etc.)
from tkinter import ttk, messagebox, filedialog
# renderização gráfica (GPU), área de desenho 3D
from vispy.scene import visuals
import os  # manipulação de arquivos
import re  # regex (parse do G-code)
import numpy as np  # arrays eficientes
import matplotlib.cm as cm  # mapas de cores
from Auxiliar_classes.sub_window import SubWindow
from Auxiliar_classes.label_container import Label_Container


class GcodeWindow(SubWindow):
    def __init__(self, notebook: ttk.Notebook, mainwindow: tk.Tk, labelcontainer: Label_Container):
        super().__init__(notebook, mainwindow)

        # atributos pros metodos
        self.xMaxSv: tk.StringVar = None
        self.yMaxSv: tk.StringVar = None
        self.zMaxSv: tk.StringVar = None
        # verificar se é necessário isso aqui, talvez por numpy da pra modificar direto, eliminando a necessidade de mais um import
        self.mapaDeCores = cm.coolwarm
        self.layerSliderVar = tk.DoubleVar()
        self.layerSliderVarH = tk.DoubleVar()
        self.currentLayer = 1
        self.nLayers = None
        self.gCodeLayers = []
        self.gCodeColorLayers = []
        self.gCodePosData = None

        self.set_build_volume_dimensions(labelcontainer)

############################################################################################
        # tela-container para: botao de abrir gcode, label do status gcode
        self.control_frame = ttk.Frame(self.subwindow, padding="10")
        self.control_frame.pack(side='top', fill='x')

        # botão abrir gcode, atualiza o build volume de acordo com o que foi definido na aba dos parametros e carrega o gcode selecionado
        self.btnLer = ttk.Button(self.control_frame, text="Abrir G-Code",
                                 command=lambda: [self.generate_build_volume(
                                     side_frame="bottom", label_container=labelcontainer), self.carregarGcodeVispy(labelcontainer=labelcontainer)])
        self.btnLer.pack(side='left', padx=5)

        # label do status gcode
        self.gcodeLabelStatusSv = tk.StringVar(
            value="Nenhum arquivo carregado.")

        self.labelStatus = ttk.Label(
            self.control_frame, textvariable=self.gcodeLabelStatusSv)
        self.labelStatus.pack(side='left', padx=10, expand=True, fill='x')

        # botao para habilitar visualiação das linhas de travel
        self.mostrarTravelVar = tk.BooleanVar(value=True)

        self.chkTravel = ttk.Checkbutton(
            self.control_frame,
            text="Mostrar Travel",
            variable=self.mostrarTravelVar,
            command=self.atualizar_cores_visualizacao,
            state='disabled'
        )
        self.chkTravel.pack(side='right', padx=5)

############################################################################################
        # tela-container para: label layers, label de valor do slider e escala do slider (vertical)
        self.vert_frame = ttk.Frame(self.subwindow, padding="10")
        self.vert_frame.pack(side='right', fill='y')

        # label de n of layers
        self.layersRefV = ttk.Label(self.vert_frame, text="layers: ")
        self.layersRefV.pack(side='bottom')

        # label de valor do slider
        self.layerSliderValorV = ttk.Label(self.vert_frame, width=6)
        self.layerSliderValorV.pack(side='top', padx=5)

        # scala do slider
        self.layerSliderV = ttk.Scale(self.vert_frame, from_=self.nLayers, to=1, orient='vertical',
                                      state='disabled', variable=self.layerSliderVar, command=self.simularLayerV)
        self.layerSliderV.pack(side='bottom', fill='y', expand=True)
############################################################################################
        # tela-container para: label de n of layers, label de valor do slider e scala do slider (Horizontal)
        self.sim_frame = ttk.Frame(self.subwindow, padding="10")
        self.sim_frame.pack(side='top', fill='x')

        # label de n of layers
        self.layersRef = ttk.Label(self.sim_frame, text="Number of moves: ")
        self.layersRef.pack(side='left')

        # label de valor do slider
        self.layerSliderValor = ttk.Label(self.sim_frame, width=6)
        self.layerSliderValor.pack(side='right', padx=5)

        # scala do slider
        self.layerSlider = ttk.Scale(self.sim_frame, from_=0, to=100, orient='horizontal',
                                     state='disabled', variable=self.layerSliderVarH, command=self.simularGcodeVispy)
        self.layerSlider.pack(side='left', fill='x', expand=True)
############################################################################################

        # Gerando a visualização da BED/build volume
        self.generate_build_volume(
            side_frame="bottom", label_container=labelcontainer)

        # objetos que desenham as linhas do gcode
        self.vispy_linha_visual = visuals.Line(parent=self.vispy_view.scene)

        # self.vispy_linha_visual2 = visuals.Line(parent=self.vispy_view.scene)

        # objeto que desenha o volume 3D das linhas de extrusão do gcode
        self.vispy_extrusao_mesh = visuals.Mesh(
            shading='flat', parent=self.vispy_view.scene)

        self.vispy_sombra_mesh = visuals.Mesh(
            shading='flat', parent=self.vispy_view.scene)

    def set_build_volume_dimensions(self, labelcontainer: Label_Container):
        # Acessa o valor digitado no entry desejado contido no dicionario
        try:
            X_max = int(
                labelcontainer.entry[(2, 0)].get())
        except (ValueError, KeyError):
            print("Digite um valor númerico para o parâmetro X_build_volume")
            return

        # Acessa o valor digitado no entry desejado contido no dicionario
        try:
            Y_max = int(
                labelcontainer.entry[(3, 0)].get())
        except (ValueError, KeyError):
            print("Digite um valor númerico para o parâmetro Y_build_volume")
            return

        # Acessa o valor digitado no entry desejado contido no dicionario
        try:
            Z_max = int(
                labelcontainer.entry[(4, 0)].get())
        except (ValueError, KeyError):
            print("Digite um valor númerico para o parâmetro Z_build_volume")
            return

        # atualiza as referencias globais da classe a respeito das dimensoes do build volume
        self.xMaxSv = tk.StringVar(value=str(X_max))
        self.yMaxSv = tk.StringVar(value=str(Y_max))
        self.zMaxSv = tk.StringVar(value=str(Z_max))

    def clear_gcode_visual(self):
        self.vispy_linha_visual.parent = None
        # self.vispy_linha_visual2.parent = None
        self.vispy_extrusao_mesh.parent = None
        self.vispy_sombra_mesh.parent = None

        self.layerSliderVar.set(0.0)
        self.layerSliderVarH.set(0.0)
        self.currentLayer = 1
        self.nLayers = 0
        self.gCodeLayers.clear()
        self.gCodeColorLayers.clear()
        self.gCodePosData = None

        self.gcodeLabelStatusSv.set("Nenhum arquivo carregado.")
        self.layerSlider.config(state='disabled')
        self.layerSliderV.config(state='disabled')
        #
        self.chkTravel.config(state='disabled')

        self.simularLayerV("0")
        self.simularGcodeVispy("0")

    def carregarGcodeVispy(self, labelcontainer: Label_Container):

        # Atualiza as dimensões do build volume definido pelo usuário na aba de parâmetros
        self.set_build_volume_dimensions(labelcontainer)

        # Limpa o gcode anterior, tanto visualmente como as listas que o armazenam tanto suas posições como as cores que as definem (self.gCodeLayers e self.gCodeColorLayers)
        self.clear_gcode_visual()

        # abrir selecionador de arquivos e selecionar apenas arquivos gcode
        path = filedialog.askopenfilename(
            title="Selecionar arquivo G-Code",
            # , ("Todos os arquivos", "*.*")]
            filetypes=[("G-Code", "*.gcode")]
        )
        if not path:
            return

        # atualiza o texto da label de status de leitura do gcode
        self.gcodeLabelStatusSv.set(f"Lendo: {os.path.basename(path)}...")
        self.mainwindow.update_idletasks()

        # objetos que desenham as linhas do gcode
        self.vispy_linha_visual = visuals.Line(parent=self.vispy_view.scene)
        # self.vispy_linha_visual2 = visuals.Line(parent=self.vispy_view.scene)

        # objeto que desenha o volume 3D das linhas de extrusão do gcode
        self.vispy_extrusao_mesh = visuals.Mesh(
            shading='flat', parent=self.vispy_view.scene)
        self.vispy_sombra_mesh = visuals.Mesh(
            shading='flat', parent=self.vispy_view.scene)

        # inicializando variaveis locais
        layersM = []
        layersC = []
        posicoes = []
        posicoesAUX = []
        colorsAUX = []
        posAtual = [0.0, 0.0, 0.0]
        zAnterior = None
        nLayers = 0
        eAnterior = 0.0
        extrusaoRelativa = False
        iniciouImpressao = False

        try:
            # inicio da leitura do arquivo gcode
            with open(path, 'r', encoding='utf-8') as f:
                avisado = False
                for linha in f:

                    # remove comentários
                    linhaStrip = linha.split(';')[0].strip().upper()

                    # se a linha tiver vazia, vai para proxima iteração do laço
                    if not linhaStrip:
                        continue

                    # separa linha a linha dos comandos gcode
                    comandos = linhaStrip.split()

                    # Pega exatamente a primeira instrução da linha (ex: G1, M82)
                    cmd_principal = comandos[0]

                    # Controle de modo de extrusão, alterna a forma como o código interpretará o valor de E nas próximas linhas
                    if cmd_principal == "M83":
                        extrusaoRelativa = True
                        continue

                    elif cmd_principal == "M82":
                        extrusaoRelativa = False
                        continue

                    # comando usado pelo fatiador para zerar o contador do extrusor (comum no início da impressão ou a cada troca de camada).
                    elif cmd_principal == "G92":
                        eReset = re.search(r"E(\-?\d+\.?\d*)", linhaStrip)
                        if eReset:
                            eAnterior = float(eReset.group(1))
                        continue

                    # filtra pra pegar apenas comandos de travel (G0) e extrusão (G1)
                    if cmd_principal in ("G0", "G1"):

                        # extrai as coordenadas do comando (seja negativo ou decimal)
                        xEncontrado = re.search(r"X(\-?\d+\.?\d*)", linhaStrip)
                        yEncontrado = re.search(r"Y(\-?\d+\.?\d*)", linhaStrip)
                        zEncontrado = re.search(r"Z(\-?\d+\.?\d*)", linhaStrip)
                        eEncontrado = re.search(r"E(\-?\d+\.?\d*)", linhaStrip)

                        # copia da pos atual
                        novaPos = list(posAtual)

                        # extrai somente o valor numérico das coords e reescreve no array novaPos
                        if xEncontrado:
                            novaPos[0] = float(xEncontrado.group(1))
                        if yEncontrado:
                            novaPos[1] = float(yEncontrado.group(1))
                        if zEncontrado:
                            novaPos[2] = float(zEncontrado.group(1))

                        # Verifica delta de extrusão (funciona para M82 e M83)
                        deltaE = 0.0
                        if eEncontrado:
                            # Só entra aqui se a linha contiver a letra E (for mov de extrusao ou retração)
                            eAtual = float(eEncontrado.group(1))

                            # se M83
                            if extrusaoRelativa:
                                deltaE = eAtual

                            # se M82
                            else:
                                deltaE = eAtual - eAnterior

                            eAnterior = eAtual

                        # Só é extrusão se for G1, houver deslocamento XY e deltaE > 0
                        moveuXY = (novaPos[0] != posAtual[0]) or (
                            novaPos[1] != posAtual[1])
                        movExtruCheck = (
                            cmd_principal == "G1") and moveuXY and (deltaE > 0)

                        # Ignora tudo do Start G-code até a primeira extrusão real acontecer
                        if not iniciouImpressao:

                            # Enquanto a impressora estiver fazendo homing, aquecendo, subindo para Z5 ou descendo até o ponto inicial da borda (skirt), movExtruCheck será False.
                            if movExtruCheck:
                                iniciouImpressao = True
                                zAnterior = novaPos[2]
                                nLayers = 1

                            else:
                                posAtual = novaPos
                                continue

                        # Verifica se alguma coordenada da impressão ultrapassa os limites da mesa
                        if not avisado:
                            x_lim = abs(float(self.xMaxSv.get()))
                            y_lim = abs(float(self.yMaxSv.get()))
                            z_lim = abs(float(self.zMaxSv.get()))

                            if (novaPos[0] < 0 or novaPos[0] > x_lim or
                                novaPos[1] < 0 or novaPos[1] > y_lim or
                                    novaPos[2] < 0 or novaPos[2] > z_lim):
                                messagebox.showwarning(
                                    "Aviso", "O G-Code carregado ultrapassa os limites da impressora"
                                )
                                avisado = True

                        # Detecta troca de camada quando há extrusão em um novo Z
                        if movExtruCheck and novaPos[2] != zAnterior:
                            # Verifica se posicoes AUX nao é None
                            if posicoesAUX:
                                layersM.append(posicoesAUX)
                                layersC.append(colorsAUX)

                                # limpa buffers
                                posicoesAUX = []
                                colorsAUX = []

                            # Atualiza altura anterior (que é a altura da camada que foi adicionada em layersM e C) e o contador de layers
                            zAnterior = novaPos[2]
                            nLayers += 1

                        # Só adiciona aos buffers poscoesAUX e colorAUX se houve mudança de posição
                        if novaPos != posAtual:

                            # se o par de pontos for de extrusão, adicona as cores desse segmento
                            if movExtruCheck:
                                color = self.mapaDeCores(1.0)

                            # se o par de pontos for de travel, adicona as cores desse segmento
                            else:
                                # O colormap coolwarm retorna uma tupla RGBA (R, G, B, Alpha) onde o Alpha (opacidade) vem como 1.0 (100% opaco). Como listas/tuplas são imutáveis, convertemos para lista.
                                travel_color = list(self.mapaDeCores(0.0))

                                # mudando a opacidade
                                travel_color[3] = 0.65

                                # voltando para o formato de tupla
                                color = tuple(travel_color)

                            # adiciona o par de pontos de cada segmento
                            posicoes.append(posAtual)
                            posicoes.append(novaPos)
                            posicoesAUX.append(posAtual)
                            posicoesAUX.append(novaPos)

                            colorsAUX.append(color)
                            colorsAUX.append(color)

                        # atualiza a posAtual
                        posAtual = novaPos

                # Salva a última camada restante no buffer
                # dps que sai do laço, preciso add o que tava no buffer por ultimo pq é referente a ultima camada que só termina quando sai do laço
                if posicoesAUX:
                    layersM.append(posicoesAUX)
                    layersC.append(colorsAUX)

                # Atualizando a var global da classe referente ao numero de camadas
                self.nLayers = len(layersM)

            # Converte as listas de coordenadas e cores de segmentos em arrays np (mais eficiente pra trabalhar com vispy)
            self.gCodePosData = np.array(posicoes, dtype=np.float32)
            # self.gCodeCorData = np.array(colors, dtype=np.float32)

            # mesma coisa que o debaixo, só é mais eficiente: add a 3ª dimensão dos dados que seria a lista que armazena cada camada como elemento
            for move, moveColor in zip(layersM[:nLayers], layersC[:nLayers]):
                self.gCodeLayers.append(np.array(move, dtype=np.float32))
                self.gCodeColorLayers.append(
                    np.array(moveColor, dtype=np.float32))

            # bloco mais simples
            # for i in range(0, nLayers, 1):
            #     self.gCodeLayers.append(np.array(layersM[i], dtype=np.float32))
            #     self.gCodeColorLayers.append(
            #         np.array(layersC[i], dtype=np.float32))

            # habilitando o slider Horizontal
            self.layerSlider.config(state='normal')

            # habilitando o slider Vertical
            self.layerSliderV.config(from_=self.nLayers, to=1)
            self.layerSliderVar.set(self.nLayers)
            self.layerSliderV.config(state='normal')

            # Inicializa na ultima camada
            self.simularLayerV(str(nLayers))

            # Habilita a visualização das linhas de travel e aplica o estado atual do checkbox
            self.chkTravel.config(state='normal')
            if not self.mostrarTravelVar.get():
                self.atualizar_cores_visualizacao()

            # Ajuste de camera
            # Pega a coordenada mínima que aparece em todos os eixos das coordenadas na lista de gcode
            x_min, y_min, z_min = np.min(self.gCodePosData, axis=0)
            # Pega a coordenada máxima que aparece em todos os eixos das coordenadas na lista de gcode
            x_max, y_max, z_max = np.max(self.gCodePosData, axis=0)

            # calcula ponto médio da peça
            centro_peca = [
                (x_min + x_max) / 2,
                (y_min + y_max) / 2,
                (z_min + z_max) / 2
            ]

            # Pega o valor da coordenada máxima entre os 3 eixos
            tamanho_peca = max(x_max - x_min, y_max - y_min, z_max - z_min)

            # centraliza a camera
            self.vispy_view.camera.center = centro_peca

            # ajuste da distância da camera
            self.vispy_view.camera.distance = tamanho_peca * 1

        # tratamento de erro
        except Exception as e:
            messagebox.showerror("Erro ao Ler G-Code",
                                 f"Não foi possível analisar o arquivo: {e}")
            self.gcodeLabelStatusSv.set("Erro ao carregar arquivo.")
            self.layerSlider.config(state='disabled')
            self.layerSliderV.config(state='disabled')

    def atualizar_cores_visualizacao(self):
        if not self.gCodeColorLayers:
            return

        # Define opacidade: 0.65 quando marcado, 0.0 (invisível) quando desmarcado
        novo_alpha = 0.65 if self.mostrarTravelVar.get() else 0.0

        # Varre as cores dos vértices de cada camada do gcode
        for cores_camada in self.gCodeColorLayers:

            # Essas duas linhas utilizam uma técnica muito comum e poderosa da biblioteca NumPy chamada Indexação Booleana (Boolean Masking). Ela permite filtrar e modificar milhares de valores simultaneamente sem precisar escrever laços for lentos.
            # cores_camada é uma matriz de formato (N, 4), onde N é o número de vértices daquela camada e 4 são os canais de cor RGBA (Red, Green, Blue, Alpha/Opacidade).
            # No colormap coolwarm: travel (0.0) tem Red < 0.5; extrusão (1.0) tem Red > 0.5

            # O símbolo : antes da vírgula significa "pegue todas as linhas" (todos os vértices da camada).
            # O 0 depois da vírgula significa "pegue apenas a coluna 0" (o canal Red).
            # cores_camada[:, 0] = uma lista unidimensional apenas com os valores de vermelho para cada vértice
            # mascara_travel = lista cores_camada[:, 0] só que para os vértices com valor de Red < 0.5 (travel) ele substituia o valor para "True" e se for maior (Extrusão) ele substitui para "False"
            mascara_travel = cores_camada[:, 0] < 0.5

            # Ao passar mascara_travel no lugar do índice das linhas, o NumPy seleciona apenas as linhas onde a máscara é True e atualiza o canal Alpha de cada uma dessas linhas (visualização do travel), ignorando completamente as linhas False
            cores_camada[mascara_travel, 3] = novo_alpha

            # Uma alternativa clássica a essas duas linhas seria (recursos do Numpy):
            # for i in range(len(cores_camada)):
            #    if cores_camada[i][0] < 0.5:
            #        cores_camada[i][3] = novo_alpha
            # Porém, em um arquivo G-code grande (com 200.000 vértices), o for em Python executaria 200.000 iterações lentas toda vez que você clicasse no checkbox. Com a máscara booleana, o NumPy executa toda essa operação em código C compilado de uma única vez, levando frações de milissegundo.

        # Redesenha a visualização atual respeitando a posição do slider vertical
        self.simularLayerV(str(self.currentLayer))
        # self.simularGcodeVispy(str(int(self.layerSliderVarH.get())))

    def gerar_malha_extrusao(self, pontos_segmentos: np.ndarray, largura: float = 0.4, altura: float = 0.2):
        # Separa os pontos iniciais (pares: 0, 2, 4...) e finais (ímpares: 1, 3, 5...)
        p0 = pontos_segmentos[0::2]
        p1 = pontos_segmentos[1::2]
        m = len(p0)

        # Calcula o vetor direção (dx, dy) no plano XY e o comprimento de cada segmento
        direcao = p1[:, :2] - p0[:, :2]
        comprimento = np.linalg.norm(direcao, axis=1, keepdims=True)
        comprimento = np.where(comprimento == 0, 1.0, comprimento)

        # Calcula o vetor perpendicular unitário (-dy, dx) para expandir a largura (W) para os lados
        perp_xy = np.column_stack(
            [-direcao[:, 1], direcao[:, 0]]) / comprimento
        offset_w = np.column_stack(
            [perp_xy * (largura / 2.0), np.zeros(m, dtype=np.float32)])

        # Deslocamento do chanfro: rebaixa as bordas superiores em um fator da altura para criar o vinco entre filamentos
        chanfro_factor = 0.25
        offset_chanfro = np.array(
            [0.0, 0.0, altura * chanfro_factor], dtype=np.float32)

        # Deslocamento vertical total para a base do filamento
        offset_h = np.array([0.0, 0.0, altura], dtype=np.float32)

        # 1. Bordas superiores externas (levemente rebaixadas pelo chanfro)
        v0 = p0 + offset_w - offset_chanfro
        v1 = p0 - offset_w - offset_chanfro
        v2 = p1 - offset_w - offset_chanfro
        v3 = p1 + offset_w - offset_chanfro

        # 2. Base inferior do filamento
        v4 = p0 + offset_w - offset_h
        v5 = p0 - offset_w - offset_h
        v6 = p1 - offset_w - offset_h
        v7 = p1 + offset_w - offset_h

        plane_factor = 0.05
        # 3. Platô central superior (na altura Z exata, ocupando um fator da largura total)
        v8 = p0 + (offset_w * plane_factor)
        v9 = p0 - (offset_w * plane_factor)
        v10 = p1 - (offset_w * plane_factor)
        v11 = p1 + (offset_w * plane_factor)

        # Empilha os 12 vértices de cada segmento -> formato (M*12, 3)
        vertices = np.stack(
            [v0, v1, v2, v3, v4, v5, v6, v7, v8, v9, v10, v11],
            axis=1
        ).reshape(-1, 3).astype(np.float32)

        # Define os 14 triângulos (faces) do prisma chanfrado
        faces_base = np.array([
            # Platô central superior (mais iluminado)
            [8, 9, 10], [8, 10, 11],
            [0, 8, 11], [0, 11, 3],    # Rampa/chanfro esquerdo (sombra suave)
            [9, 1, 2], [9, 2, 10],     # Rampa/chanfro direito (sombra suave)
            [0, 3, 7], [0, 7, 4],      # Lateral vertical esquerda
            [1, 5, 6], [1, 6, 2],      # Lateral vertical direita
            [0, 4, 5], [0, 5, 1],      # Tampa inicial
            [3, 2, 6], [3, 6, 7],      # Tampa final
        ], dtype=np.uint32)

        # Como cada segmento agora tem 12 vértices (antes eram 8), o salto do offset passa a ser * 12
        offsets = (np.arange(m, dtype=np.uint32) * 12)[:, None, None]
        faces = (faces_base[None, :, :] + offsets).reshape(-1, 3)

        return vertices, faces

    def simularLayerV(self, sliderValStr):

        # pega o valor setado no slider vertical e converte pra int
        self.currentLayer = int(float(sliderValStr))

        # atualiza o numero que aparece na label do sliderV pro valor da camda setada atual
        self.layerSliderValorV.config(text=f"{self.currentLayer}")

        # Se o slider estiver no zero, não há o que concatenar
        if self.currentLayer <= 0:

            self.vispy_linha_visual.visible = False
            self.vispy_extrusao_mesh.visible = False
            self.vispy_sombra_mesh.visible = False
            return

        # Pega todas as camadas do início até a camada atual de uma vez só
        # O fatiamento [:self.currentLayer] vai do índice 0 até o índice desejado -1
        camadas_para_unir = self.gCodeLayers[:self.currentLayer]
        cor_camadas = self.gCodeColorLayers[:self.currentLayer]

        # Concatena todas elas de uma só vez no eixo das linhas (axis=0)
        gCodeAcumulado = np.concatenate(camadas_para_unir, axis=0)
        gCodeAcumuladoCor = np.concatenate(cor_camadas, axis=0)

        # inicializa a camada selecionada com o slider horizontal em 100%
        self.simularGcodeVispy(str(len(self.gCodeLayers[self.currentLayer-1])))

        # Se o botão de travel estiver habilitado (true), ele carrega as linhas visuais que contém os travel movs
        if self.mostrarTravelVar.get():

            # renderizando gcode das camadas até a camda atual definida pelo o usuário no sliderV
            self.vispy_linha_visual.visible = True

            # Envia os dados pro Vispy, relacionando cada par de coordenadas de movimento com o respectivo par de cor
            self.vispy_linha_visual.set_data(
                pos=gCodeAcumulado,
                color=gCodeAcumuladoCor,
                connect='segments'
            )

        # Filtra apenas os vértices de EXTRUSÃO (onde canal Vermelho R > 0.5), descartando os travels
        # mascara_extrusão é uma lista onde pega todos os vértices de extrusão (canal 0 (Red) do RGB > 0.5) e coloca true, para os vertices com R < 0.5 coloca false
        mascara_extrusao = gCodeAcumuladoCor[:, 0] > 0.5
        # Atualiza gCodeAcumuladoSup pra ter somente os vertices identificados com true (extrusão neste caso)
        gCodeAcumulado = gCodeAcumulado[mascara_extrusao]

        # Gera a malha 3D para todas as camadas anteriores de uma vez
        verts, faces = self.gerar_malha_extrusao(
            gCodeAcumulado, largura=0.4, altura=0.2)

        # Aplica a cor vermelha na mesh de extrusão
        self.vispy_extrusao_mesh.visible = True
        self.vispy_extrusao_mesh.set_data(
            vertices=verts,
            faces=faces,
            # Cinza escuro com sombreamento 3D
            color=(1.0, 0.0, 0.0, 1.0)
        )

        # Se a camada atual não for a primeira, ele habilita a construção da sombra das camadas anteriores
        if self.currentLayer > 1:

            # pegas as camadas (coordenadas e cores) até a anterior a atual (pq é a sombra)
            camadas_para_unir_Sup = self.gCodeLayers[:self.currentLayer-1]
            cores_para_unir_Sup = self.gCodeColorLayers[:self.currentLayer-1]

            # concatena todos os movs das camdas e cores em vetores Numpy
            gCodeAcumuladoSup = np.concatenate(camadas_para_unir_Sup, axis=0)
            gCodeAcumuladoCorRef = np.concatenate(cores_para_unir_Sup, axis=0)

            # Filtra apenas os vértices de EXTRUSÃO (onde canal Vermelho R > 0.5), descartando os travels
            # mascara_extrusão é uma lista onde pega todos os vértices de extrusão (canal 0 (Red) do RGB > 0.5) e coloca true, para os vertices com R < 0.5 coloca false
            mascara_extrusao_sombra = gCodeAcumuladoCorRef[:, 0] > 0.5
            # Atualiza gCodeAcumuladoSup pra ter somente os vertices identificados com true (extrusão neste caso)
            gCodeAcumuladoSup = gCodeAcumuladoSup[mascara_extrusao_sombra]

            # Pegamos o número total de linhas acumuladas, como o numero de linhas de comando gcode tem o mesmo numero de linhas das suas respectivas cores de mov, uso a mesma lista (comandos/movs)
            total_linhas = len(gCodeAcumuladoSup)

            # Trava de segurança: se o array final por acaso estiver vazio, não renderiza
            # if total_linhas == 0:
            if total_linhas < 2:
                #     self.vispy_linha_visual2.visible = False
                self.vispy_sombra_mesh.visible = False
                return

            # Criamos a matriz de cores repetindo a 'cor_escolhida' para cada linha do G-code
            # cor_escolhida = np.array([0.0, 0.0, 0.0, 0.5], dtype=np.float32)
            # gCodeAcumuladoCorSup = np.tile(
            #     cor_escolhida, (total_linhas, 1))

            # Desabilita a renderização mas deixa toda a estrutura de visualização construida em segundo plano
            # self.vispy_linha_visual2.visible = False
            # self.vispy_linha_visual2.set_data(
            #     pos=gCodeAcumuladoSup,
            #     color=gCodeAcumuladoCorSup,
            #     # utilizando strip ao inves de segment pq n preciso que a sombra passe pedaço por pedaço das trajetorias e sim que pode gerar de uma vez direto
            #     connect='segments'
            # )

            # Gera a malha 3D para todas as camadas anteriores de uma vez
            verts_sup, faces_sup = self.gerar_malha_extrusao(
                gCodeAcumuladoSup, largura=0.4, altura=0.2)

            # Aplica a cor cinza escuro
            self.vispy_sombra_mesh.visible = False
            self.vispy_sombra_mesh.set_data(
                vertices=verts_sup,
                faces=faces_sup,
                color=(0.25, 0.25, 0.25, 0.5)
            )

        else:
            # Deixa desabilitada a renderização estrutura visual da sombra
            # self.vispy_linha_visual2.visible = False
            self.vispy_sombra_mesh.visible = False
            return

    def simularGcodeVispy(self, sliderValStr):

        try:
            # converte o valor do slider que vem inicialmente com String
            current_vertices = int(float(sliderValStr))
        except ValueError:
            print(
                "Tipo de dado incompativel com 'current_vertices', escreva um valor númerico")

        # se n tiver vértices, renderiza nada e retorna
        if current_vertices <= 0:
            # Esconde em vez de mandar array vazio
            self.vispy_linha_visual.visible = False
            self.vispy_extrusao_mesh.visible = False

            percent = 0.0
            self.layerSliderValor.config(text=f"{percent:.1f} %")

            return

        # Define o total de movs/linhas gcode a serem lidas para a camada atual
        self.layerSlider.config(from_=0,
                                to=len(self.gCodeLayers[self.currentLayer-1]))
        totalVertices = self.layerSlider.cget("to")

        # Inicializa/atualiza o sliderH na linha de comando gcode/mov na parte da escala do sliderH em que o usuario selecionou
        self.layerSliderVarH.set(current_vertices)

        # porcentagem das linhas gcode lidas/ parametrização da visualização da escala em formato de %
        if totalVertices > 0:
            percent = (current_vertices / totalVertices) * 100.0
        else:
            percent = 0.0

        self.layerSliderValor.config(text=f"{percent:.1f} %")

        # se tiver um número impar de coordenadas, remova uma para haver segmentos completos (pares de coordenadas)
        if current_vertices % 2 != 0:
            current_vertices -= 1

        # vars locais para pegar só as linhas gcodes da camada atual definida no sliderV
        gCodeCurrent = self.gCodeLayers[self.currentLayer-1]
        gCodeColorCurrent = self.gCodeColorLayers[self.currentLayer-1]

        # # SE POR ALGUM MOTIVO O ARRAY DA CAMADA VIER VAZIO DE FATO, EVITA O CRASH
        # if len(gCodeCurrent[:current_vertices]) == 0:
        #     self.vispy_linha_visual.visible = False
        #     return

        # # renderizando gcode atual
        # # se a camada atual for > 1, a "sombra" das camadas anteriores renderiza
        # if self.currentLayer > 1:
        #     self.vispy_linha_visual2.visible = True

        # # renderiza a camada atual até as linhas de gcode/movs selecionadas pelo usuario no sliderH
        # self.vispy_linha_visual.visible = True

        # self.vispy_linha_visual.set_data(
        #     pos=gCodeCurrent[:current_vertices],
        #     color=gCodeColorCurrent[:current_vertices],
        #     connect='segments'
        # )

        # Fatia os dados até o movimento selecionado no slider horizontal
        pts_slice = gCodeCurrent[:current_vertices]
        cor_slice = gCodeColorCurrent[:current_vertices]

        # SE POR ALGUM MOTIVO O ARRAY DA CAMADA VIER VAZIO DE FATO, EVITA O CRASH
        if len(pts_slice) == 0:
            self.vispy_linha_visual.visible = False
            self.vispy_extrusao_mesh.visible = False
            return

        # Se a camada atual for > 1, a "sombra" das camadas anteriores renderiza
        if self.currentLayer > 1:
            # self.vispy_linha_visual2.visible = True
            self.vispy_sombra_mesh.visible = True

        # 1. Filtra apenas os pontos de EXTRUSÃO (Red > 0.5) para gerar o volume 3D
        masc_extrusao = cor_slice[:, 0] > 0.5
        pts_extrusao = pts_slice[masc_extrusao]

        if len(pts_extrusao) >= 2:
            verts, faces = self.gerar_malha_extrusao(
                pts_extrusao, largura=0.4, altura=0.2)
            # Pega a cor vermelha da extrusão diretamente do seu colormap
            # cor_extrusao = self.mapaDeCores(1.0)
            cor_extrusao = (1.0, 0.0, 0.0, 1.0)
            self.vispy_extrusao_mesh.set_data(
                vertices=verts, faces=faces, color=cor_extrusao)
            self.vispy_extrusao_mesh.visible = True
        else:
            self.vispy_extrusao_mesh.visible = False

        # 2. Deixa o vispy_linha_visual responsável APENAS pelas linhas de travel
        # Faz uma cópia das cores e zera o Alpha (opacidade) das extrusões para não sobrepor a malha 3D
        # cor_apenas_travel = cor_slice.copy()
        # cor_apenas_travel[masc_extrusao, 3] = 0.0

        # self.vispy_linha_visual.visible = True
        # self.vispy_linha_visual.set_data(
        #     pos=pts_slice,
        #     color=cor_apenas_travel,
        #     connect='segments'
        # )

        # 2. Filtra apenas os segmentos de TRAVEL (~masc_extrusao) para o vispy_linha_visual
        pts_travel = pts_slice[~masc_extrusao]
        cor_travel = cor_slice[~masc_extrusao]

        if len(pts_travel) >= 2 and self.mostrarTravelVar.get():
            self.vispy_linha_visual.set_data(
                pos=pts_travel,
                color=cor_travel,
                connect='segments'
            )
            self.vispy_linha_visual.visible = True
        else:
            self.vispy_linha_visual.visible = False
