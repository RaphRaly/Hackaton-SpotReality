---
status: accepted
---

# Authentification mutuelle par Agent Cards signées et requêtes signées, sans mTLS

Le défi demande une authentification mutuelle des agents. Le mTLS complet (autorité de certification, SPIFFE) coûte des heures d'installation, casse les connexions des navigateurs mobiles avec des certificats auto-signés, et ne se voit jamais en démo. On décide que chaque agent publie une **Agent Card signée Ed25519** et que **chaque requête est signée** (JWS avec nonce et horodatage, lié au mandat) : l'authentification est mutuelle, l'imposteur et le rejeu sont refusés, et c'est démontrable à l'écran. Le mTLS reste une amélioration de production, pas une exigence de la démo.
