# UrbanoV2 — repositório privado

O projeto Android UrbanoV2, separado do Urbano Test. A build preserva o cache/mapa original que acompanha a source; não substitui pelo mapa CL1. O cache é baixado separadamente, nunca incorporado ao APK.

O workflow privado recompõe o ZIP sanitizado de `source/parts/` e gera um APK debug de teste. A assinatura debug é efêmera. Build bem-sucedido não comprova carregamento do mapa, download em aparelho ou conexão real.
