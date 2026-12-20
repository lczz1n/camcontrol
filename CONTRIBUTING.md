# Como contribuir

Obrigado pelo interesse! Este projeto é open source (MIT) e contribuições são bem-vindas.

## Reportar problema

Abra uma *issue* com:

- O que aconteceu e o que você esperava
- Modelo da câmera (marca/linha), se for problema de vídeo ou PTZ
- Mensagem de erro / print da janela
- Versão do Windows e do Python (se estiver rodando pelo código)

**Não cole senhas nem o seu `config.json` real** nas issues.

## Enviar código

1. Faça um *fork* e crie uma branch: `git checkout -b minha-melhoria`
2. Mantenha o estilo do projeto (Python 3.12, sem dependências novas sem necessidade).
3. Rode os testes antes de abrir o PR:
   ```powershell
   .venv\Scripts\python -m unittest discover -s tests -v
   ```
4. Abra o *pull request* descrevendo o que mudou e por quê.

## Ideias que ajudariam

- Suporte a mais de 2 câmeras
- Suporte a áudio bidirecional (depende do backchannel RTSP da câmera)
- Tradução da interface para inglês
- Caminhos RTSP de outras marcas no README
