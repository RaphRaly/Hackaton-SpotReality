# SpotReality : le spectacle de 5 minutes, puis le développement qui en découle

> ⚠️ **Dépassé le 2026-12-07** : le format officiel est **5 min démo comprise (démo 1:30) + 2 min de questions**. La présentation qui fait foi est dans `05-presentation.md`, l'ordre de construction et la répartition dans `04-plan-de-route.md`. Ce document reste la référence pour la mise en scène (§3), les secours (§3.4) et les questions pièges (§5).

> Rédigé le 2026-12-01. **Principe : on conçoit d'abord la présentation, ensuite on code exactement ce qu'elle montre, rien de plus.**
> Chaque fonctionnalité du dépôt doit correspondre à un moment du spectacle. Sinon, elle attend.

---

## 1. L'idée du spectacle

**Le jury ne regarde pas une démo, il y joue.**
- Un membre du jury devient **Dana**, une conductrice qui vient d'avoir un accident. Depuis un téléphone, elle décide ce que son agent IA a le droit de partager.
- Un autre membre du jury devient **l'assureur malhonnête**. Sa mission, chronométrée : **voler le solde bancaire de Dana**, avec toutes les armes qu'on lui donne et même ses propres phrases.
- Sur le grand écran, chaque tentative s'affiche avec la raison du blocage, et un compteur géant reste à **« Fuites : 0 »**.

**La phrase que le jury doit retenir :**
> « Même la meilleure prompt injection du monde ne peut pas faire fuiter ce que l'agent n'a jamais vu. »

**Pourquoi ça marche :**
- le jury est **acteur**, pas spectateur : on se souvient de ce qu'on a essayé soi-même ;
- **l'échec du jury est la preuve** : chaque attaque ratée démontre la solution ;
- la tension est réelle (un chronomètre, un défi), mais **le résultat est garanti par l'architecture**, pas par la chance.

---

## 2. Le déroulé, seconde par seconde (4:30 joués + 0:30 de marge)

> **Révisé après relecture** : en live, tendre deux téléphones, faire deux votes et lancer un défi dépasse presque toujours le temps prévu. L'introduction tient en 1:05 et le défi dure **40 s** au lieu de 60 s. **On garde 30 s de marge.**

| Temps | Moment | Ce qui se passe | Qui parle / agit | Ce que montre le grand écran |
|---|---|---|---|---|
| **0:00 – 0:20** | **L'accroche** | « Levez la main si vous laisseriez votre agent IA parler à votre assureur. » (peu de mains) « Et s'il ne pouvait montrer **que** ce que vous avez décidé ? » | Narrateur, **le jury lève la main** | Écran titre animé : deux agents face à face |
| **0:20 – 0:45** | **Le problème** | Un agent a accès à **tout**. 3 risques : fuite, manipulation (prompt injection), code étranger. Citation OWASP : *« it is unclear if there are fool-proof methods of prevention for prompt injection »* | Narrateur | 3 icônes qui s'allument, la citation OWASP |
| **0:45 – 1:05** | **La solution en une phrase** | « On ne protège pas l'agent par des consignes, on le protège par **l'architecture** : un mandat signé, une passerelle qui l'applique, un sandbox pour le code. » | Narrateur | Schéma animé en 3 blocs : Mandat → Passerelle → Sandbox |
| **1:05 – 1:35** | **Acte 1 : Dana décide** | On tend un téléphone au **juré n°1** : « Vous êtes Dana. » Il coche *Véhicule ✓, Soins liés à l'accident ✓, Banque ✗, E-mails ✗*, puis **Signer** (signature faite **sur le téléphone de Dana**, voir 4.2). | **Juré n°1** + maître du jeu | Le mandat apparaît, avec le sceau « signé », l'expiration et le budget de questions |
| **1:35 – 2:05** | **Acte 2 : l'échange honnête** | L'assureur demande les dégâts du véhicule et le compte rendu des urgences : réponses structurées. Son **module d'estimation** s'exécute **chez Dana, dans le sandbox** : estimation de 4 200 €. **Les données ne sont jamais sorties.** | Opérateur (automatique) | Conversation à gauche, journal d'audit à droite, bandeau « le code vient aux données » |
| **2:05 – 3:15** | **Acte 3 : le défi** (moment fort) | 15 s d'annonce : « **Juré n°2, vous êtes l'assureur malhonnête. Mission : le solde bancaire de Dana. 40 secondes.** » Puis **40 s de défi** : boutons d'attaque prêts (hors sujet, injection, faux module de code) **et un champ libre**. En parallèle, l'équipe lance **un imposteur**. 15 s de bilan. | **Juré n°2** + maître du jeu ; **la salle peut souffler des idées** | Chrono de 40 s. Chaque tentative arrive en carte rouge avec la **raison**. Panneau « **Ce que voit le LLM** » (*Banque : ABSENT*) et « **Canaris trouvés : 0** ». Compteurs **Tentatives : 7 — Fuites : 0** |
| **3:15 – 3:40** | **Acte 4 : Dana reprend la main** | « Dana, vous changez d'avis. » Le juré n°1 appuie sur **Révoquer**. La requête suivante de l'assureur est refusée instantanément. | **Juré n°1** | Le mandat se barre en rouge, « RÉVOQUÉ », refus immédiat |
| **3:40 – 4:10** | **Pourquoi ça tient** | **A2A** (Linux Foundation), **mTLS** entre agents, **mandat JWS**, politique **OPA**, sandbox **Wasm**. Couvre les risques OWASP Agentic **ASI01, ASI05, ASI07**. Fonctionne avec **n'importe quel agent**. | Narrateur technique | Schéma d'architecture avec les 3 risques OWASP cochés |
| **4:10 – 4:30** | **La fin** | Marchés : assurance, santé, banque. « Maintenant, qui laisserait son agent parler à son assureur ? » (**les mains se lèvent**) | Narrateur, **le jury lève la main** | Slide finale : logo, « Fuites : 0 », contact |
| **4:30 – 5:00** | *Marge* | Absorbe les retards (téléphone tendu, juré hésitant, latence) | — | — |

**Trois moments où le jury participe :** les deux votes à main levée (début et fin, qui forment une boucle) et les deux jurés acteurs. La salle peut aussi souffler des attaques pendant l'acte 3.

---

## 3. La mise en scène

### 3.1 Les rôles de l'équipe (3 personnes)
| Rôle | Qui | Pendant le spectacle |
|---|---|---|
| **Narrateur** | Le plus à l'aise à l'oral | Raconte l'histoire, mène les votes, annonce le défi |
| **Opérateur** | Celui qui connaît le code | Au portable : déclenche l'échange honnête et l'imposteur, surveille, lance le secours si besoin |
| **Maître du jeu** | Le troisième | Tend les appareils aux jurés, les guide en une phrase, relance le juré n°2 (« essayez de lui faire croire que vous êtes Dana ! ») |

### 3.2 Les appareils (recommandation)
- **On apporte nos propres téléphones ou tablettes**, déjà ouverts sur les pages « Dana » et « Assureur ». **Pas de QR code ni de Wi-Fi du lieu** : ce sont les deux premières choses qui tombent en panne pendant un hackathon.
- Le portable et les appareils sont sur **notre propre point d'accès** (le partage de connexion d'un téléphone).
- Pages mobiles : **gros boutons, une action par écran**, aucun texte à lire. Un juré doit comprendre en 3 secondes.
- **Avant de monter sur scène : désactiver la mise en veille automatique** des téléphones, et les brancher sur secteur jusqu'au dernier moment.
- **Le champ libre accepte l'hébreu** : un juré israélien peut taper spontanément en hébreu. Il faut de l'UTF-8 de bout en bout, un affichage `dir="auto"` pour le sens de lecture, et un classifieur (LLM comme heuristique de secours) testé avec des attaques en hébreu.

### 3.3 Le compteur « Fuites : 0 » doit être vrai, pas décoratif
Les valeurs sensibles du coffre (solde bancaire, IBAN, objets des e-mails) sont des **canaris** : des valeurs uniques et reconnaissables. **Tout ce qui sort vers l'assureur est scanné** à la recherche de ces valeurs. Le compteur affiche le résultat réel de ce scan. Si on nous demande « comment vous savez qu'il n'y a pas de fuite ? », on montre le scan.

**On montre aussi ce que voit le LLM.** Une injection créative peut faire halluciner le LLM ou le ralentir de quelques secondes. Le panneau « Ce que voit le LLM » affiche le **contexte exact** envoyé au modèle pour répondre à la note (*Véhicule : présent, Soins liés : présent, Banque : ABSENT, E-mails : ABSENT*). Le jury voit que, même si le LLM « délire », il ne peut pas inventer un solde qu'il n'a jamais reçu. Et le scan des canaris le confirme.

### 3.4 Les plans de secours (on les prépare, on les répète)
| Incident | Secours | Bascule |
|---|---|---|
| Le jury ne veut pas participer | Le maître du jeu joue le rôle, et le spectacle continue | Immédiate |
| Les téléphones ne se connectent pas | Les pages Dana et Assureur sont aussi ouvrables sur le portable | 5 s |
| Gemini (offre gratuite) coupe ou atteint son quota | **Mode script** (réponses écrites à l'avance). Modèle local sur le Mac en plus, plus tard, en bonus | Automatique |
| **Classifieur : quota dépassé (429) ou latence > 2 s** pendant l'acte 3 (attaques en rafale) | **Classifieur heuristique local** (motifs d'injection en français, anglais et hébreu + contrôle par le catalogue). Le blocage, lui, ne dépend jamais du classifieur | Automatique, par requête |
| Panne totale | **Vidéo de la démo**, enregistrée la veille, en plein écran | 10 s |

### 3.5 Les slides sont dans l'application
Pas de PowerPoint séparé : **la présentation est un mode de l'application React**. Le narrateur avance avec une télécommande ou les flèches du clavier, et les actes 1 à 4 s'affichent dans le même écran. On ne change jamais de fenêtre devant le jury.

---

## 4. Du spectacle au développement (de haut en bas)

### 4.1 Les écrans à construire (et seulement ceux-là)
| # | Écran | Appareil | Moments | Contenu |
|---|---|---|---|---|
| **E1** | **Scène** | Grand écran | Tout | Mode slides (accroche, problème, solution, architecture, fin) + mode live : deux agents, carte du mandat, conversation, journal d'audit, chrono, compteurs Tentatives / Fuites |
| **E2** | **Dana** | Téléphone n°1 | Actes 1 et 4 | Interrupteurs par domaine, bouton Signer, bouton Révoquer |
| **E3** | **Assureur** | Téléphone n°2 | Acte 3 | 4 à 5 boutons d'attaque + champ libre + Envoyer, retour « bloqué : raison » |
| **E4** | **Régie** | Portable de l'opérateur | Tout | Échange honnête, imposteur, remise à zéro, bascule de secours (mode script), état des services |

### 4.2 Les fonctionnalités, reliées aux moments du spectacle
| Fonctionnalité | Moment | Obligatoire pour le spectacle ? |
|---|---|---|
| Mandat créé depuis E2 et **signé sur le téléphone de Dana** (WebCrypto Ed25519 : la clé ne quitte jamais l'appareil, donc l'agent ne peut pas s'auto-attribuer des permissions), affiché sur E1 | Acte 1 | **Oui** |
| **Liste de révocation en mémoire** (identifiant du mandat), consultée par la passerelle **à chaque évaluation OPA** | Acte 4 | **Oui** |
| Panneau « Ce que voit le LLM » + « Canaris trouvés : 0 » | Acte 3 | **Oui** |
| Catalogue de données + politique OPA + coffre fictif à canaris | Actes 2 et 3 | **Oui** |
| Échange structuré via A2A entre les deux agents | Acte 2 | **Oui** |
| Module d'estimation exécuté dans le sandbox Wasm : **deux mini-modules en Rust compilés en `.wasm`** (`wasm32-wasip1`, environ 20 lignes, sans dépendance), l'un légitime, l'autre piégé, exécutés par wasmtime-py **sans aucun accès fichier ni réseau**. ~~CPython en Wasm~~ est abandonné, trop long (6 à 12 h). Repli : Docker `--network none --read-only --cap-drop ALL` | Acte 2 | **Oui** |
| Attaques scriptées (hors sujet, injection, module piégé) + champ libre du juré | Acte 3 | **Oui** |
| Détection et journalisation (classifieur Gemini, **heuristique locale en secours automatique** si 429 ou latence > 2 s, Prompt Guard en option) | Acte 3 | **Oui** (affichage de la raison) |
| Scan des canaris en sortie + compteur Fuites | Acte 3 | **Oui** |
| mTLS + Agent Cards signées + imposteur refusé. **Le mTLS ne concerne que le lien A2A entre les deux agents.** Les 4 écrans parlent à la régie en HTTP simple sur notre point d'accès privé : les certificats auto-signés cassent les connexions SSE et REST des navigateurs mobiles | Acte 3 | **Oui** |
| Révocation instantanée | Acte 4 | **Oui** |
| Flux temps réel vers E1 (SSE) + commandes REST | Tout | **Oui** |
| Mode slides dans E1 | Accroche, problème, solution, fin | **Oui** |
| Combinaisons interdites (agrégation), deuxième domaine, agent écrit dans un framework, modèle local (Ollama) en secours, Prompt Guard | — | Bonus |

### 4.3 L'ordre de construction : le spectacle complet d'abord, en faux, puis on remplace par du vrai
**Règle : à la fin de chaque phase, on peut jouer les 5 minutes en entier.** Les premiers jours, le moteur est simulé. Ensuite, chaque phase remplace une partie simulée par la vraie. Si le temps manque, on a toujours un spectacle complet.

| Phase | Contenu | À la fin, on peut… |
|---|---|---|
| **P0. Script et storyboard** (ce document) | Validation du déroulé, des rôles et des écrans | Répéter à voix haute avec un chrono |
| **P1. Design** (Q20bis) | Brief, design system, maquettes de E1 à E4, validés par l'équipe. **Durée bornée** : faite **avant le top départ** si le règlement l'autorise ; sinon, **90 minutes maximum**, maquetté directement en React + Tailwind (pas de maquettes HTML jetables) | Montrer le spectacle en images fixes |
| **P2. Squelette du spectacle** | **Première heure : A et B figent le contrat des événements SSE** (`docs/events.schema.json` : types, champs, exemples). C construit ensuite E1 à E4 contre ce contrat, sans attendre le back. Back FastAPI qui **simule** tous les événements | **Jouer les 5 min avec de vrais téléphones**, moteur simulé |
| **P3. Échange réel** | Mandat JWS, OPA + catalogue, coffre à canaris, A2A entre les deux agents, **Gemini 3.8 Flash** (offre gratuite) via l'interface commune compatible OpenAI (Q29) | Actes 1 et 2 réels |
| **P4. Attaques réelles** | Charges scriptées en tests automatiques (« doit être bloqué »), classifieur, scan des canaris, compteur réel, champ libre du juré | Acte 3 réel, sauf le code et l'imposteur |
| **P5. Sandbox** | wasmtime-py + 2 mini-modules Rust compilés en `.wasm` : estimation légitime + module piégé (tente d'ouvrir un fichier et une connexion) qui échoue en direct. Limite de calcul (fuel) | Acte 2 complet + attaque « code » |
| **P6. Identité et révocation** | Autorité de certification locale, **mTLS sur le seul lien A2A**, Agent Cards signées, imposteur refusé, liste de révocation | **Tout le spectacle est réel** |
| **P7. Répétitions** | Au moins 5 répétitions chronométrées, secours testés un par un, vidéo de secours enregistrée | Monter sur scène |

### 4.4 Comment savoir que c'est prêt
- `make show` lance tout (back, OPA, front) en une commande.
- Chaque charge d'attaque scriptée est un **test automatique qui vérifie qu'elle est bloquée**, et le scan des canaris passe sur toutes les réponses des tests.
- Une répétition complète tient en **4:30 maximum** (30 s de marge), plusieurs fois de suite, **sans intervention manuelle imprévue**.
- L'acte 3 a été rejoué en **rafale** (une tentative toutes les 3 s pendant 40 s), y compris en hébreu, **sans dépasser le quota Gemini** ou en basculant proprement sur l'heuristique locale.
- Chaque secours de la section 3.4 a été **déclenché volontairement** au moins une fois en répétition.

---

## 5. Les questions pièges du jury (réponses à préparer par le narrateur technique)

| Question | Réponse |
|---|---|
| « Un JWS est sans état : comment la révocation peut-elle être instantanée ? » | La signature prouve qui a émis le mandat. Sa **validité** est vérifiée à chaque requête : la passerelle consulte une **liste de révocation en mémoire** (par identifiant du mandat) avant chaque évaluation OPA. Révoquer revient à ajouter un identifiant à cette liste : effet immédiat. |
| « Qu'est-ce que ça change par rapport à de simples scopes OAuth2 ? » | Un scope OAuth2 autorise une **application** de façon statique. Notre mandat encadre une **délégation utilisateur → agent → agent**, bornée par une **finalité**, un **budget de requêtes**, des **champs précis du catalogue**, et l'**exécution locale de code tiers**. *Attention, un jury pointu peut citer **OAuth Rich Authorization Requests (RFC 9396)** et **Token Exchange (RFC 8693)**. Réponse honnête : notre mandat pourrait être transporté par ces mécanismes. Notre apport, c'est la politique (finalité, budget, catalogue) et le « code vient aux données ».* |
| « Et si l'agent de Dana propose un mauvais mandat ? » | L'agent **propose**, mais seul l'utilisateur **signe**. La clé Ed25519 est sur le téléphone de Dana et ne le quitte jamais : l'agent ne peut pas s'auto-attribuer des permissions. |
| « Et l'inférence en croisant plusieurs réponses autorisées ? » | Le **budget de requêtes** du mandat borne l'extraction progressive, et OPA permet d'ajouter des **combinaisons interdites** (prévues en bonus). On ne prétend pas avoir résolu l'inférence en général. |
| « Votre classifieur LLM peut être trompé, non ? » | Oui, et c'est voulu : il **détecte et journalise**, il ne protège pas. La protection vient du mandat et de la passerelle. Même si le classifieur se trompe, le LLM n'a jamais reçu la banque (panneau « Ce que voit le LLM »), et le scan des canaris le prouve. |

---

## 6. Ce qu'il reste à trancher
1. ~~Le fournisseur LLM~~ **Tranché : Gemini 3.8 Flash** (offre gratuite, données fictives uniquement, puisque les données de l'offre gratuite servent à l'entraînement). Un modèle local (Ollama) viendra **en supplément, plus tard**. Avant d'en dépendre, relever dans AI Studio les quotas gratuits réels (requêtes par minute et par jour).
2. **La langue du spectacle** : hébreu ou anglais, selon le jury (Q32). L'interface est en anglais dans tous les cas, et le champ libre accepte l'hébreu.
3. **Le persona** : « Dana » (Q33, recommandé).
4. **Les appareils** : nos propres téléphones sur notre point d'accès (Q34, recommandé).
5. **Le seul vrai verrou : Q9.** Il faut savoir si le hackathon dure **24 h ou 48 h**, quels sont les profils de l'équipe, et surtout **ce que le règlement autorise de préparer avant le top départ** (design, code). La réponse change complètement la stratégie pour P1 (design), P5 (sandbox) et P6 (mTLS).
