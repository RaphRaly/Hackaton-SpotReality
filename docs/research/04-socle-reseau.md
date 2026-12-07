# Socle réseau : ce que le cours donne, ce qu'il ne donne pas

> Extraction du manuel **רשתות מחשבים** (cyber.org.il, v4.0, 2026, 619 pages, hébreu),
> confrontée aux cinq exigences du défi et à notre stack.
>
> Intérêt pratique : savoir quelles décisions on peut adosser à un ouvrage de référence
> israélien devant un jury de Jérusalem, et lesquelles il faut sourcer ailleurs.

---

## 1. Les cinq exigences du défi face au cours

| Exigence SpotReality | Le cours | Détail |
|---|---|---|
| 1. Authentification mutuelle entre agents | **partiel** | Le cours n'authentifie que le **serveur** auprès du client. « Mutual » n'apparaît pas une fois en 619 pages. Mais notre choix d'[enveloppe signée plutôt que mTLS](../adr/0003-authentification-sans-mtls.md) est, lui, entièrement fondé : voir §2. |
| 2. Permissions fines par domaine | **absent** | Ni ABAC, ni RBAC, ni politique déclarative. Analogue le plus proche : les extensions d'un certificat X.509. |
| 3. Filtrage temps réel du hors-sujet | **absent** | — |
| 4. Protection contre l'injection de prompt | **absent** | « prompt », « injection », « LLM » : zéro occurrence. |
| 5. Bac à sable empêchant l'exécution de code étranger | **absent** | Ni conteneur, ni Wasm, ni seccomp, ni capabilities. |

Recherche exhaustive sur le texte intégral. « Absent » signifie **zéro occurrence**, pas
« peu traité ».

**Conséquence pour le pitch.** Trois des cinq exigences du défi sont structurellement
hors du périmètre d'un cours réseau. Ce n'est pas une lacune de l'ouvrage : c'est la
mesure de l'écart entre la sécurité réseau classique et la sécurité inter-agents. C'est
exactement l'argument de l'[ADR 0001](../adr/0001-securite-par-architecture.md).

---

## 2. Ce qu'on peut adosser au cours

### La justification de l'enveloppe signée (ch. 18, p. 454–470)

Le cours construit notre argument à notre place, en quatre temps :

1. **Hachage seul** — l'attaquant modifie le message *et* son hachage. Cassé.
2. **HMAC** (RFC 2104) — on ajoute une clé de hachage secrète partagée. On obtient
   intégrité et authentification. Le cours insiste sur la distinction entre clé de
   chiffrement et clé de hachage, en prévenant que les deux sont souvent appelées
   « secret key ».
3. **Mais pas la non-répudiation** — la clé étant partagée, le destinataire peut forger
   un message et l'attribuer à l'émetteur. Le cours prend l'exemple d'une reconnaissance
   de dette : Bob transmet la clé à Charlie, qui fabrique une dette de 1000 $.
4. **Signature asymétrique** — le hachage est chiffré avec la clé privée. Seul son
   détenteur peut produire la signature.

Le cours justifie aussi **pourquoi hacher avant de signer** : l'asymétrique coûte cher
sur un long message, et il est dangereux d'exposer un message en clair à côté du même
message chiffré.

**Ce que ça vaut pour nous.** Notre enveloppe signée doit signer le *hachage* de
l'enveloppe canonicalisée, pas porter un HMAC. Et devant le jury, la non-répudiation
cesse d'être un mot : un agent tiers ne doit pas pouvoir nier ce qu'il a demandé, et
nous ne devons pas pouvoir forger ses demandes.

### Le journal : c'est le mécanisme de Certificate Transparency (ch. 19, p. 501–502)

Le cours explique que les auditeurs de **Certificate Transparency** détectent toute
suppression ou modification d'enregistrement grâce à l'organisation des logs en
**Merkle Hash Tree**.

C'est notre journal vérifiable, en version arborescente plutôt que linéaire. Référence
académique gratuite, et formulation prête pour le pitch : *le même mécanisme qui empêche
une autorité de certification de falsifier son registre empêche notre passerelle de
falsifier le sien.*

### La révocation, avec ses compromis déjà énumérés (ch. 19, p. 496–503)

Le cours déroule l'escalade complète :

- **CRL** — liste complète publiée par l'autorité. Lent, le client télécharge tout.
- **OCSP** — interrogation sur un seul certificat. Trois défauts nommés par le cours :
  charge sur l'autorité, coût pour le propriétaire du domaine, et **fuite de vie privée**,
  le serveur OCSP apprenant en clair tous les sites visités.
- **OCSP Stapling** — le serveur obtient lui-même une attestation signée, valable environ
  une semaine, et la joint au handshake. Résout les quatre défauts.

**Notre passerelle est structurellement dans la position d'un OCSP Stapling** : elle
vérifie l'état du mandat pour le compte de celui qui l'utilise, qui n'interroge personne.
Quand on expliquera la révocation, c'est le vocabulaire à employer.

### La PKI en openssl, directement utilisable (ch. 19)

Notre `.gitignore` prévoit déjà une autorité locale et des clés Ed25519. Le cours
enseigne la chaîne complète :

```bash
openssl genrsa -out ca.key 4096
openssl req -new -x509 -days 3650 -sha256 -key ca.key -out ca.crt
openssl req -new -sha256 -config CSR-config.conf -key agent.key -out agent.csr
openssl ca  -config CA-config.conf
openssl x509 -in agent.crt -noout -text
```

Pour les clés Ed25519, en revanche, il faut sortir du cours : il ne fait que du RSA
(voir §3).

### Les cinq propriétés d'un socket sécurisé (ch. 15, p. 415)

חיסיון (confidentialité), שלמות (intégrité), זמינות (disponibilité), אימות
(authentification), אי הכחשה (non-répudiation).

Le cours annonce explicitement qu'il **ne traitera pas la disponibilité**. Notre budget
de requêtes et l'expiration du mandat la traitent — c'est une ligne gratuite à prendre
dans le pitch technique.

### L'outillage de preuve

Le cours fait de **Wireshark** (155 mentions) et **Scapy** (140) ses instruments
centraux, et enseigne `openssl s_client`. Un jury israélien lit ces outils, parce que
c'est leur manuel de référence. Si on veut une preuve visuelle que rien ne sort du bac à
sable, c'est là qu'il faut la chercher.

---

## 3. Ce qu'il faut sourcer ailleurs

| Notre brique | Où la sourcer |
|---|---|
| **Biscuit, atténuation** | Spécification Biscuit, brouillons IETF sur les jetons à atténuation, Macaroons. Aucune mention dans le cours. |
| **Ed25519 / EdDSA** | RFC 8032. Le cours ne fait que du RSA ; les courbes elliptiques n'apparaissent que via `ECDHE`, trois fois. |
| **OPA / Rego** | Documentation OPA. Aucune politique déclarative dans le cours. |
| **wasmtime, WAT, limite de fuel** | Documentation wasmtime. Aucun bac à sable d'aucune sorte dans le cours. |
| **A2A** | Spécification A2A, et notre [état de l'art](01-etat-de-l-art.md) §1.1. |
| **Injection de prompt** | OWASP LLM Top 10 2025, CaMeL. |
| **Canaris et détection de fuite** | Notre propre conception. Absent du cours. |
| **Anti-rejeu, nonce, horodatage** | RFC 8446 §8. « replay » et « nonce » : zéro occurrence dans le cours. |
| **FastAPI, pydantic, SSE** | Documentation des bibliothèques. Le cours fait du socket brut et enseigne `select()`, pas `asyncio`. |

---

## 4. Un angle pour le volet technique

Les chapitres 21 et 23 décrivent `0-RTT` et `Early Data` (14 mentions) comme un pur gain
de latence, en détaillant jusqu'au `TFO Cookie` — **sans jamais signaler que des données
envoyées avant la fin du handshake sont rejouables par construction**, ce pour quoi la
RFC 8446 les restreint aux requêtes idempotentes.

Connaître le mécanisme *et* sa limite est le genre d'écart qui se remarque quand le jury
creuse. Et c'est transposable à notre enveloppe : une requête rejouée doit être refusée,
même signée, même non expirée.

---

## 5. Carte des chapitres

| Ch. | Sujet | Pages |
|---|---|---|
| 2 | Programmation avec les sockets | 38–62 |
| 3 | Wireshark et le modèle en cinq couches | 62–92 |
| 4 | Couche application (HTTP, DNS) | 92–136 |
| 5 | Scapy | 136–156 |
| 6 | Couche transport (TCP/UDP) | 156–218 |
| 7 | Couche réseau (IP, NAT) | 218–282 |
| 12 | Sockets multi-clients, `select()` | 376–398 |
| 13 | Glossaire | 398–406 |
| 14 | Commandes et outils | 406–413 |
| **15** | **Introduction aux sockets sécurisés** | **414–424** |
| 16 | Chiffrements symétriques | 424–440 |
| 17 | Échange de clés symétriques | 440–454 |
| **18** | **Integrity et Authentication** | **454–470** |
| **19** | **Certificats, CRL, OCSP, CT** | **470–512** |
| 20 | TLS 1.2 | 512–544 |
| 21 | TLS 1.3 | 544–564 |
| 22 | DNS et HTTP sur TLS | 564–584 |
| 23 | QUIC | 584–619 |

Le PDF reste hors dépôt : 29 Mo.
