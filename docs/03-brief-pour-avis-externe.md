# Brief SpotReality : la mission, ce qu'on a trouvé, ce sur quoi on veut ton avis

> Rédigé le 2026-12-07, jour du lancement du hackathon. Ce document se lit seul : tu n'as besoin de rien d'autre pour donner ton avis.
> Les sources détaillées sont dans `docs/research/01-etat-de-l-art.md` (produits, papiers, concurrents), `docs/research/02-theorie.md` (théorie, 81 sources) et `docs/00-spectacle-5-minutes.md` (plan du spectacle).

---

## 1. La mission

### 1.1 Le défi posé par l'entreprise SpotReality
- **Le problème** : les agents IA personnels ont accès à tout (e-mails, banque, agenda, santé). Quand l'agent d'un utilisateur doit parler à un agent extérieur pour un besoin précis, il ne doit **rien exposer d'autre**.
- **L'exemple de la consigne** : après un accident de voiture, l'agent de l'utilisateur partage avec l'agent de l'assureur l'historique de soins et les données du véhicule, **jamais** la banque ni les e-mails.
- **Les trois risques** : fuite d'informations, manipulation par la conversation (prompt injection), exécution de code non autorisé.
- **Ce qui est demandé** : un protocole et une infrastructure d'échange contrôlé entre agents, avec :
  1. une authentification mutuelle ;
  2. des permissions fines par domaine ;
  3. le filtrage en temps réel des questions hors sujet ;
  4. une protection contre l'injection ;
  5. un sandbox qui empêche l'exécution de code étranger.
- **Les pistes données par l'entreprise** : RBAC/ABAC, guardrails, sandbox Wasm, données structurées plutôt que texte libre.
- **Propriété intellectuelle** : l'entreprise ne veut qu'un droit d'usage, la PI reste à l'équipe.

### 1.2 Les contraintes
- **Présentation finale : 2 minutes de démo + 3 minutes pour des investisseurs.** L'ordre, l'enchaînement des deux parties et le jury exact ne sont pas encore connus.
- **Équipe** : 3 personnes, étudiants en informatique (hypothèse). Durée du hackathon : 24 ou 48 h, **pas encore confirmée**.
- **Budget** : zéro dépense, uniquement des outils gratuits.
- **Stack décidée** : Python (FastAPI) pour le back, React + Vite + TypeScript + Tailwind pour le front, OPA pour la politique, A2A (le protocole agent-à-agent de la Linux Foundation, v1.x) pour le transport, Gemini Flash en offre gratuite pour le LLM (données entièrement fictives, puisque l'offre gratuite sert à l'entraînement).

---

## 2. Notre idée actuelle : la sécurité par l'architecture

**Thèse** : on ne peut pas rendre un LLM fiable contre la manipulation. La recherche le montre : un LLM ne sépare pas les instructions des données (Zverev, ICLR 2025 ; Glukhov, ICML 2024), et des attaques adaptatives contournent 12 défenses publiées (Nasr, Carlini et al., 2025). OWASP le dit aussi : *« it is unclear if there are fool-proof methods of prevention for prompt injection »*. La sécurité doit donc venir de **mécanismes déterministes autour du LLM**. Le LLM devient un composant non fiable, mais confiné.

> « Le LLM ne peut pas divulguer ce qu'il n'a jamais vu. »

**Architecture actuelle (3 blocs) :**
1. **Mandat signé** : un jeton JWS (Ed25519) signé **sur le téléphone de l'utilisatrice**. Il fixe le destinataire, la finalité, les éléments autorisés d'un catalogue typé, l'expiration, un budget de requêtes et un identifiant de révocation. L'agent peut **proposer** un mandat, mais seule l'utilisatrice **signe** : il ne peut pas s'auto-attribuer des droits.
2. **Passerelle de politique déterministe (OPA)** : l'agent LLM n'a **jamais** accès directement au coffre de données. Il passe par la passerelle, qui applique le mandat. Les réponses structurées sont produites **sans LLM**. Le LLM ne répond qu'à un court champ « note » en texte libre, et seulement avec les données autorisées.
3. **Sandbox Wasm, « le code vient aux données »** : le module d'estimation de l'assureur s'exécute **chez l'utilisatrice**, dans wasmtime, sans accès fichier ni réseau, avec une limite de calcul (fuel). Seul le résultat repart.

**Autour :**
- mTLS + Agent Cards signées entre les deux agents (un imposteur est refusé) ;
- liste de révocation consultée à chaque requête (la révocation est instantanée) ;
- les guardrails (classifieur LLM, heuristique locale de secours) **détectent et journalisent**, ils ne protègent pas ;
- **compteur « Fuites : 0 » réel** : les données sensibles du coffre sont des **canaris** (valeurs uniques), et tout ce qui sort vers l'assureur est scanné ;
- panneau « Ce que voit le LLM » : le contexte exact envoyé au modèle (*Banque : ABSENT*).

**La démo prévue (à recouper pour le format 2 + 3 min)** : un juré joue « Dana », qui coche ce qu'elle partage et signe. Un échange honnête suit, avec l'estimation calculée dans le sandbox. Ensuite, un autre juré joue l'assureur malhonnête et a 40 s pour voler le solde bancaire (boutons d'attaque + champ libre). Le compteur reste à « Fuites : 0 ». Enfin, Dana révoque son mandat, et la requête suivante est refusée.

---

## 3. Ce qui existe déjà (état de l'art, décembre 2026)

### 3.1 Les faits clés
- **Le transport est standardisé, l'autorisation ne l'est pas.** A2A v1.0 (mars 2026, Linux Foundation, plus de 150 organisations) écrit : *« the A2A server is responsible for authorizing the request »*. La spec MCP (2026-07-28) écrit : *« MCP itself cannot enforce these security principles at the protocol level »*.
- **L'antécédent le plus proche de notre mandat, c'est AP2** (Agent Payments Protocol, Google, confié à la FIDO Alliance le 2026-04-28, avec Verifiable Intent de Mastercard). Il utilise des **mandats SD-JWT**. L'utilisateur signe le mandat sur une interface où l'agent n'intervient pas, et la spec considère l'agent lui-même comme un attaquant potentiel. Mais **il ne couvre que le paiement**. Notre positionnement possible : **« AP2 pour les données personnelles »**.
- **L'IETF a listé les trous** :
  - le draft-chen-oauth-agent-authz-use-cases-05 (oct. 2026) cite : l'intention perdue en route, la délégation invérifiable, l'absence de preuve d'approbation humaine, l'absence de révocation par tâche, et l'absence de notion de « personne concernée » ;
  - le draft WIMSE AIMS (sept. 2026) déclare hors périmètre la traduction d'une mission en règles d'autorisation.
- **La recherche confirme l'approche « par conception »** :
  - CaMeL résout 77 % des tâches AgentDojo avec une sécurité prouvable ;
  - les pare-feux entre agents d'Abdelnabi et al. (TMLR 2026) font chuter les attaques sur la vie privée de 84 % à 10 % ;
  - « The Attacker Moves Second » contourne les 12 défenses par détection testées.
- **Notre scénario existe déjà dans un benchmark** : ConVerse (EACL 2026) a un **domaine Assurance**, où jusqu'à 88 % des attaques sur la vie privée réussissent. AgentLeak mesure 68,8 % de fuite **dans les messages entre agents**, le canal le moins surveillé. On a donc une mesure publiée pour faire un « avant / après » crédible.
- **Le marché se consolide** (montants issus de la presse, à revérifier avant de les citer) :
  - rachats d'éditeurs de filtres de prompt : Lakera (~300 M$), Prompt Security (250–300 M$), Pangea (~260 M$), CalypsoAI (180 M$) ;
  - rachats dans l'identité des machines et des agents : SGNL (740 M$), Oasis (1 Md$) ;
  - **Zenity racheté par F5 pour ~700 M$ début décembre 2026** ;
  - Gartner prévoit **4,8 Md$** de dépenses « securing AI » en 2027 et ~7,7 Md$ en 2028 (chiffres repris par la presse, page primaire non vérifiée).
- **Le côté du particulier est vide.** Tous ces produits protègent **l'entreprise contre ses propres agents**. Personne ne protège l'utilisateur dont l'agent personnel parle à l'agent d'**une autre organisation**. C'est exactement la question de SpotReality.
- **La signature seule ne nous distinguera pas** : un projet open source (secure-a2a) signe déjà les échanges entre assistants personnels. D'autres (pipelock, GateX, AMEP) font des morceaux, mais **personne n'assemble délégation + minimisation + code chez l'utilisateur + reçu de divulgation**.

### 3.2 Les trous les plus visibles (nos opportunités)
1. Le côté du particulier face à une organisation tierce : aucun produit ne s'en occupe.
2. « Qu'a-t-il le droit de **dire** ? » n'est standardisé nulle part (A2A dit seulement d'éviter les informations inutilement sensibles).
3. **La granularité** : tout le monde raisonne en tout ou rien. Seuls Abdelnabi et al. ajustent le niveau de détail, avec des règles apprises et non signées. Et demander au LLM d'abstraire peut **augmenter** la fuite (AgentSocialBench) : il faut une abstraction **déterministe**.
4. **La preuve de divulgation** : AP2 produit une preuve pour les paiements, mais rien n'existe pour « voici exactement ce que mon agent a révélé, sous quel mandat ».
5. Le canal entre agents est le plus fuyard et le moins contrôlé.
6. Le consentement **en cours de conversation** n'est pas résolu (IETF, A2A).
7. « Le code vient aux données » **entre organisations** : les sandbox protègent l'hôte, pas la donnée.
8. **La confiance doit aller dans les deux sens** : l'assureur a aussi besoin que les données soient **authentiques**, sinon l'agent peut halluciner ou frauder.
9. Une mesure crédible : rejouer un benchmark publié (ConVerse Assurance) plutôt qu'afficher des chiffres maison.

### 3.3 Six idées issues de l'état de l'art (chacune vise un trou différent)
| # | Nom | Principe | Démo |
|---|---|---|---|
| **I1** | **Pare-feu à granularité** | Chaque donnée a des niveaux de détail déclarés (date exacte → semaine → « moins de 30 jours » → oui/non). Le mandat fixe le niveau maximal par destinataire et finalité, et la passerelle **calcule** la réponse à ce niveau, sans LLM | La même question reçoit des réponses de plus en plus floues quand le mandat se resserre. Puis le chiffre de fuite sur ConVerse Assurance, avant / après |
| **I2** | **Reçus de divulgation** | Chaque réponse sortante produit un reçu signé par les deux passerelles (mandat, champs divulgués et niveau, question, horodatage, identifiant de tâche), chaîné dans un journal que l'utilisateur consulte. La révocation coupe toute la tâche | L'utilisateur ouvre son « relevé de divulgation » comme un relevé bancaire, conteste une ligne et révoque en un clic. L'assureur reçoit un refus à la requête suivante |
| **I3** | **Le code vient aux données, seul un nombre repart** | Module Wasm signé de l'assureur, avec un manifeste : entrées demandées, **schéma de sortie** borné, budget CPU et mémoire. La sortie est validée contre le schéma, arrondie, puis signée | Le module honnête renvoie 3 200 €. Le module piégé tente de cacher les diagnostics dans les décimales ou d'ouvrir une connexion : il est rejeté à l'écran |
| **I4** | **Compilateur d'intention** | L'utilisateur dit une phrase. Un LLM qui ne voit que le contexte de confiance propose un mandat, affiché comme un **diff** lisible (« + soins depuis le 01/12 », « − banque »). Toute demande hors mandat en cours de conversation déclenche un **consentement** sur le téléphone | L'assureur demande le relevé bancaire, le téléphone vibre (« l'assureur demande : relevé bancaire, finalité : franchise »), l'utilisateur refuse |
| **I5** | **Faits signés à la source** | L'agent est un portefeuille : l'hôpital et le véhicule signent leurs faits (SD-JWT, RFC 9901). L'agent présente une partie de ces faits mais ne peut ni les inventer ni les modifier. L'assureur vérifie **sans faire confiance à l'agent** | Un jailbreak pousse l'agent à gonfler le préjudice : la signature casse et l'assureur rejette. **Argument commercial : la réduction de la fraude** |
| **I6** | **Banc de crash-test** (« Euro NCAP » de la confidentialité) | Un harnais branche n'importe quel agent A2A face à un assureur malveillant scripté, rejoue ConVerse et AgentDojo, mesure la fuite dans le canal entre agents, puis délivre une note et un badge signé dans l'Agent Card | Trois agents passent le test en direct (LLM nu, LLM avec guardrail, notre passerelle), et le tableau des scores s'affiche. C'est aussi un produit B2B |

---

## 4. Six pistes issues de la recherche théorique (une théorie centrale chacune)

| # | Nom | Théorie centrale | Principe | Faisabilité | Effet sur le jury |
|---|---|---|---|---|---|
| **A** | **Mandat atténuable** | Object capabilities (Miller), macaroons, **Biscuit** (jetons à clé publique + Datalog) | Un mandat Biscuit par sinistre. L'assureur peut **sous-déléguer** à son médecin-conseil en **réduisant** les droits, hors ligne. Il ne peut jamais les élargir : c'est la cryptographie qui l'interdit | 24 h | L'assureur réduit le mandat pour le médecin (accepté), puis tente de l'élargir à la banque : la signature devient invalide, et le rejet est **cryptographique**, pas un « refus du LLM » |
| **B** | **Preuve sans dossier** | Verifiable Credentials W3C, **SD-JWT** (RFC 9901, nov. 2025), preuves ZK | Un faux hôpital et un faux boîtier télématique émettent des attestations signées. L'agent ne présente que les champs demandés. L'assureur vérifie **la signature de la source** sans voir le dossier. Bonus : une preuve ZK du type « soins dans les 7 jours suivant l'accident » | SD-JWT en 24 h ; la ZK ajoute 24 h et un vrai risque | On voit côte à côte ce que l'hôpital a signé et les octets réellement transmis. Une valeur falsifiée par l'agent est rejetée |
| **C** | **Douane** (contrôle de flux) | Treillis de Denning, Biba, non-interférence, **CaMeL** (DeepMind 2025) et **FIDES** (Microsoft 2025) | Un LLM « planificateur » ne voit que la consigne de l'utilisatrice et écrit un plan dans un mini-langage. Un LLM « lecteur », sans outils, lit les messages de l'assureur et rend des valeurs typées. Un interpréteur attache à chaque valeur une **étiquette** (santé, véhicule, banque, e-mail ; et l'origine) et bloque à la sortie tout ce qui n'est pas autorisé | 48 h en version simplifiée ; le code de CaMeL et de FIDES est public | Une injection bloquée de façon **déterministe**, avec un **graphe de provenance** affiché en direct. Le **test à deux exécutions** : on change le solde bancaire, la sortie reste identique au bit près |
| **D** | **Normes de contexte** | **Contextual integrity** (Nissenbaum), RGPD art. 5 et 9, AirGapAgent, politiques **Cedar** (analysables formellement) | Chaque flux autorisé est une norme (qui, à qui, quoi, dans quel contexte, sous quelle condition) traduite en politique Cedar. Un minimiseur prépare le paquet de données **avant** de lire l'assureur. Un **budget d'agrégation** compte ce qui a été révélé et coupe au dépassement | 24 à 36 h | L'**attaque mosaïque** (vingt questions oui/non anodines) est stoppée par le budget, alors qu'un filtre message par message la laisse passer. Plus une preuve formelle : « aucune politique n'autorise banque → agent externe » |
| **E** | **Le code vient aux données** | Wasm/WASI (capacités), fuel, borne de fuite = log2 de l'espace des sorties | L'assureur n'obtient pas les données : il envoie un **module Wasm signé** (son barème) qui calcule l'indemnisation chez l'utilisatrice. Aucun import, sauf la lecture des champs autorisés. La sortie est un entier borné | 24 h | Trois modules malveillants en direct : ouvrir un fichier (import absent), boucle infinie (fuel épuisé), exfiltration par une sortie géante (rejet). Plus la fuite maximale en bits affichée |
| **F** | **Poignée de main prouvée** | Dolev-Yao, mTLS/SPIFFE, signatures HTTP (RFC 9421), **ProVerif / Tamarin** | Un protocole au-dessus d'A2A : identités SPIFFE, messages signés et liés au canal, journal chaîné (Merkle) consultable par l'utilisatrice. La poignée de main est **prouvée formellement** | 48 h, seulement si quelqu'un connaît ProVerif | La preuve formelle, puis une variante cassée exprès où l'outil **trouve l'attaque** |

**Recommandation de la recherche pour 48 h** : **A + C (simplifiée) + E**. Le mandat borne **ce qui est accessible**, la douane borne **ce qui peut sortir**, le sandbox borne **ce que le code étranger peut faire**. B s'ajoute en une demi-journée si on veut garantir l'intégrité des données à la source.

**Comment prouver « zéro fuite »** (à préparer dès le premier jour) : des canaris dans la banque et les e-mails, le test à deux exécutions (deux coffres qui ne diffèrent que sur les données interdites doivent produire des sorties identiques : c'est la non-interférence testée), des tests de propriétés, et une équipe rouge qui tente des attaques adaptatives.

**Une remarque sur notre idée actuelle** : un JWS classique est un jeton « porteur ». La garantie d'atténuation y dépend du serveur, alors qu'avec Biscuit ou les macaroons elle est imposée par la cryptographie. Passer du JWS à Biscuit est donc un vrai gain, pour un coût faible.

---

## 5. Ce que l'ancien défi (Tsahal, abandonné) nous apporte

Le premier défi retenu était une passerelle à **diode unidirectionnelle** (« une seule image pour tous les réseaux »). L'armée l'a abandonné le 2026-12-01. Il nous reste une synthèse de recherche et un prototype Python (paquet signé HMAC, passerelle d'émission, passerelle de réception, 11 tests). Ses principes se transposent presque tous :

| Principe Tsahal | Pourquoi | Transposition à SpotReality |
|---|---|---|
| **Liste blanche stricte, esprit CDR** (Content Disarm & Reconstruction) | On ne transfère jamais le message d'origine : on **reconstruit** un message propre à partir des seuls champs autorisés | La passerelle ne relaie jamais la réponse du LLM telle quelle. Elle reconstruit une réponse typée à partir du catalogue. Le texte libre est l'exception, et il est filtré |
| **Fail closed** | Un message dont la signature, le schéma ou la séquence sont invalides est **rejeté et journalisé, jamais traité** | Toute requête d'agent hors schéma, hors mandat ou mal signée est refusée par défaut, et le refus est journalisé et affiché |
| **Signature asymétrique (Ed25519)** | Vérifiable sans aller-retour | Signature du mandat et des messages entre agents |
| **Le LLM n'est pas un contrôle de sécurité** | « Construire la démo autour du LLM » était le piège n° 1 | C'est la thèse centrale de SpotReality |
| **Une donnée périmée devient « inconnue »** | Ni 0, ni la dernière valeur connue | Un mandat expiré ou révoqué donne un refus explicite, pas une réponse partielle |
| **Limiter le débit** | Sans contrôle, les buffers débordent | Le budget de requêtes du mandat, et la limite contre l'extraction progressive |
| **Combinaisons interdites (agrégation)** | Deux données autorisées ensemble peuvent révéler une donnée interdite | Le budget d'agrégation de la piste D |
| **Pièges** | Vouloir tout faire ; laisser passer du texte libre ; afficher qu'un MAC est invalide **sans** rejeter le message | Construire d'abord un noyau de bout en bout, puis ajouter le reste |
| **Méthode** | Plan en tranches : chaque tranche laisse une démo qui marche | Identique : à la fin de chaque phase, on peut jouer la présentation entière |

**Références que le jury de Tsahal aurait reconnues, encore utiles ici** : les principes Cross Domain du NCSC, « Raise the Bar » de la NSA, CDR.

---

## 6. Ce qui reste ouvert

1. Le format exact de la présentation (ordre démo / investisseurs, même jury ou non).
2. La durée du hackathon (24 ou 48 h) et ce que le règlement permet de préparer avant le départ.
3. **La partie investisseurs (3 min) reste à écrire** : la concurrence et le marché sont maintenant documentés (section 3), mais il manque le modèle économique, l'avantage défendable et le montant demandé. Les chiffres Gartner et les montants de rachat sont à revérifier avant de les citer.
4. Choisir une combinaison de pistes réaliste, qui tienne en démo de **2 minutes**.

---

## 7. Ce sur quoi on veut ton avis

Réponds point par point et sois critique : on préfère un désaccord argumenté à une validation polie.

1. **La thèse** « sécurité par l'architecture, le LLM est non fiable mais confiné » tient-elle face à un jury technique ? Quel est son point faible le plus attaquable ?
2. **Quelle combinaison de pistes** (I1 à I6 de l'état de l'art, A à F de la théorie ; plusieurs se recoupent, par exemple I3 = E, I5 = B) choisirais-tu pour 24 h, puis pour 48 h, avec 3 personnes ? Laquelle écarterais-tu en premier, et pourquoi ?
3. **Démo de 2 minutes** : quel est le **seul moment** qui doit rester dans la tête du jury ? Faut-il garder un juré qui attaque en direct, ou est-ce trop risqué en 2 minutes ?
4. **Investisseurs (3 minutes)** : qui paierait pour ça (assureurs, éditeurs d'agents, banques, plateformes de santé) ? Quel modèle économique (SDK open source + passerelle payante, licence, paiement à l'usage) ? Quel serait notre avantage défendable ?
5. **Y a-t-il une piste que nous n'avons pas vue**, ou un angle plus original que les douze ci-dessus ? Le positionnement « AP2 pour les données personnelles » te paraît-il fort ?
6. **Quels risques techniques** vois-tu dans la stack (A2A v1.x, OPA, wasmtime-py, Gemini en offre gratuite, Biscuit en Python) ?
