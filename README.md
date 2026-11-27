# Auto Legendas

Aplicativo desktop gratuito para transcrever vídeos localmente e criar legendas
para **Reels** e **YouTube**. Os vídeos não são enviados para servidores.

## Estado atual

Versão atual: **V2.0.1 (0.2.1)**.

- português, inglês e detecção automática;
- seleção de vários vídeos de uma vez;
- importação de todos os vídeos de uma pasta;
- fila sequencial com status individual;
- continuação automática quando um item falha;
- reutilização do modelo Whisper durante toda a fila;
- nomes de saída seguros, sem sobrescrever resultados existentes;
- preservação da faixa de áudio original, sem recodificação;
- preservação dos timestamps de áudio e vídeo para evitar perda de sincronia;
- três níveis de qualidade;
- perfil Reels em 9:16, com fundo desfocado e destaque por palavra;
- perfil YouTube, preservando o formato original;
- exportação de SRT;
- exportação de MP4 com legenda permanente;
- processamento local com faster-whisper;
- interface simples para Windows 10/11.

Cada vídeo produz seu próprio arquivo SRT e MP4. A pasta selecionada não é
percorrida recursivamente: vídeos dentro de subpastas precisam ser adicionados
separadamente.

## Requisitos para desenvolvimento

- Python 3.11 ou 3.12;
- FFmpeg com o filtro `libass`;
- internet apenas no primeiro uso, para baixar o modelo Whisper.

## Executar pelo código-fonte

```powershell
py -3.11 -m venv .venv
.venv\Scripts\activate
python -m pip install -e ".[dev]"
auto-legendas
```

O modelo escolhido é baixado automaticamente no primeiro uso e salvo no cache
do usuário. Modelos não ficam armazenados neste repositório.

## Gerar o executável

O workflow `build-windows.yml` gera automaticamente um pacote para Windows no
GitHub Actions. Ele baixa uma distribuição completa do FFmpeg, inclui os
executáveis no pacote e publica um artefato ZIP.

Também é possível compilar manualmente:

```powershell
pyinstaller --noconfirm --windowed --name AutoLegendas ^
  --collect-all faster_whisper --collect-all ctranslate2 --collect-all av ^
  --add-binary "C:\caminho\ffmpeg.exe;bin" ^
  src\auto_legendas\main.py
```

## Privacidade

A transcrição acontece no próprio computador. Somente o download inicial do
modelo usa a internet.

O Whisper apenas lê o áudio para gerar os tempos e textos. Na exportação, o
aplicativo copia diretamente a faixa de áudio do vídeo original e não utiliza
um áudio temporário ou recodificado.

## Tecnologias

- [faster-whisper](https://github.com/SYSTRAN/faster-whisper)
- [PySide6](https://doc.qt.io/qtforpython-6/)
- [FFmpeg](https://ffmpeg.org/)
- [PyInstaller](https://pyinstaller.org/)
