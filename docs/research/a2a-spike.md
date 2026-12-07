# Spike S4 : A2A (`a2a-sdk` 1.4.0), 2026-12-07

**Verdict : NO-GO pour rebrancher l'échange sur A2A pendant le hackathon. GO pour dire « compatible A2A » :** notre requête signée traverse un vrai échange A2A JSON-RPC sans changement, preuve ci-dessous.

Script jetable : `backend/spikes/a2a_spike.py`, lancé avec
`cd backend && uv run --with 'a2a-sdk[signing,http-server]' python spikes/a2a_spike.py`
(`a2a-sdk` n'entre pas dans les dépendances du projet).

## Ce qui a été essayé, et le résultat

| Question | Résultat |
|---|---|
| 1. Serveur A2A (Dana) + client A2A (assureur) en mémoire, JSON-RPC, notre requête signée dans le message | Honnête accepté ; **rejeu refusé** (`nonce already used`) ; **imposteur refusé** (`does not match the insurer's Agent Card`). Notre `identity.Verifier` marche tel quel derrière A2A. |
| 2. Porter la requête signée dans une part `data` (JSON structuré) | **Casse la signature** : `google.protobuf.Value` stocke tous les nombres en double, `ts` revient en `float` et `20` devient `20.0`, donc le JSON canonique change. Il faut porter la requête signée **en texte** (part `text`, JSON sérialisé) : là, elle vérifie. |
| 3. Signer et vérifier une `AgentCard` A2A (JWS) avec notre clé Ed25519 | `create_agent_card_signer` / `create_signature_verifier` (alg `EdDSA`) : carte de l'assureur valide contre la clé épinglée, carte de l'imposteur rejetée (`InvalidSignaturesError`). |

## Pourquoi pas de rebranchement maintenant

- Coût : le SDK est asynchrone et protobuf (≈ 30 paquets avec les extras `signing` et `http-server`). Il faudrait réécrire `insurer_app` (client async), l'entrée de Dana (un `AgentExecutor`) et les tests d'intégration, en parallèle des autres chantiers qui touchent les mêmes fichiers.
- Risque : le piège n° 2 (nombres convertis en double) est silencieux ; il ferait échouer la vérification sur toute future donnée entière (mandat, budget).
- Gain pour la démo : nul à l'écran. Le jury voit l'imposteur et le rejeu refusés, qu'on parle A2A ou HTTP.

## Ce qu'on garde d'A2A dès maintenant

- Les cartes sont servies aux deux chemins : `/.well-known/agent.json` (demandé) et `/.well-known/agent-card.json` (chemin de la spec A2A v1.0).
- La requête signée est indépendante du transport : la porter dans A2A plus tard = la mettre en part `text`, sans toucher à `identity.py`. Estimation : 1 à 2 h.
- Écarts connus avec la carte A2A officielle : nos champs sont simplifiés (`publicKey`, `fingerprint`, `signature` maison au lieu de `signatures[]` JWS, pas de `supportedInterfaces`). Le point 3 montre que la version JWS officielle tient en 10 lignes si on veut s'aligner.
