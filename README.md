# Two-Clicks-AeroThemePlasma

[Explore the Aero website / Explore o site Aero](https://vitormartinsalves.github.io/Two-Clicks-AeroThemePlasma/) · [Nostalgia Explorer](https://vitormartinsalves.github.io/Two-Clicks-AeroThemePlasma/nostalgia.html)

## AeroShell Gadgets / Gadgets do Windows 7

The integrated upstream package provides six desktop widgets: analog clock, CPU meter, sticky notes, RSS feeds, weather and image slideshow. After installing a compatible new release (or building from source), open the desktop widget picker and add the desired gadgets. They are not automatically placed on the desktop. Arch/CachyOS dependencies: `kunitconversion` and `kholidays`. The calendar is not yet implemented upstream. No Vista profile is included.

Créditos: catpswin56, WackyIdeas e colaboradores AeroShell. Consulte [CREDITS.md](./CREDITS.md) e [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md). A release deve conter os seis gadgets; versões antigas são recusadas pelo instalador atualizado.

# English

This repository is a customized AeroThemePlasma distribution focused on reducing the number of manual steps required to install and tune a Windows 7 Aero-style KDE Plasma setup, especially on Arch/CachyOS systems.

The goal is not to replace the original project or claim authorship over the theme. This repository exists as a more direct personal/testing build with helper scripts that automate parts that usually need to be done manually after installation.

## Credits to the original project

The theme, Plasma/KWin components, plasmoids, assets, and most of the code belong to the original project:

- Original repository: https://gitgud.io/aeroshell/atp/aerothemeplasma
- Official read-only GitHub mirror: https://github.com/aeroshell-desktop/aerothemeplasma
- Original project: AeroThemePlasma, by the AeroShell group

This repository preserves the original credits below and should be treated as a fork/customization. If you want to follow upstream development, official issues, licensing details, and canonical documentation, use the original GitGud repository.

## Purpose of this repository

This repository exists to make the setup closer to "two clicks":

- install common dependencies automatically on Arch/CachyOS when possible
- re-run scripts on the host when the terminal is inside a Flatpak sandbox
- download and install precompiled components by default; source builds are opt-in
- generate installation manifests to make uninstall/debug easier
- automate optional terminal tweaks to look closer to the Windows 7 Command Prompt
- create a `winfetch` wrapper based on `fastfetch --logo "Windows 7"`

## Changes made in this fork

### Main installer

[install.sh](./install.sh) was rewritten to be more defensive and automated:

- uses `bash` with `set -Eeuo pipefail`
- detects when the terminal is inside Flatpak and tries to re-run on the host through `flatpak-spawn` or `host-spawn`
- prevents direct execution as root
- detects `sudo` or `doas`
- installs common dependencies on Arch/CachyOS with `pacman -S --needed`
- supports `--skip-deps` to skip dependency installation
- supports `--no-host-spawn` to prevent re-execution outside the sandbox
- supports `--skip-x11`, preserving the upstream option
- clones or updates helper repositories in `repos/` only with `--build-from-source`
- uses a shared CMake helper for source builds and CI; installs binary releases by default
- copies manifests to `manifest/`
- applies a small local patch to KWin component CMakeLists files to remove `add_definitions(${Qt6Widgets_DEFINITIONS})` when needed
- updates the MIME database in `/usr/share/mime`

### Terminal setup

[scripts/setup_terminal.sh](./scripts/setup_terminal.sh) was added to automate the optional terminal setup documented upstream:

- adds a managed block to `~/.bashrc`
- optionally configures `fish` with `--fish`
- creates the Konsole profile `AeroThemePlasma.profile`
- creates the `WindowsCommandPrompt` color scheme
- installs the TerminalVector font with `--install-font`
- creates `~/.local/bin/winfetch` as a wrapper for `fastfetch --logo "Windows 7"`
- adds `~/.local/bin` to `PATH` through the managed shell block

Usage:

```bash
bash scripts/setup_terminal.sh --install-font
```

### Documentation

[INSTALL.md](./INSTALL.md) received a note pointing to `scripts/setup_terminal.sh`, so the terminal setup does not need to be done fully by hand.

### What is not included

Geckium is not included in this repository. It remains an external project by AngelBruni:

- https://github.com/angelbruni/Geckium

If you want to use Geckium together with AeroThemePlasma, install it separately by following Geckium's official documentation. This repository does not redistribute its files.

## How to use this version

**Fast binary installation (Arch/CachyOS x86_64, Plasma 6.8):**

```bash
bash install.sh
```

The installer downloads the latest [GitHub Release](https://github.com/VitorMartinsAlves/Two-Clicks-AeroThemePlasma/releases), verifies SHA-256, checks KDE/Qt ABI versions and installs runtime dependencies only. No compiler, CMake or Ninja is needed. If the release is missing or incompatible, it stops without compiling. CachyOS requires compatible upstream versions; different package revisions are allowed but binary compatibility is not guaranteed. The existing system library replacement behavior still applies; back up your system and follow the uninstall instructions to restore distro packages.

For developers or unsupported distributions, explicitly request a source build:

```bash
bash install.sh --build-from-source
```

Without automatic dependency installation:

```bash
bash install.sh --skip-deps
```

Without X11 components:

```bash
bash install.sh --skip-x11
```

Optional terminal setup:

```bash
bash scripts/setup_terminal.sh --install-font
```

After installation, restart the Plasma session.

### Flickering title bar (blur conflict)

If the title bar background flickers continuously while the buttons and text stay stable, the native KWin **Blur** effect is probably running together with **Aero Glass Blur**. Both effects blur the same decoration and conflict, which makes translucent title bars flicker.

`install.sh` now disables the native blur when Aero Glass Blur is enabled. To fix an existing installation without reinstalling, run:

```bash
bash scripts/fix_blur_conflict.sh
```

You can also do it in System Settings → Desktop Effects: disable **Blur** and keep **Aero Glass Blur** enabled.

## Warning

This project changes system components, themes, KWin, Plasma, and the terminal if you run the helper scripts, and it can break your session if used with a different Plasma version than expected. Make a backup before using it.

---

# Portugues

Este repositorio e uma distribuicao personalizada do AeroThemePlasma com foco em reduzir o numero de passos manuais para instalar e ajustar o visual Windows 7 Aero em KDE Plasma, especialmente em sistemas Arch/CachyOS.

O objetivo nao e substituir o projeto original nem reivindicar autoria sobre o tema. A ideia deste repo e manter uma versao mais direta para uso pessoal/testes, com scripts auxiliares para automatizar partes que normalmente precisam ser feitas na mao depois da instalacao.

## Creditos ao projeto original

Todo o tema, componentes Plasma/KWin, plasmoids, assets e a maior parte do codigo pertencem ao projeto original:

- Repositorio original: https://gitgud.io/aeroshell/atp/aerothemeplasma
- Espelho GitHub oficial/read-only: https://github.com/aeroshell-desktop/aerothemeplasma
- Projeto original: AeroThemePlasma, do grupo AeroShell

Este repo preserva os creditos originais abaixo e deve ser tratado como fork/customizacao. Se voce quer acompanhar desenvolvimento upstream, issues oficiais, licenca e documentacao canonica, use o repositorio original no GitGud.

## Intuito deste repo

Este repo existe para deixar o setup mais proximo de "dois cliques":

- instalar dependencias comuns automaticamente em Arch/CachyOS quando possivel
- reexecutar scripts no host quando o terminal estiver dentro de sandbox Flatpak
- baixar e instalar componentes pre-compilados por padrao; compilacao local opcional
- gerar manifestos de instalacao para facilitar uninstall/debug
- automatizar ajustes opcionais do terminal para ficar mais parecido com o Command Prompt do Windows 7
- criar um wrapper `winfetch` baseado em `fastfetch --logo "Windows 7"`

## Alteracoes feitas neste fork

### Instalador principal

O [install.sh](./install.sh) foi reescrito para ser mais defensivo e automatizado:

- usa `bash` com `set -Eeuo pipefail`
- detecta terminal dentro de Flatpak e tenta reexecutar no host com `flatpak-spawn` ou `host-spawn`
- impede execucao direta como root
- detecta `sudo` ou `doas`
- instala dependencias comuns em Arch/CachyOS com `pacman -S --needed`
- aceita `--skip-deps` para pular dependencias
- aceita `--no-host-spawn` para impedir reexecucao fora do sandbox
- aceita `--skip-x11`, preservando a opcao upstream
- clona ou atualiza os repositorios auxiliares em `repos/` apenas com `--build-from-source`
- usa uma funcao comum de CMake no CI e no modo fonte; instala releases binarios por padrao
- copia manifestos para `manifest/`
- aplica um pequeno patch local nos CMakeLists dos componentes KWin para remover `add_definitions(${Qt6Widgets_DEFINITIONS})` quando necessario
- atualiza o banco MIME em `/usr/share/mime`

### Ajuste de terminal

Foi adicionado [scripts/setup_terminal.sh](./scripts/setup_terminal.sh) para automatizar a parte opcional do terminal documentada pelo upstream:

- adiciona bloco controlado ao `~/.bashrc`
- opcionalmente configura `fish` com `--fish`
- cria perfil do Konsole `AeroThemePlasma.profile`
- cria esquema de cores `WindowsCommandPrompt`
- instala a fonte TerminalVector com `--install-font`
- cria `~/.local/bin/winfetch` como wrapper para `fastfetch --logo "Windows 7"`
- coloca `~/.local/bin` no `PATH` pelo bloco do shell

Uso:

```bash
bash scripts/setup_terminal.sh --install-font
```

### Documentacao

O [INSTALL.md](./INSTALL.md) recebeu uma nota apontando para `scripts/setup_terminal.sh`, para que o ajuste de terminal nao precise ser feito todo manualmente.

### O que nao esta incluido

Geckium nao esta incluido neste repo. Ele continua sendo um projeto externo de AngelBruni:

- https://github.com/angelbruni/Geckium

Se voce quiser usar Geckium junto com AeroThemePlasma, instale separadamente seguindo a documentacao oficial do Geckium. Este repositorio nao redistribui os arquivos dele.

## Como usar esta versao

**Instalacao binaria rapida (Arch/CachyOS x86_64, Plasma 6.8):**

```bash
bash install.sh
```

O instalador baixa a ultima [release do GitHub](https://github.com/VitorMartinsAlves/Two-Clicks-AeroThemePlasma/releases), verifica SHA-256, confere as versoes ABI do KDE/Qt e instala apenas dependencias de execucao. Nao precisa de compilador, CMake ou Ninja. Se nao houver release compativel, encerra sem compilar. No CachyOS, as versoes upstream devem corresponder; revisoes diferentes de pacotes sao aceitas, mas nao garantem compatibilidade binaria. A substituicao de bibliotecas do sistema continua existindo; faca backup e siga as instrucoes de desinstalacao para restaurar os pacotes da distro.

Para desenvolvedores ou distros sem binarios, a compilacao precisa ser solicitada explicitamente:

```bash
bash install.sh --build-from-source
```

Sem instalar dependencias automaticamente:

```bash
bash install.sh --skip-deps
```

Sem componentes X11:

```bash
bash install.sh --skip-x11
```

Ajuste opcional do terminal:

```bash
bash scripts/setup_terminal.sh --install-font
```

Depois da instalacao, reinicie a sessao do Plasma.

### Barra de titulo cintilando (conflito de blur)

Se o fundo da barra de titulo fica piscando sem parar enquanto os botoes e o texto continuam normais, provavelmente o efeito **Blur** nativo do KWin esta ativo junto com o **Aero Glass Blur**. Os dois borram a mesma decoracao e entram em conflito, o que faz a barra translucida cintilar.

O `install.sh` agora desativa o blur nativo quando o Aero Glass Blur esta ativo. Para corrigir uma instalacao existente sem reinstalar, rode:

```bash
bash scripts/fix_blur_conflict.sh
```

Voce tambem pode fazer isso em Configuracoes do Sistema → Efeitos de Area de Trabalho: desative **Blur** e mantenha **Aero Glass Blur** ativado.

## Aviso

Este projeto altera componentes de sistema, temas, KWin, Plasma e terminal se voce executar scripts auxiliares, e pode quebrar sua sessao se usado em uma versao de Plasma diferente da esperada. Faca backup antes de usar.

---

# AeroThemePlasma upstream README

## Microsoft® Windows™ is a registered trademark of Microsoft® Corporation. This name is used for referential use only, and does not aim to usurp copyrights from Microsoft. Microsoft Ⓒ 2026 All rights reserved. All resources belong to Microsoft Corporation.

## Introduction

This is a project which aims to recreate the look and feel of Windows 7 as much as possible on KDE Plasma, whilst adapting the design to fit in with modern features provided by KDE Plasma and Linux.

ATP is in constant development and testing, it has been tested on:

- Arch Linux x64 and other Arch derivatives
- Plasma 6.8.0, KDE Frameworks 6.30.0, Qt 6.11.2
- 96 DPI scaling, multi monitor
- Wayland, X11 (Before Plasma 6.8)

## This software comes "as is" without warranty of any kind. It's always recommended to make backups of your system just in case. I am not responsible for broken systems, please proceed with caution.

The Plasma 5 version of ATP is available as a tag in this repository, however it is unmaintained and no longer supported.

If you find my work valuable consider donating:

<a href='https://ko-fi.com/M4M2NJ9PJ' target='_blank'><img height='42' style='border:0px;height:42px;' src='https://storage.ko-fi.com/cdn/kofi2.png?v=3' border='0' alt='Buy Me a Coffee at ko-fi.com' /></a>

[AeroThemePlasma](https://github.com/aeroshell-desktop/aerothemeplasma) and all of its AeroShell components are available as read-only [GitHub mirrors](https://github.com/aeroshell-desktop/).

## Installation

See [INSTALL.md](./INSTALL.md) for a detailed installation guide.

## Credits 

Huge thanks to everyone who helped out along the way by contributing, testing, providing suggestions and generally making ATP possible:

### Forked code

- Intika's [Digital Clock Lite](https://store.kde.org/p/1225135/) plasmoid
- [Adhe](https://store.kde.org/p/1386465/), [oKcerG](https://github.com/oKcerG/QuickBehaviors) and [SnoutBug](https://store.kde.org/p/1720532) for making SevenStart possible
- Zren's [Win7 Show Desktop](https://store.kde.org/p/2151247) plasmoid
- [Mirko Gennari](https://store.kde.org/p/998614), DrGordBord and [bionegative](https://www.pling.com/p/998823) for making SevenBlack possible
- DrGordBord's [Windows 7 Kvantum](https://store.kde.org/p/1679903) theme
- [taj-ny](https://github.com/taj-ny)'s [kwin-effects-forceblur](https://github.com/taj-ny/kwin-effects-forceblur)

### Contributors
- [Souris-2d07](https://gitgud.io/souris) for making the following: 
    - Cursor theme
    - Plymouth theme (old)
    - SDDM theme
    - KWin decoration theme
    - Most KWin C++ effects
    - Other minor KWin features and scripts
- [That Linux Dude Dominic Hayes](https://github.com/dominichayesferen) for making the following: 
    - Lock screen UI 
    - Icon theme
- [catpswin56](https://gitgud.io/catpswin56/) for help with SevenTasks, Sound Mixer plasmoid, Gadgets menu, Polkit UAC skin, as well as many more contributions
- [QuinceTart10](https://github.com/QuinceTart10) and [Gamer95875](https://github.com/Gamer95875) for making the sound themes
- (In collaboration with) [kfh83](https://github.com/kfh83), [TorutheRedFox](https://github.com/TorutheRedFox) and [ALTaleX](https://github.com/ALTaleX531/dwm_colorization_calculator/blob/main/main.py) for figuring out accurate Aero glass blur and colorization effects
- [AngelBruni](https://github.com/angelbruni) for contributing several SVG textures, most notably the clock in DigitalClockLite Seven
- [ricewind012](https://github.com/ricewind012/) for .bashrc Microsoft Windows header
- [furkrn](https://gitgud.io/furkrn) for creating and maintaining the [Plymouth theme](https://github.com/furkrn/PlymouthVista)
- [IcyGuidance](https://gitgud.io/IcyGuidance) for designing the notification badges in SevenTasks

### Special Thanks 

- [MondySpartan](https://www.deviantart.com/mondyspartan/art/Windows-10-Year-2010-Edition-1016859431) for inspiring the notification design

### Contributing 

If you with to contribute in any way, please read [CONTRIBUTING](./CONTRIBUTING.md) for more details.

### Cool projects you should really check out

- [Geckium](https://github.com/angelbruni/Geckium) by AngelBruni
- [Aero UserChrome](https://gitgud.io/souris/aero-userchrome) by Souris (Geckium in combination with Aero UserChrome works well with AeroThemePlasma)
- [VistaThemePlasma](https://gitgud.io/aeroshell/vtp/vistathemeplasma/) by catpswin56
- [LonghornThemePlasma](https://gitgud.io/catpswin56/longhornthemeplasma) by catpswin56
- [VB1ThemePlasma](https://gitgud.io/catpswin56/vista-beta-plasma) by catpswin56
- [Harmony](https://gitgud.io/catpswin56/harmony) by catpswin56
- [SMOD Themes](https://gitgud.io/catpswin56/smod-themes) by catpswin56, a collection of themes that can be used with the SMOD window decoration theme
- [X6Shell](https://gitgud.io/x6shell) by catpswin56
- [Ice2K.sys](https://toiletflusher.neocities.org/ice2k/) by 0penrc
- [AeroThemePlasma-Nix](https://github.com/nyakase/aerothemeplasma-nix/) by [nyakase](https://github.com/nyakase)

## Vista variant

Initially I wanted to make a Vista variant of AeroThemePlasma but [catpswin56](https://gitgud.io/catpswin56) beat me to it, use [VistaThemePlasma](https://gitgud.io/aeroshell/vtp/vistathemeplasma) if you want a Vista theme.

## Aero apps for AeroThemePlasma
To install most of these, the commands to run after cloning are: 

```
cmake -DCMAKE_INSTALL_PREFIX=/usr -B build . 
cmake --build build
sudo cmake --install build
```

### Complete re-creations
- [Linux Explorer](https://github.com/actuallyaridan/linux-explorer) by ActuallyAridan
- [Control Panel](https://github.com/actuallyaridan/linux-control) by ActuallyAridan
- [Device Manager](https://github.com/actuallyaridan/linux-devmgmt) by ActuallyAridan
- [Windows 7 Minesweeper](https://github.com/actuallyaridan/linux-minesweeper) by ActuallyAridan
- [TuxManager](https://github.com/benapetr/TuxManager) (task manager) by benapetr
- [Gadgets](https://gitgud.io/catpswin56/win-gadgets) by catpswin56
- [execbin](https://gitgud.io/catpswin56/execbin) (run dialog) by catpswin56
- [LinVer](https://gitgud.io/wackyideas/linver) (version dialog)

### KDE app forks
- [Aero Dolphin](https://gitgud.io/atmk/dolphin-aero) by Albert Tomanek
- [Aero GwenView](https://gitgud.io/atmk/gwenview-aero) by Albert Tomanek
- [Aero KolourPaint](https://invent.kde.org/albert-tomanek/kolourpaint/-/tree/saribbon-aero) by Albert Tomanek

### Other Aero Apps
- [Aero App Store](https://gitgud.io/atmk/app-store/-/tree/flatpak?ref_type=heads) by Albert Tomanek

### Development Libraries
- [libAeroQt](https://gitgud.io/atmk/libaero-qt) -- Re-usable QtWidgets and QML components for writing Aero apps. Also contains function to make glassy window headers.
- [SARibbon](https://github.com/czyt1988/SARibbon) -- Ribbon control for Qt. Gets styled by libAeroQt.

## Screenshots

### Desktop

![desktop](screenshots/desktop.png)

### Start Menu

![start_menu](screenshots/start_menu.png)
![start_menu_search](screenshots/start_menu_search.png)
![start_menu_apps](screenshots/start_menu_apps.png)
![start_menu_openshell](screenshots/start_menu_openshell.png)

### Clock

![clock](screenshots/clock.png)

### System Tray

![battery](screenshots/battery.png)
![systray](screenshots/system_tray.png)

### Sound Mixer 

![mixer](screenshots/mixer.png)
![mixer_expanded](screenshots/mixer_expanded.png)

### Notifications 

![notification](screenshots/notification.png)
![notification-progress](screenshots/notification-progress.png)

### Desktop Icons 

![desktop-icons](screenshots/icons.png)

### Lockscreen 

![lockscreen](screenshots/lockscreen.png)

### Aero Peek

![aero-peek](screenshots/peek.png)

### Alt-Tab Switcher

![alt-tab](screenshots/alt-tab.png)

### Colorization 

![colorization](screenshots/colorization.png)
Regular colorization:
![regular-colorization](screenshots/aeroblur.png)
Basic colorization:
![basic-colorization](screenshots/aeroblursimple.png)
Maximized opaque colorization:
![maximized-colorization](screenshots/aeroblur_opaque.png)

### Decorations

![decorations](screenshots/decorations.png)

Decoration themes:

![decoration-themes](screenshots/smod_theme.png)

### Gadgets 

![gadgets](screenshots/gadgets.png)

### Network details

![network-details](screenshots/network-details.png)

### Librewolf

![librewolf](screenshots/geckium.png)

### User Account Control (Polkit)

![uac](screenshots/uac.png)
![uac-trusted](screenshots/uac-trusted.png)

### Taskbar

![taskbar](screenshots/jumplist.png)
![taskbar_tooltips](screenshots/seventasks_media.png)
![taskbar_inactive](screenshots/seventasks_inactive.png)
![taskbar_compact](screenshots/seventasks_compact.png)


## Aparência dos aplicativos Wine

A instalação normal aplica a integração opcional ao prefixo Wine existente
(`WINEPREFIX` ou `~/.wine`), tanto no modo binário quanto no modo fonte.
Wine não é instalado como dependência e prefixos inexistentes não são criados.
Para atualizar apenas Wine, sem recompilar ou instalar o Plasma:

```bash
git pull --ff-only
bash install.sh --wine-only
```

O módulo usa o tema VistaVG Ultimate se ele já estiver instalado no prefixo;
caso contrário, utiliza o estilo visual fornecido pelo Wine (quando disponível).
Também aplica uma paleta azul-cinza aos controles clássicos e ajusta os seis
LOGFONTs de interface para 9 pt a 96 DPI, usando Segoe UI local quando disponível
ou uma fonte livre já instalada. Não é uma cópia do tema nativo do Windows.

É possível fornecer um arquivo de tema local compatível com o motor uxtheme
(por exemplo, um estilo MSStyles de formato 3 compatível com seu Wine) e fontes
obtidas legalmente, sem redistribuição no projeto:

```bash
python3 scripts/wine_aero.py --prefix "$HOME/.wine"     --theme "/caminho/tema.msstyles" --font-dir "/caminho/fontes"
```

O diretório opcional de fontes usa os nomes `segoeui.ttf`, `segoeuib.ttf`,
`segoeuii.ttf`, `segoeuiz.ttf`, `segoeuil.ttf`, `seguisb.ttf`, `seguisym.ttf`.
O arquivo regular é obrigatório nesse modo. Valores alternativos do tema podem
ser selecionados com `--color-name` e `--size-name`. O Wine precisa suportar
o formato do arquivo; o script não converte estilos do Windows.
Também é possível passar `ATP_WINE_THEME`, `ATP_WINE_FONT_DIR` e
`ATP_WINE_BIN` ao instalador para selecionar recursos locais/runner.

O backup persistente registra exclusivamente as configurações alteradas e
arquivos adicionados em `${XDG_STATE_HOME:-$HOME/.local/state}/aerothemeplasma/wine/`.
A restauração preserva alterações posteriores e não substitui o registro inteiro.
Para restaurar apenas Wine:

```bash
python3 scripts/wine_aero.py --restore
```

Para cada prefixo personalizado (inclusive novos prefixos, após inicializá-los),
use `--prefix /caminho/do/prefixo` com o runner Wine correspondente. Prefixos
Proton/Flatpak não são modificados automaticamente. Feche os programas antes de
aplicar ou restaurar e reabra depois; o script não mata processos Wine nem altera
a versão do Windows. Aplicativos que desenham controles próprios podem ignorar
parte ou todo o estilo. Use `bash install.sh --skip-wine` para não aplicar
a integração e `bash uninstall.sh --skip-wine` para preservá-la na desinstalação.


## Wallpaper padrão do AeroThemePlasma

O tema global Windows 7 style (`authui7`) contém um wallpaper próprio, com
a arte Aero já disponível no repositório como fallback. A sessão Aero também
aplica o fundo aos desktops existentes na primeira entrada após a instalação
ou alteração da imagem, sem sobrescrever escolhas posteriores em cada login.

Para usar sua imagem WebP pessoal (por exemplo, a imagem oficial do Windows 7
obtida legalmente), salve o arquivo localmente e passe seu caminho:

```bash
bash install.sh --wallpaper="$HOME/Downloads/windows-7-official-3840x2160-13944.webp"
```

Para atualizar uma instalação existente sem recompilar ou baixar os binários:

```bash
git pull --ff-only
bash install.sh --wallpaper-only --wallpaper="$HOME/Downloads/windows-7-official-3840x2160-13944.webp"
```

O nome acima é detectado automaticamente na pasta do repositório, Downloads ou
Imagens. A imagem pessoal permanece apenas no diretório de dados do usuário
(`~/.local/share/wallpapers/AeroThemePlasmaWallpaper` por padrão); não é
redistribuída nas releases. O perfil KDE padrão não recebe a aplicação automática
da sessão Aero. Se já tiver configurado um fundo personalizado no KDE, selecione
a opção de wallpaper do tema nas configurações de aparência.
