---
name: edicao-video
description: Fluxo completo de edição de vídeo para Premiere, em ordem fixa. Pergunta primeiro o formato (/reels, vertical, horizontal etc.), instala e roda o whisperx para transcrever, faz a decupagem (takes, trechos, off) e gera o XML para conferir no Premiere, e só depois faz animações, brolls, textos e legendas. Use quando o usuário pedir para editar um vídeo, montar reels, decupar, gerar XML do Premiere, transcrever com whisperx, fazer legendas ou "passo a passo" de edição.
---

# Edição de vídeo (decupagem → XML → finalização)

Ordem fixa. Não pule etapas e não gere animação, broll, texto ou legenda antes de o XML estar aprovado no Premiere.

## Etapa 0: perguntar o formato (sempre primeiro)

Antes de qualquer comando, pergunte à pessoa, em uma mensagem só:
- **Formato de saída:** /reels (vertical 1080x1920, 9:16), vertical, horizontal (1920x1080, 16:9), outro?
- **Duração-alvo** e **plataforma** (Instagram, YouTube, site etc.), se ela já souber.
- **O que é o material:** pasta dos brutos (câmera, celular), se há takes de reserva e se existe off (voz sem imagem).

Use a resposta para fixar resolução, fps e nomes das sequências. Não assuma.

## Etapa 1: instalar o whisperx

Pré-requisitos: Python 3.10+ e ffmpeg no PATH. GPU NVIDIA com CUDA é recomendada.

```powershell
python -m venv C:\ferramentas\whisperx-env
C:\ferramentas\whisperx-env\Scripts\activate
pip install --upgrade pip
pip install whisperx
ffmpeg -version
```

Se a GPU não estiver disponível, use `device="cpu"` e `compute_type="int8"` (mais lento). Confirme a instalação com `whisperx --help` antes de seguir.

## Etapa 2: transcrever e decupar

1. Extraia o áudio de cada take (mono, canal de voz) e transcreva em português com timestamps por palavra. O script de referência é `scripts/transcrever.py` (usa faster-whisper, mesmo modelo `large-v3`; o whisperx entra para alinhamento de palavras quando instalado).
2. Gere `transcricao.json` com `start`, `end` e `words` por segmento.
3. Confira palavras com confiança baixa (`p < 0.6`) e início de clipes que o Whisper pode ter pulado: `scripts/palavras.py <clipe>` lista palavra, tempo e confiança.
4. Monte a decupagem: para cada take, escolha o trecho limpo (sem "peraí", retomadas, frases cortadas), anote o trecho na fonte (in/out), a parte (ENTRADA, OFF 1…, ENCERRAMENTO) e a fala.
5. Escreva o documento de decupagem (`DECUPAGEM.md`) com a tabela de tempos, o motivo de cada take escolhido e os descartados.

## Etapa 3: gerar o XML e conferir no Premiere

1. Gere o XML com `scripts/gerar_xml.py` (sequências no formato da etapa 0). Regras já aprendidas:
   - Áudio da câmera com dual-mono: cada clipe usa só o canal 1, mono, pan no centro, para a voz não sair dobrada.
   - Vídeo de câmera girada: rotação -90° e escala 50% quando for o caso.
   - Off entra só como áudio na A1 quando a imagem for a mão na lente.
   - Um marcador por trecho com o nome e o texto falado.
2. Rode `scripts/conferir.py`: valida estrutura (links, canal 1 nos áudios), monta o áudio da sequência a partir dos in/out e re-transcreve para checar se nenhuma palavra foi cortada.
3. Entregue o XML e peça à pessoa para importar no Premiere (Arquivo › Importar) e confirmar: forma de onda na A1, duração, sequência certa. **Não avance sem o OK.**

Ajuste os caminhos (`RAIZ`, `X`, `OUT`) dos scripts para a pasta do projeto antes de rodar. Os scripts foram copiados do projeto MARCA e têm caminhos fixos desse projeto.

## Etapa 4: finalização (só após o OK do XML)

Na ordem:
1. **Animações** (câmera, zoom, tracking) e recortes com IA, se pedidos. Ver a skill `ia-video` para BEN2, MediaPipe e profundidade.
2. **Brolls** entram por cima da fala, com o tempo marcado na decupagem.
3. **Textos** grandes e nomes, com fonte do projeto e posição conferida no formato escolhido na etapa 0.
4. **Legenda:** gerada a partir de `transcricao.json`, sem palavras que já saem em texto grande (evita repetição), grafia de nomes conferida com a pessoa.

Depois de cada entrega, mostre o que mudou e peça confirmação antes da próxima.

## Caderno de aprendizados

Mantenha `aprendizados.md` na pasta do projeto. Formato:
`- [ ] <etapa> · <o que foi pedido, com contexto> · <dd/mm>`
Ao aplicar: `- [x] … → <onde entrou>`. Só deste vídeo: `- [-] …`.

Antes de começar um projeto, leia o caderno do projeto anterior para não repetir erros já corrigidos (ex.: dual-mono, card que tremia com o tracking, nomes com grafia errada).

## Regras gerais
- Nunca apague, mova ou renomeie os brutos.
- Nunca diga que um XML foi testado no Premiere sem a pessoa confirmar.
- Ao tocar em nome ou fala, confira a grafia com a pessoa antes de colocar em texto.
