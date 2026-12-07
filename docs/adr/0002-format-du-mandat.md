---
status: accepted
---

# Le mandat est un jeton Biscuit, sous réserve du spike S1

Un mandat doit pouvoir être **atténué** par l'agent tiers (pour l'expert, שמאי) sans jamais pouvoir être **élargi**. Avec un JWS, cette garantie dépend de la politique du serveur ; avec Biscuit (clé publique, blocs ajoutés hors ligne, vérification en Datalog), elle est imposée par la cryptographie, et chaque bloc porte un identifiant de révocation. On choisit Biscuit via `biscuit-python` 0.4.0 (publié le 2026-12-06), **si le spike S1 montre en moins d'une heure** : création, atténuation, vérification, rejet d'un élargissement et identifiant de révocation. Sinon, repli sur un JWS Ed25519 (décision initiale Q13) avec atténuation vérifiée par la passerelle.

## Options écartées

- **Macaroons (`pymacaroons`)** : vérification par secret partagé (HMAC), donc l'agent tiers ne peut pas vérifier seul ; bibliothèque abandonnée depuis 2018.
- **Scopes OAuth 2.0** : autorisent une application de façon statique, sans finalité, sans budget ni atténuation hors ligne.

## Statut : accepté le 2026-12-07 (spike S1 : go)

`biscuit-python` 0.4.0 fait les cinq choses demandées, sans repli JWS. Code : `backend/src/spotreality/mandate.py`, preuves : `backend/tests/test_mandate.py`.

- **Création** : le bloc d'autorité, signé par la clé racine Ed25519 de la passerelle de Dana, porte `mandate_id`, `purpose`, `recipient`, `expires_at`, un `right(...)` par élément, un `reserved(...)` par élément réservé à l'expert, et la vérification d'expiration (`check if time($t), $t <= ...`).
- **Rôle expert** : la condition voyage dans le jeton signé, pas dans le vérificateur : `readable($i) <- reserved($i), role("expert")`. Le rôle vient de la passerelle (l'expéditeur de la requête).
- **Atténuation** : l'assureur ajoute un bloc `check if role("expert"); check if item($i), {...}.contains($i)` sans clé privée. Les vérifications ne font que s'accumuler.
- **Élargissement** : dans Biscuit, un fait ajouté par un bloc n'est pas vu par la politique de la passerelle, donc il ne donne rien. On va plus loin : **un bloc d'atténuation ne doit contenir que des vérifications**. Un fait ou une règle y est une tentative d'élargissement, refusée à l'étape 2 avec sa raison. Des octets modifiés ou une autre clé cassent la signature, refusés aussi à l'étape 2.
- **Révocation** : la passerelle met l'identifiant de révocation du bloc de Dana sur une liste de refus, vérifiée à l'étape 3. Les mandats dérivés partagent ce bloc, donc ils tombent avec lui. Signer un nouveau mandat ou réinitialiser révoque l'ancien jeton.
- **Clé racine** : générée en mémoire au démarrage, ou chargée depuis le chemin donné par `SPOTREALITY_MANDATE_KEY` (hex ou PEM, dans un fichier `*.key` ou `*.pem`, que git ignore). Un chemin donné mais illisible arrête le démarrage, sans retomber sur une clé générée.

Limite connue : le rôle « expert » est lu dans le champ `sender` tant que l'identité des agents (T5) est simulée. Le mandat est donc un jeton au porteur jusqu'à T5.
