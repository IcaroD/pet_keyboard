# Godot Pet (Python)

Um pet de desktop no estilo Kurokat/Bongo Cat: o mascote do Godot, de pelúcia, fica atrás de um teclado 60%.
Ele digita quando você digita (a tecla certa afunda) e mexe o mouse quando você mexe o seu.

Funciona no **Linux** e no **Windows**, sem instalar bibliotecas extras.

![Prévia do Godot Pet](preview.png)

> **Projeto de fã, não oficial.** Não tem ligação com a Godot Foundation nem com o projeto Godot Engine.
> "Godot" é marca registrada da Godot Foundation.

**Privacidade:** para animar, o pet lê o teclado e o mouse do computador. Ele usa só *qual* tecla foi apertada,
no momento em que ela é apertada. Nada é gravado em arquivo e nada é enviado pela rede.

## Windows

1. Instale o Python 3 pelo site oficial (python.org). Ele já traz o tkinter.
2. Copie a pasta do projeto para o Windows.
3. Dê dois cliques em `run_windows.bat`, ou rode `python godot_pet.py`.

No Windows, o pet funciona assim:
- reage ao teclado e ao mouse mesmo sem foco, sem precisar de administrador;
- o fundo é transparente, e os cliques fora do mascote atravessam a janela;
- para sair, clique com o botão direito no pet e escolha **Sair**.

## Linux

Usa o Python do sistema (`/usr/bin/python3`) com GTK3 e cairo, que já vêm no Ubuntu.

```bash
./run.sh
```

- **Arrastar:** clique com o botão esquerdo e arraste.
- **Menu (sempre no topo / sair):** botão direito.
- Os cliques fora do mascote, do teclado e do mouse atravessam a janela.
- Para gerar só uma imagem: `./run.sh --png pet.png`
- Para testar a versão do Windows (tkinter) no Linux: `./run.sh --tk`. O fundo fica cinza e o pet só reage com foco.

## Teclado e mouse globais

Para reagir mesmo com a janela fora de foco, o pet lê `/dev/input` e só usa os códigos das teclas, sem gravar nada.
Para isso, seu usuário precisa estar no grupo `input`:

```bash
sudo usermod -aG input $USER
```

Depois, saia da sessão e entre de novo.

> Atenção: com o grupo `input`, qualquer programa rodando com o seu usuário pode ler o teclado.
> Sem o grupo, o pet ainda funciona, mas só com a janela em foco.

No Wayland, o pet roda via XWayland (`GDK_BACKEND=x11`) para funcionar "sempre no topo".

## Estrutura do código

| Arquivo | Papel |
|---|---|
| `godot_pet.py` | Ponto de entrada: escolhe a versão GTK (Linux) ou tkinter (Windows) |
| `pet/logic.py` | **Lógica** (compartilhada): estado e animação (patas, teclas, piscar, olhar) |
| `pet/layout.py` | Geometria compartilhada: posição da cabeça, do teclado, do mouse e das teclas |
| `pet/style.py` | **Estilo** (compartilhado): cores e medidas do mascote (olhos, nariz, boca...) |
| `pet/inputs.py` | **Inputs no Linux:** teclado e mouse globais em `/dev/input` |
| `pet/inputs_win.py` | **Inputs no Windows:** teclado e mouse globais via `ctypes` |
| `pet/render.py` | **Estética no Linux:** desenho com cairo |
| `pet/render_tk.py` | **Estética no Windows:** desenho com tkinter |
| `pet/window.py` | Janela GTK (Linux) |
| `pet/window_tk.py` | Janela tkinter (Windows) |

O caminho de um evento é: inputs → `PetState.on_key/on_button/on_move` → `PetState.update()` → render.
As duas versões usam os mesmos códigos de tecla (evdev), a mesma lógica e o mesmo `style.py`.

## Licença e créditos

- Código: [MIT](LICENSE).
- O visual da cabeça é baseado no logo do Godot, de Andrea Calabró, licenciado sob
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). O desenho aqui é uma releitura vetorial feita no código.
