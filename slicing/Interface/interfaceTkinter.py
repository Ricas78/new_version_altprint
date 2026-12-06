import tkinter as tk
from tkinter import ttk
import os
import sys
import sv_ttk
# from gcodewindow import GcodeWindow
from gcodewindow2 import GcodeWindow
# from parameterswindow import ParametersWindow
from parameterswindowCopy import ParametersWindow
from Auxiliar_classes.sub_window import SubWindow

if getattr(sys, 'frozen', False):
    APP_PATH = os.path.dirname(sys.executable)
    ASSET_PATH = sys._MEIPASS
else:
    APP_PATH = os.path.abspath(".")
    ASSET_PATH = APP_PATH


class MainWindow:

    def __init__(self, window: tk.Tk):
        self.window = window
        self.window.title("AltPrint V2.0")
        self.window.geometry("800x600")
        self.style = ttk.Style(self.window)
        self.tema = "light"

        # aplicar tema
        sv_ttk.set_theme(self.tema)

        # tela-container na mainWindow pra add os botões
        self.conTela = ttk.Frame(self.window, padding="10")
        self.conTela.pack(fill='x', side='top')
        self.conTela.columnconfigure(1, weight=1)
        self.conTela.columnconfigure(3, weight=1)

        # Making a Notebook
        self.notebook = ttk.Notebook(window)
        self.notebook.pack(expand=True, fill='both',
                           side='top', pady=5, padx=10)
        # quando o usuário trocar de aba após mudar o tema, a cor de fundo pendente é aplicada com segurança já com o canvas mapeado e ativo
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_changed)

        # Making sub-windows
        self.w1 = ParametersWindow(self.notebook, self.window)
        # self.w2 = StlWindow(self.notebook)
        self.w3 = GcodeWindow(self.notebook, self.window,
                              self.w1.labelContainers[1])

        # Adicionar abas ao notebook
        self.notebook.add(self.w1.subwindow, text="Parameters set")
        # self.notebook.add(self.w2, text="STL viewer")
        self.notebook.add(self.w3.subwindow, text="Gcode viewer")

        # botão com recurso de troca de modo claro-escuro
        self.iconeTema = tk.PhotoImage(
            file=os.path.join(ASSET_PATH, "slicing\Interface\mudarTema.png"))

        self.botaoTema = ttk.Button(
            self.conTela, image=self.iconeTema, command=lambda: [self.mudarTema_Window_Comum(), self.mudarTema_Window(self.w1), self.mudarTema_Window(self.w3)])
        self.botaoTema.grid(row=0, column=6, padx=5, pady=5)
        # Tip: sempre que for usar a função lambda como um lista de chamada de funções, se agluma função n tiver parametro de entrada, coloque os parenteses vazios para ele ler e exercutar a função

    def mudarTema_Window_Comum(self):
        if self.tema == "dark":
            self.tema = "light"

        else:
            self.tema = "dark"

        # aplicar tema
        sv_ttk.set_theme(self.tema)

    def mudarTema_Window(self, subwindow: SubWindow):
        # aplicar tema na animação do gcode
        if subwindow.vispyCanvas is None:
            return
        if (self.tema == "dark"):
            bg_color = "#2B2B2B"
        else:
            bg_color = "#F0F0F0"

        # Garante que o contexto OpenGL deste canvas específico esteja ativo antes de qualquer comando (alterar bgcolor) e só redesenhe o canvas da aba que está realmente visível na tela (deixando a aba oculta atualizar apenas quando o usuário clicar nela).
        native_widget = subwindow.vispyCanvas.native

        if native_widget.winfo_ismapped():
            native_widget.tkMakeCurrent()
            subwindow.vispyCanvas.bgcolor = bg_color
            subwindow.vispyCanvas.update()

        else:
            # Se a aba estiver oculta, apenas guarda a cor para aplicar quando a aba for exibida
            subwindow._pending_bgcolor = bg_color

    # event (um objeto enviado automaticamente pelo Tkinter contendo informações sobre o evento <<NotebookTabChanged>>, obrigatório na assinatura mesmo que não seja usado diretamente dentro da função).
    def on_tab_changed(self, event):

        # Identificação da aba que o usuário acabou de clicar
        aba_atual = self.notebook.index(self.notebook.select())
        # Mapeamento para o objeto SubWindow: Seleciona qual instância da sua classe contém o canvas 3D correspondente à aba ativa
        subwindow = self.w1 if aba_atual == 0 else self.w3

        # checar se o objeto subwindow possui o atributo vispyCanvas e se ele já foi inicializado (is not None). Isso evita um AttributeError caso alguma aba ainda não tenha criado sua cena 3D
        if getattr(subwindow, "vispyCanvas", None) is not None:

            # Acesso ao widget nativo do Tkinter: O vispyCanvas é uma abstração do VisPy. A propriedade .native retorna o widget real do Tkinter que hospeda a janela OpenGL por baixo dos panos (uma instância de VispyCanvas herdada de pyopengltk.OpenGLFrame)
            native_widget = subwindow.vispyCanvas.native

            # Troca de contexto OpenGL: Como há mais de um canvas OpenGL no mesmo programa, a placa de vídeo (GPU) precisa saber em qual "tela" os próximos comandos gráficos devem ser executados. tkMakeCurrent() informa ao driver OpenGL que o contexto da aba recém-selecionada agora é o contexto ativo, evitando que comandos de um canvas vazem para o outro e causem GL_INVALID_VALUE.
            native_widget.tkMakeCurrent()

            # Checagem de tema pendente: Verifica se o atributo temporário _pending_bgcolor foi criado naquela subwindow
            if hasattr(subwindow, "_pending_bgcolor"):

                # Aplicação da nova cor de fundo: Agora que a aba está visível na tela e com seu contexto OpenGL ativo, altera a cor de fundo do cenário 3D para o valor guardado
                subwindow.vispyCanvas.bgcolor = subwindow._pending_bgcolor

                # Limpeza da flag: Remove o atributo _pending_bgcolor do objeto subwindow usando del para que o código saiba que a pendência já foi resolvida e não precise reatribuir a cor novamente nas próximas trocas de aba.
                del subwindow._pending_bgcolor

            # Renderização da tela para atualizar a imagem
            subwindow.vispyCanvas.update()


if __name__ == "__main__":
    janela = tk.Tk()
    inte = MainWindow(janela)
    janela.mainloop()
