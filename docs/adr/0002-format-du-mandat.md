---
status: proposed
---

# Le mandat est un jeton Biscuit, sous réserve du spike S1

Un mandat doit pouvoir être **atténué** par l'agent tiers (pour un médecin-conseil) sans jamais pouvoir être **élargi**. Avec un JWS, cette garantie dépend de la politique du serveur ; avec Biscuit (clé publique, blocs ajoutés hors ligne, vérification en Datalog), elle est imposée par la cryptographie, et chaque bloc porte un identifiant de révocation. On choisit Biscuit via `biscuit-python` 0.4.0 (publié le 2026-12-06), **si le spike S1 montre en moins d'une heure** : création, atténuation, vérification, rejet d'un élargissement et identifiant de révocation. Sinon, repli sur un JWS Ed25519 (décision initiale Q13) avec atténuation vérifiée par la passerelle.

## Options écartées

- **Macaroons (`pymacaroons`)** : vérification par secret partagé (HMAC), donc l'agent tiers ne peut pas vérifier seul ; bibliothèque abandonnée depuis 2018.
- **Scopes OAuth 2.0** : autorisent une application de façon statique, sans finalité, sans budget ni atténuation hors ligne.
