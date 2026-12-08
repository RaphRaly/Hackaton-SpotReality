# Consigne P1 : rendre l'authentification vraiment mutuelle

**Pour :** P1 · Protocole
**Branche :** `p1/mutual-auth`
**À finir avant :** le gel des fonctionnalités, mardi 8/12 à 15:00 (la revue de complexité technique est à 20:00)
**Estimation :** 1 h 30 à 2 h, tests compris

## Le problème

L'exigence n°1 du défi est l'**authentification mutuelle** entre agents. L'ADR 0003 l'affirme, mais le code ne la fait que dans un sens.

- **Dana → assureur : fait.** Dana vérifie chaque requête contre la clé épinglée de l'assureur, avec signature, audience, fenêtre de 60 s et nonce à usage unique (`identity.Verifier`). L'imposteur et le rejeu sont refusés.
- **Assureur → Dana : absent.** L'agent de l'assureur ne vérifie rien de ce que Dana lui envoie :
  - `insurer_app._send` accepte la réponse de `/a2a/request` telle quelle, sans signature ;
  - `insurer_app.fetch_mandate` prend la clé publique Biscuit **dans la même réponse que le jeton**, sans signature non plus. Un faux « côté Dana » peut donc fournir son propre jeton avec sa propre clé, et l'assureur l'acceptera.

Conséquence : n'importe qui qui se place entre les deux, ou qui se fait passer pour Dana, peut répondre à l'assureur avec de fausses données (de faux dommages, un faux rapport des urgences), et l'assureur ne s'en rend pas compte.

## Ce qu'il faut obtenir

**L'assureur n'accepte une réponse que si elle est signée par la clé de Dana qu'il a épinglée à l'avance, et qu'elle répond à sa propre requête.**

C'est le symétrique exact de ce que Dana fait déjà : même mécanisme Ed25519, même dossier de clés, même règle *fail closed*.

## Ce qu'il faut coder

### 1. `identity.py` : signer et vérifier une réponse

Ajouter, à côté de `sign_request` et `Verifier` :

```python
RESPONSE_CONTEXT = b"spotreality/response/v1\n"  # distinct du contexte des requêtes

def sign_response(response: dict, signer: str, *, audience: str, in_reply_to: str | None,
                  now: float | None = None) -> dict:
    """Copie de `response` avec un bloc `auth` signé par `signer` :
    {"alg", "kid", "aud", "ts", "in_reply_to", "sig"}.
    `sig` signe RESPONSE_CONTEXT + canonical({"aud", "body", "in_reply_to", "kid", "ts"})."""

def verify_response(response: dict, *, pinned: bytes, audience: str, expected_nonce: str,
                    max_age_s: int = MAX_AGE_S, clock=time.time) -> Check:
    """Fail closed : toute exception renvoie Check(False, ...)."""
```

Règles à respecter :

- **Un contexte de signature distinct (`RESPONSE_CONTEXT`).** Sans lui, une réponse signée par Dana pourrait être resservie comme une requête, ou l'inverse.
- **`in_reply_to` = le nonce de la requête de l'assureur.** L'assureur refuse toute réponse dont `in_reply_to` n'est pas le nonce qu'il vient d'envoyer. Ça empêche de lui resservir une vieille réponse authentique : c'est l'anti-rejeu côté assureur, sans avoir à mémoriser de liste.
- **`aud` = le nom de l'expéditeur de la requête** (`insurer` ou `expert`). Une réponse destinée à l'expert ne doit pas être acceptée par l'assureur.
- **Mêmes vérifications que `Verifier._verify`, dans le même ordre :** forme du bloc `auth`, `kid` égal à l'empreinte de la clé épinglée, signature, audience, fenêtre de temps. Ensuite seulement, `in_reply_to`.
- **Mettre la signature dans le corps JSON (clé `auth`), pas dans un en-tête HTTP.** La fixture `clients` de `tests/test_apps.py` reconstruit la réponse à partir de `r.json()` et perd les en-têtes.

### 2. `dana_app.py` : Dana signe tout ce qu'elle envoie à l'extérieur

- **`POST /a2a/request`** : après `gateway.handle(request)`, signer la réponse avec la clé `"dana"`.
  - `audience` : `request["sender"]` si c'est un nom valide (`identity.NAME`), sinon `"unknown"`.
  - `in_reply_to` : `request["auth"]["nonce"]` s'il respecte `identity.NONCE`, sinon `None`.
  - Les refus sont signés aussi. Un refus non signé pourrait être fabriqué par un tiers.
- **`GET /a2a/mandate`** : l'assureur ajoute un paramètre `?nonce=<32 hex>`. Dana le vérifie (`identity.NONCE`), sinon elle renvoie une erreur 400, puis elle signe `{"biscuit", "public_key"}` avec `in_reply_to=nonce` et `audience="insurer"`. La clé publique Biscuit devient ainsi authentifiée par la clé d'identité de Dana.

**Ne pas toucher à `gateway.py`.** On signe dans `dana_app.py`, après la passerelle, donc après le scan de fuites : on signe exactement ce qui sort. Les 47 tests de la red team appellent `gateway.handle` directement et ne doivent pas changer.

### 3. `insurer_app.py` : l'assureur vérifie, et refuse sinon

- Épingler la clé de Dana au démarrage : `DANA_PIN = identity.public_key_bytes("dana")`. Elle est lue dans le dossier de clés, comme Dana le fait pour `insurer.pub`. En production, cette clé serait distribuée hors bande (contrat, annuaire).
- **`fetch_mandate`** : générer un nonce, appeler `/a2a/mandate?nonce=…`, puis vérifier avec `verify_response`. En cas d'échec, renvoyer `None` : aucun jeton n'est utilisé.
- **`_send`** : vérifier la réponse avec `expected_nonce=request["auth"]["nonce"]` et `audience=request["sender"]`.
  - En cas d'échec : **ne pas publier les champs.** Publier un refus lisible, par exemple `"answer not signed by Dana's pinned key: ignored"`, et renvoyer une erreur 502 à l'écran.
  - En cas de succès : comportement actuel.
- **Le preset `replay`** renvoie `_last_signed` tel quel. Dana le refuse déjà à l'étape 1, et sa réponse de refus porte l'ancien nonce : vérifier que l'assureur l'accepte bien comme réponse à **cette** requête (c'est le même nonce), et que le refus reste affiché.

### 4. Contrat d'événements et écrans (facultatif, mais utile pour le jury)

La règle du dépôt : **le schéma change d'abord, dans sa propre PR.**

- PR 1 : dans `docs/events.schema.json`, ajouter à `$defs.answer` une propriété facultative `verified` (string). Le schéma est en `additionalProperties: false`, donc sans cet ajout la publication échouera.
- PR 2 : `insurer_app` publie `answer.received` avec `verified: "signed by Dana's pinned key, in reply to this request"`.
- P4 affiche un tampon « Réponse signée par Dana ✓ » côté assureur.

Sans ces deux PR, la vérification fonctionne quand même, mais elle ne se voit pas à l'écran.

## Les tests à écrire

Les écrire **d'abord**, puis les faire passer (règle n°2 du dépôt).

`tests/test_identity.py` :

| Test | Résultat attendu |
|---|---|
| Une réponse signée par Dana, vérifiée avec la bonne clé et le bon nonce | acceptée |
| Un champ de `fields` modifié après signature | refusée : signature |
| Une réponse signée avec la clé `impostor` (un faux Dana) | refusée : clé non épinglée |
| `in_reply_to` différent du nonce envoyé (une vieille réponse resservie) | refusée : ne répond pas à cette requête |
| `aud` = `expert` alors que l'assureur attend `insurer` | refusée : audience |
| Un horodatage vieux de plus de 60 s, ou dans le futur | refusée : fenêtre |
| Pas de bloc `auth`, bloc incomplet, signature mal encodée | refusée, sans exception |
| Une **requête** signée passée à `verify_response` (et l'inverse) | refusée : les contextes sont distincts |

`tests/test_apps.py` :

| Test | Résultat attendu |
|---|---|
| Le parcours honnête de bout en bout | l'assureur vérifie la réponse ; estimation 4 200 € inchangée |
| `/a2a/mandate` sans nonce, ou avec un nonce mal formé | 400 |
| La fixture modifie `public_key` dans la réponse de `/a2a/mandate` (attaque de l'intermédiaire) | l'assureur n'utilise pas le jeton ; aucun champ publié |
| La fixture modifie `fields` dans la réponse de `/a2a/request` | l'assureur l'ignore ; erreur 502, pas d'`answer.received` avec ces champs |
| Les tests existants (imposteur, rejeu, élargissement, expert, révocation) | toujours verts |

**À mettre à jour :** `test_dana_hands_out_her_signed_token_and_public_key` vérifie aujourd'hui `set(held) == {"biscuit", "public_key"}`. Avec la signature, il y aura aussi `auth`.

## Quand c'est fini

- `make test` passe, ainsi que la CI sur la PR.
- La démo tourne de bout en bout sur les deux serveurs : le parcours honnête, les attaques et la chute de l'élargissement fonctionnent comme avant.
- **README**, tableau « What happens when the insurer cheats » : ajouter une ligne *« Quelqu'un se fait passer pour Dana, ou modifie sa réponse en route → l'assureur refuse : la réponse n'est pas signée par la clé de Dana qu'il a épinglée. »*
- **`docs/05-presentation.md`**, question du jury « Qu'est-ce qui est réel ? » : écrire « authentification mutuelle par signatures Ed25519 » et remplacer « échange A2A » par « compatible A2A » (le test S4 a conclu à un no-go).
- Le message de commit est en anglais, à l'impératif, par exemple : `Sign Dana's answers and have the insurer verify them against her pinned key`.

## Hors périmètre

- **Le mTLS** : l'ADR 0003 l'écarte pour la démo, et ça ne change pas.
- **Publier la clé Biscuit dans l'Agent Card de Dana** : c'est plus propre, mais la signature de `/a2a/mandate` suffit pour la démo.
- **Les réponses de l'Inspector après la décision de Dana** (`gateway.resolve`) : elles partent sur le flux d'événements de Dana, pas par HTTP vers l'assureur. Ce trajet est à traiter à part, si l'équipe veut que la ville arrive vraiment chez l'assureur.
