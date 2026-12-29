![Forja](banner.png)

# ⚒️ Forja • Dungeon Defenders 1

**1.0.0-beta.1** · Windows x64 · Offline · Português / English / Español / Français

Edit local hero, tower and equipment stats from a small desktop panel. Back up your save first. Choose the Windows ZIP under **Releases → Assets**, extract it and open **Forja.exe**. Python is bundled. See the [multilingual manual](Manual.txt).

## 🎮 Como começar

1. Faça uma cópia do seu save com o jogo fechado.
2. Em **Releases → Assets**, baixe **Forja-1.0.0-beta.1-Windows-x64.zip**. O ZIP automático “Source code” contém apenas o projeto.
3. Extraia tudo e abra **Forja.exe**. O instalador opcional **Instalar.cmd** cria um atalho no Iniciar.
4. Escolha o idioma e o perfil. Para usar o painel, entre na taverna em **Local** e selecione o executável Win32 do jogo. Para exportar uma cópia, feche o jogo.

## 🧭 Compatibilidade

| Perfil | Recursos | Validação nesta beta |
|---|---|---|
| 10.10.1 Win32 | Personagem, nível, proteção geral, equipamentos, pets, atributos de armas compatíveis, mana e novas torres | Leitura e interface verificadas. Sem teste completo de combate |
| 10.8.0 Win32 | Pontos do herói e das torres | Experimental, sem teste ao vivo |
| Cópia 10.1.x até 10.10.x e outras 10.x | Bônus de herói e torre em um item por cópia, apenas save v49 reconhecido | Experimental. Exportação em memória conferida com dois saves. Sem confirmação de carregamento no jogo |

O número da versão sozinho não garante compatibilidade. O painel verifica a compilação. Os perfis de cópia usam o mesmo leitor e não habilitam edições ao vivo. Executáveis Win64 do jogo não são aceitos.

## 🛡️ Uso e privacidade

Somente jogo local offline. Não use em Ranked, Open ou multiplayer. Este projeto independente não tem vínculo oficial com o jogo. O uso pode causar perda de progresso. Use por sua conta e risco, sem garantia. Os autores não assumem responsabilidade por danos.

A Forja lê o save e, no modo ao vivo, acessa e altera a memória do jogo. Não implementa telemetria, login ou envio de arquivos. Backups e exportações persistem em `%LOCALAPPDATA%\ForjaDD`. Não publique saves, registros pessoais ou imagens com nomes de usuário. Consulte o [manual](Manual.txt) para restauração e remoção.

## 🧪 Feedback

Abra uma **Issue** com versão do jogo, perfil escolhido, idioma, passos para reproduzir e resultado esperado. Exemplo de título: “10.8.0 • painel não identifica o herói”. Oculte qualquer informação pessoal. Nunca anexe seu save ou o jogo.

## 🧰 Para quem desenvolve

Windows x64 com Python 3.14 e Tk. Execute `python -B Forja.py` na raiz. Para gerar o aplicativo em ambiente separado, instale PyInstaller 6.22.3 e use

```powershell
python -m PyInstaller --onefile --windowed --icon forja.ico --add-data "forja.ico:." Forja.py
```

Distribua somente Forja.exe, Instalar.cmd, Manual.txt e Notices.txt juntos. Confira os avisos de dependências ao mudar o runtime.

## ✨ Créditos

- Idealização, direção e testes de jogo — responsável pelo projeto Forja, com identidade preservada.
- Assistência de programação, tradução, revisão e documentação — OpenAI Codex.
- Arte original do projeto — geração de imagens da OpenAI.
- Python, Tcl/Tk e PyInstaller — [avisos de terceiros](Notices.txt).

[Histórico](CHANGELOG.md) · [Manual](Manual.txt)
