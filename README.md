# CamControl

[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE) [![Open Source](https://img.shields.io/badge/open%20source-sim-brightgreen.svg)](https://github.com/lczz1n/camcontrol)

App de janela para Windows que mostra câmeras IP via RTSP, controla PTZ por ONVIF e detecta movimento, com histórico em CSV e gravação de clipes.

Este projeto é **open source**, sob a licença MIT: qualquer pessoa pode usar, modificar e distribuir.

## Recursos

- Até 2 câmeras lado a lado (layout fixo, configurável no `config.json`)
- Setas PTZ (passo curto via ONVIF): cima, baixo, esquerda, direita, zoom, home e parar
- Detecção de movimento com sensibilidade ajustável, caixa destacada na tela e clipe `.mp4`
- Histórico persistente em `events.csv` e retenção automática de 7 dias das gravações
- Reconexão automática quando o stream cai
- Alertas claros quando a configuração está inválida ou a câmera está offline

## Requisitos

- Windows 10/11
- Câmeras IP que exponham RTSP (obrigatório) e ONVIF PTZ (opcional, só para as setas)

## Instalação

**Opção 1 — instalador:** baixe `CamControl-Setup-x.y.z.exe` nas releases e execute. Ele cria atalhos no menu Iniciar e (opcionalmente) na área de trabalho, e pode iniciar com o Windows.

**Opção 2 — do código-fonte** (precisa de Python 3.12):

```powershell
run.bat
```

O `run.bat` cria o ambiente `.venv` e instala as dependências na primeira execução.

## Configuração

Instalado, o app usa `%APPDATA%\CamControl\config.json` (o menu **Arquivos** abre o arquivo). Rodando do código, usa `config.json` na raiz do projeto. Na primeira execução a configuração padrão é copiada automaticamente.

```json
{
  "cameras": [
    {
      "name": "Camera 1",
      "rtsp_url": "rtsp://usuario:senha@192.168.1.10:8554/profile0",
      "onvif_url": "http://192.168.1.10:6688/onvif/device_service",
      "username": "admin",
      "password": "sua_senha",
      "ptz": true
    }
  ],
  "motion": { "sensitivity": 50, "min_area": 800 },
  "display_fps": 15,
  "ptz_step": 0.05,
  "reconnect_seconds": 5
}
```

| Campo | Descrição |
| --- | --- |
| `rtsp_url` | Stream de vídeo (use o sub-stream se estiver pesado). |
| `onvif_url` | Serviço ONVIF da câmera. Descobrir com ONVIF Device Manager. |
| `ptz` | `true` habilita as setas (exige `onvif_url` e credenciais). |
| `motion.sensitivity` | 1–100; maior = detecta menos movimento. |
| `ptz_step` | Tamanho do passo das setas (ajuste fino). |

## Segurança

- As credenciais ficam em **texto puro** no `config.json`, na sua máquina. Não compartilhe esse arquivo.
- O app se comunica apenas com as câmeras, na rede local.

## Limitações

- O PTZ depende do modelo da câmera expor o serviço ONVIF PTZ; as setas aparecem desabilitadas quando não há suporte.
- Testado com dois modelos YGTechnology (Fullhan). Outras marcas podem usar caminhos RTSP diferentes.
- Stream principal em alta resolução (HEVC) pode pesar; o sub-stream é recomendado.
- Câmeras baratas limitam o número de conexões RTSP simultâneas (feche outros viewers).

## Desenvolvimento

```powershell
# testes
.venv\Scripts\python -m unittest discover -s tests -v

# instalador (requer Inno Setup 6)
packaging\build.bat
```

## Licença

MIT.

## Contribuições

Feito por:

- **lczz1n** ([@lczz1n](https://github.com/lczz1n)) — autor e mantenedor
- **OpenCode** — agente de IA que auxiliou no desenvolvimento (código, testes e documentação)

Sugestões e correções são bem-vindas: abra uma *issue* ou um *pull request*. Veja [CONTRIBUTING.md](CONTRIBUTING.md).
