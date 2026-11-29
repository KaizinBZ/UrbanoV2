# Urbano City (UrbanoRP)

Beta do cliente Android do UrbanoRP, com a identidade visual enviada pelo Iago e o mapa próprio que acompanha a source.

## Download

Baixe a versão mais recente em [Releases](https://github.com/KaizinBZ/UrbanoV2/releases). Procure por `UrbanoCity-debug.apk`.

## Sobre esta beta

- Nome instalado: Urbano City.
- Pacote: `com.urbanorp.city`.
- O status e a contagem de jogadores são consultados no servidor SA-MP `179.198.105.167:7101`; se não houver resposta, o app mostra que o número não pôde ser obtido em vez de inventar uma contagem.
- O launcher inicial usa a interface HTML enviada pelo Iago, em orientação horizontal; nick, Jogar, relatório de logs e links abrem as funções nativas apropriadas.
- O instalador verifica arquivos essenciais, registra o marcador de cache somente após a cópia e reabre a verificação para confirmar que ficou salvo. As Configurações incluem um relatório compartilhável de crash/cache.
- A versão 2.0.10-beta preserva a chave permanente e é finalizada pelo apksigner com esquemas v1 e v2. A CI valida v2 no minSdk real do app (26+) e verifica o caminho v1 separadamente com API 23, além de conferir o certificado. O número da versão aumenta para permitir atualização por cima. A chave fica somente nos secrets do workflow e em backup privado.
- Ainda precisa de teste em aparelho para confirmar o download, o carregamento do mapa e a conexão real ao servidor.
