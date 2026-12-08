# Site de download do app (Vercel)

Página estática que serve o APK do app Securitas para instalação direta,
publicada no projeto **`securitas-download`**:

- Produção: <https://securitas-download.vercel.app>
- Projeto Vercel: `securitas-download` (`prj_cGJhnxPfFWv4c2PCaB9duZwAwdxw`)

É um site **estático** (sem framework, sem função serverless) — o APK de 25 MB é
servido como asset de CDN, mais rápido e robusto do que rotear o arquivo pela
function da API. O QR Code da página aponta para esta URL dedicada.

## O que é versionado aqui

| Arquivo | Papel |
|---|---|
| `index.html` | Página de download (estilo + botão + QR). Referencia `logo.png`, `qr.png`, `qr-instalacao.png` e o APK relativamente. |
| `logo.png` | Logo original (fundo #232323), ainda usado como fonte. |
| `logo-shield.png` | Blindagem com fundo transparente — é o que a página exibe no topo (e o que entra no centro do QR). |
| `qr.png` | QR Code (1219 px) que aponta para o **APK** `…/securitas-app-debug.apk`, com a blindagem do app no centro. |
| `qr-instalacao.png` | Cartaz 1080×1527 (proporção A4) com o QR, nome do app, passos de instalação e link — é o arquivo para imprimir/projetar na apresentação. |
| `qr.svg` | O mesmo QR em vetor, para impressão em grande formato. |
| `gerar-qr.py` | Gera `qr.png`, `qr-instalacao.png` e `qr.svg`, e copia o `qr.png` para as páginas espelho. |
| `vercel.json` | Config de build estático (clean URLs, sem framework). |
| `deploy.sh` | Copia o APK da fonte e faz `vercel deploy --prod`. |
| `.gitignore` | Mantém o APK copiado e `.vercel/` fora do versionamento. |

## O APK não é versionado

O binário de 25 MB **não** entra no Git (ignorado por `*.apk`). A **fonte de
verdade** continua em [`backend/public/download/securitas-app-debug.apk`](../backend/public/download/securitas-app-debug.apk).
No momento do deploy, `deploy.sh` copia esse arquivo para cá e o publica como
asset estático — assim o site fica autocontido (mesma origem) sem inflar o repo.

## Regenerar o QR Code

O QR aponta direto para o APK (escanear já baixa o arquivo). Se a URL ou o nome
do APK mudar, ajuste `APK_URL` em `gerar-qr.py` e rode de novo
(requer `pip install qrcode pillow`):

```bash
python3 gerar-qr.py
```

O script usa correção de erro **H (30%)**, então a blindagem no centro não
compromete a leitura — verificado com `zbarimg` de 1219 px até 140 px, com
desfoque e rotação de 8°. Ele também copia o `qr.png` para
[`docs/download/`](../docs/download/) e [`backend/public/download/`](../backend/public/download/).

## Versão exibida na página

Os pills (`v1.0 (debug)`, `25 MB`, `Android 8+`) são texto fixo no `index.html`.
Ao publicar um APK novo, atualize-os JUNTO com a cópia do binário em
`backend/public/download/` — o `deploy.sh` sempre publica o APK de lá.

## Deploy

```bash
VERCEL_TOKEN=<token> ./deploy.sh
```

O script falha se o APK fonte não existir, e espera que o projeto
`securitas-download` já exista na Vercel. Se ele for apagado, recrie-o com o
mesmo nome (framework: nenhum) e o mesmo `projectId` em `.vercel/project.json`
antes de deployar.
