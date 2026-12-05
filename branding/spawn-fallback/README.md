# SunRise 2.0.21 — correção do fluxo de spawn

## Diagnóstico confirmado na source

Na source Android da linha SunRise/UrbanoV2 (base do build 2.0.20), a classe `CLocalPlayer::SendSpawn()` chama `RPC_RequestSpawn` (ID 129), mas a revisão de referências não encontrou nenhum chamador de `CNetGame::SendSpawn()`. A tela especial `SpawnSelector` e o JNI `sendSpawnClick()` usam somente um pacote customizado `242 / 0x42 / 0 / opção`. Portanto, em uma GM SA-MP comum sem esse RPC customizado, a classe pode ser aceita, mas o cliente não oferece uma ação que envie o pedido padrão de spawn.

## Mudança

- Após a resposta válida de classe, o app agenda um botão tátil “ENTRAR NO JOGO”.
- O botão chama `CNetGame::SendSpawn()`, usando a implementação já existente de `RPC_RequestSpawn` e preservando o estado `m_bWaitingForSpawnRequestReply`.
- O botão não aparece se houver um diálogo SA-MP aberto (por exemplo, login/cadastro) nem se o seletor de spawn customizado do servidor estiver ativo.
- O botão some ao iniciar o pedido, quando chega um diálogo, ao abrir o seletor customizado, ao desconectar ou depois do spawn. Se o servidor recusar o pedido, o app agenda a tentativa novamente.
- O fluxo customizado existente continua intacto.
- O build é elevado a `versionCode 2021`, `versionName 2.0.21-beta`, e mantém o certificado permanente UrbanoRP verificado contra o APK 2.0.16.

## Verificações

- 12 testes estáticos verificam o botão, o JNI, a chamada padrão de spawn, os caminhos para ocultá-lo e a preservação do fluxo customizado.
- O patch é idempotente.
- O workflow Android roda os testes, compila o APK, verifica package/version/alinhamento e exige que o SHA-256 do certificado seja o mesmo do APK instalado.
- **A compilação CI e a validação de assinatura não comprovam execução no aparelho.** O teste final visual ainda depende de instalar a beta no telefone e conectar a uma GM.

## Arquivos

- `apply_spawn_fallback.py` — patch idempotente sobre a source extraída.
- `test_spawn_fallback.py` — verificações estáticas.
- `android.yml` — workflow branch com build beta 2.0.21 e assinatura permanente.
