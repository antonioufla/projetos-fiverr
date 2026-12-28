# promax / site

- **Tipo:** demonstração de landing de upsell (pós-venda via WhatsApp)
- **URL:** https://promax.viralmedia.vip
- **Status:** em desenvolvimento (v2)

## Escopo
Landing page mobile-first do **Promax Stream**: TV ao vivo, filmes e séries em um só app.
Hero cinematográfico com foto real, catálogo em pôsteres, comparação de gastos, multitelas,
planos (anual em destaque / semestral / mensal) e ativação em 3 passos + FAQ.
Todos os CTAs abrem o WhatsApp +55 31 95348-0200 com mensagem pré-preenchida.
Página com `noindex, nofollow` (subdomínio de upsell/demo). Sem banco e sem framework.
Imagens em `app/static/img/`, servidas em `/static/` com cache.
Kit de criativos em `/ads` (também `/ads/`): 15 imagens e 5 vídeos em `app/static/ads/`,
com download único em `/ads/baixar-tudo.zip` (gerado na hora, sem zip duplicado no git).
O zip inclui as peças, `legendas-e-roteiros.txt` e o Brief Blindado (`brief-promax-llm.md` e `.docx`).
Brief formatado para LLM em `/ads/brief` (também `/ads/brief/`), com `noindex, nofollow`.
Cada card de `/ads` mostra texto principal, título, descrição, CTA, destino e o passo a passo da peça.

## Páginas legais e rodapé
Páginas enxutas em `/privacidade` e `/termos` (também `/privacidade.html` e `/termos.html`),
com o mesmo tema da landing e `noindex, nofollow`. Textos em `app/privacidade.html` e
`app/termos.html`, fáceis de editar. Rodapé de todas as páginas com os dados oficiais da operadora
(MASTER-TV VIDEO CABO LTDA, CNPJ 71.144.083/0003-00, Rua Goiás, 1134, Centro, Divinópolis/MG) e links para Termos de Uso,
Privacidade, Cancelamento e reembolso (`/cancelamento`, página própria; a âncora
`/termos#cancelamento` continua na seção 11 dos Termos) e Perguntas frequentes (`/faq`, 18 perguntas;
a landing mostra 6 destaques). Textos baseados no documento final de 24/12/2026, sem placeholders. Abaixo dos planos, linha
"Pagamento via Pix para MASTER-TV VIDEO CABO LTDA, sem cartão de crédito e sem fidelidade."

## Pixel da Meta, eventos e cookies
O Pixel fica desligado enquanto `META_PIXEL_ID` estiver vazio. Com o ID definido (somente dígitos),
as páginas públicas (`/`, `/faq`, `/termos`, `/privacidade`, `/cancelamento`) carregam o snippet
base, `PageView` e os eventos `ViewContent`, `Lead`, `InitiateCheckout` e `Contact`.
`/ads` e `/ads/brief` não recebem o Pixel. Cliques de plano disparam `InitiateCheckout`, nunca `Purchase`.
O aviso de cookies permite aceitar ou recusar a medição (`localStorage`); a recusa chama
`fbq('consent', 'revoke')` e impede o carregamento nas visitas seguintes.

Para ativar depois de criar o Pixel/Dataset na conta de anúncios:
1. No servidor 133, edite `/opt/projetos-fiver/promax/site/.env.secrets` e acrescente
   `META_PIXEL_ID=SEU_ID_AQUI` (o arquivo permanece no servidor e não vai para o Git).
2. Reinicie o container `fiverr-promax-site` (o próximo deploy também lê `.env.secrets`).
3. Confira no Gerenciador de Eventos da Meta, em "Testar eventos", a URL `https://promax.viralmedia.vip/`.

O `Dockerfile` declara `META_PIXEL_ID` vazio por padrão. O deploy repassa o ID se ele estiver no
ambiente ou em `projeto.env`. Sem o ID, o site segue no ar sem `fbevents.js`.
