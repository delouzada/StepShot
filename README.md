# StepShot

Aplicativo desktop Windows em Python/Tkinter para registrar passos de teste com screenshots, texto digitado, janela ativa e evidências técnicas opcionais via Chrome DevTools Protocol.

## Requisitos

- Windows 10/11
- Python 3.11+
- Google Chrome ou Microsoft Edge para recursos CDP

## Instalação

```powershell
pip install -r requirements.txt
```

## Execução

```powershell
python main.py
```

## Perfis de captura

- `Simples`: screenshots, mouse, teclado e janela ativa.
- `Híbrido recomendado`: adiciona URL, título, console e network filtrado.
- `Web / DevTools completo`: habilita HTML e captura técnica mais completa.
- `Personalizado`: deriva do perfil híbrido e permite ajustes finos.

## Chrome com Remote Debugging

Chrome:

```bat
start chrome.exe --remote-debugging-port=9222 --remote-allow-origins=http://localhost:9222 --user-data-dir="C:\temp\chrome-step-recorder"
```

Edge:

```bat
start msedge.exe --remote-debugging-port=9222 --remote-allow-origins=http://localhost:9222 --user-data-dir="C:\temp\edge-step-recorder"
```

## Fluxo básico

1. Escolha a pasta base de saída.
2. Selecione o tipo de captura.
3. Preencha os metadados do relatório.
4. Inicie a gravação.
5. Use `F8` para captura manual, `F9` para pausar/continuar e `Esc` para terminar.
6. Revise os passos, gere o relatório HTML e exporte ZIP se necessário.

## Estrutura gerada

Cada gravação cria uma pasta própria em `output/` com:

- `relatorio_passos.html`
- `manifest.json`
- `session.json`
- `config_usada.json`
- `app.log`
- subpastas para screenshots, páginas, console, network, requests, responses e eventos CDP

## Limitações conhecidas

- O app é voltado para Windows.
- A captura global depende de permissões do sistema e do ambiente gráfico.
- O CDP só funciona com navegadores Chromium iniciados com remote debugging.
- Alguns bodies e responses podem ser indisponíveis dependendo do momento do evento ou da política do navegador.

## Build EXE

```powershell
pyinstaller --onefile --windowed --name StepShot main.py
```
