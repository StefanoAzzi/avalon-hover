# Avalon Hover

Ajudante para as Estradas de Avalon do Albion Online. Passe o mouse sobre o nome de uma Avalon e veja o tier, os baús, as masmorras e os recursos dela, com dados do [albionroads.com](https://www.albionroads.com).

> [!WARNING]
> **PT:** Projeto independente, sem ligação com a Sandbox Interactive (criadora do Albion Online) nem com o albionroads.com. O app **não mexe no jogo**: não abre, não lê e não altera os arquivos, a memória ou a conexão do Albion Online. Ele só lê o que já aparece na sua tela, como um print. Por isso, a princípio, não há motivo para o BattlEye implicar com ele. Mas o suporte do Albion Online **não disse que o app vai dar ban e também não garantiu que não vai**. Use por sua conta e risco.
>
> **EN:** Independent project, not affiliated with Sandbox Interactive (the developer of Albion Online) or albionroads.com. The app **does not touch the game**: it does not open, read or change Albion Online's files, memory or connection. It only reads what is already shown on your screen, like a screenshot. So, in principle, BattlEye has no reason to flag it. However, Albion Online support **did not say the app will get you banned, and did not guarantee that it won't**. Use at your own risk.

## O que ele faz

- **Popup ao passar o mouse:** tier, baús (dourado, azul e verde), masmorras e recursos de coleta da Avalon.
- **Rota da Black:** em zonas da Black, mostra quantos mapas faltam até a Royal e por qual portal sair.
- **Favoritos:** dentro de uma Avalon, `Ctrl+Alt+F` favorita a Avalon em que você está. Depois, o popup dela aparece em amarelo.
- **Meu guia:** com o mapa aberto (`N`), `Ctrl+Alt+S` salva o print de uma Avalon que não está no albionroads. O app conta os baús e os recursos sozinho e pede para você confirmar.
- **Painel e bandeja:** o app roda em segundo plano, com um ícone de portal perto do relógio. O painel permite pausar, atualizar a lista de Avalons e trocar os atalhos.
- **Português e inglês:** o idioma segue o do Windows e pode ser trocado no painel.
- **Mapa online do grupo (opcional):** entre com o Discord, crie um grupo e mande o código para os amigos. Você aprova ou recusa cada pedido de entrada. Com o salvamento ligado, ao passar o mouse num portal de Estrada o app salva a conexão entre o mapa em que você está e o destino, com o tempo até fechar. A tecla `,` abre o mapa do grupo por cima do jogo.
- **Sugestões e erros:** um botão no painel mostra como falar com o autor, pelo Discord (`batatada`) ou pelas Issues do GitHub.

O app nunca envia teclas nem cliques para o jogo. Tudo o que acontece no Albion é feito por você.

> [!CAUTION]
> **PT:** O salvamento automático do mapa online vem **desligado**. Em 2022, a equipe do Albion Online disse que ferramentas que pegam automaticamente nomes de zonas ou conexões das Estradas não são permitidas, e que anotar à mão é permitido. Ligar essa opção pode levar a aviso, expulsão ou banimento. Use só se aceitar esse risco.
>
> **EN:** Automatic saving for the online map is **off by default**. In 2022, Albion Online staff said that tools which automatically get zone names or Roads connections are not allowed, while taking notes by hand is allowed. Turning this option on may lead to a warning, kick or ban. Only use it if you accept that risk.

## Como instalar

1. Baixe o **Avalon Hover Setup.exe** na página de [Releases](../../releases/latest).
2. Abra o instalador e clique em Avançar até o fim. Ele baixa sozinho o Python portátil e as bibliotecas, então leva alguns minutos.
3. No final, marque **Abrir o Avalon Hover**.

Não precisa instalar o Python. Na primeira vez, o app também baixa a lista de Avalons do albionroads.

Se o Windows mostrar **"O Windows protegeu o computador"**, clique em **Mais informações** e depois em **Executar assim mesmo**. O aviso aparece porque o instalador não tem uma assinatura digital paga.

Para desinstalar, use **Configurações > Aplicativos > Avalon Hover**.

## O que o suporte do Albion Online disse

**PT:** Consultado sobre este app, o suporte respondeu que não aprova nem verifica programas de terceiros e que eles são usados por conta e risco de cada jogador. Informou também que, se o BattlEye (o anti-cheat do jogo) detectar algo suspeito, pode dar um aviso, expulsar do jogo ou aplicar um banimento, e que avisos demais podem levar a um banimento permanente. Nem a Sandbox Interactive nem o albionroads.com aprovam, testam ou se responsabilizam por este app, e o autor também não se responsabiliza por avisos, expulsões ou banimentos.

**EN:** When asked about this app, support replied that it does not approve or check third-party programs and that they are used at each player's own risk. It also stated that if BattlEye (the game's anti-cheat) detects anything suspicious, it may issue a warning, kick you from the game or issue a ban, and that too many warnings can lead to a permanent ban. Neither Sandbox Interactive nor albionroads.com approves, tests or takes responsibility for this app, and the author is not responsible for any warnings, kicks or bans either.

## Créditos

Este projeto foi desenvolvido por StefanoAzzi com ajuda do Claude (IA da Anthropic) na escrita do código.

Os dados das Avalons vêm do [albionroads.com](https://www.albionroads.com), mantido pela comunidade.

## Licença

[MIT](LICENSE). Você pode reaproveitar o código, desde que mantenha o aviso de autoria.
