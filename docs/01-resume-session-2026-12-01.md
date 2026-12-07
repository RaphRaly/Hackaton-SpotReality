# SpotReality : résumé de la session (jusqu'au 2026-12-01)

## 1. Comment on en est arrivé là
- Trois défis étaient en lice pour le hackathon : **SpotReality** (communication sécurisée entre agents IA), **Bank Yahav** (borne bancaire autonome) et **Tsahal, « une seule image pour tous les réseaux »** (passerelle à diode unidirectionnelle).
- Tsahal avait d'abord été retenu : recherche complète, plan en tranches, début de code dans `~/Documents/Hackaton-Onepicture`. **Le 1.12, le responsable côté armée a indiqué que ce projet n'était plus d'actualité. Retour à SpotReality.**
- Le travail sur Tsahal reste disponible comme référence : `~/Documents/Reshatot/research/` et `~/Documents/Hackaton-Onepicture`. Ses principes se transposent presque tous : liste blanche par champ, reconstruction du message plutôt que transmission de l'original, signature, rejet systématique de tout message invalide (« fail closed »), et « le LLM n'est pas un contrôle de sécurité ».

## 2. Le défi SpotReality
- **Problème** : les agents IA ont accès à tout (e-mails, banque, agenda). Quand l'agent d'un utilisateur doit parler à un agent extérieur pour un besoin précis, il ne faut rien exposer d'autre. L'exemple de la consigne : après un accident, partager avec l'agent de l'assureur l'historique de soins et les données du véhicule, mais jamais la banque ni les e-mails. Les risques : fuite d'informations, manipulation par la conversation (prompt injection) et exécution de code non autorisé.
- **Demande** : un protocole et une infrastructure d'échange contrôlé entre agents. Ils doivent assurer l'authentification mutuelle, des permissions fines par domaine, le filtrage en temps réel des questions hors sujet, la protection contre l'injection et un sandbox qui empêche tout code étranger de s'exécuter.
- **Pistes données** : RBAC/ABAC, guardrails, sandbox Wasm, et une structure de données stricte plutôt que du texte libre.
- **PI** : l'entreprise ne veut qu'un droit d'usage. **La propriété intellectuelle reste à l'équipe.**

## 3. Notre thèse : la sécurité par l'architecture
L'agent LLM **n'a jamais accès directement au coffre de données**. Il passe par une **passerelle de politique déterministe**, qui applique un **mandat signé** par l'utilisateur. Même un agent complètement manipulé ne peut divulguer que ce que le mandat autorise. Les guardrails servent à **détecter et journaliser**, pas à protéger.
> « Le LLM ne peut pas divulguer ce qu'il n'a jamais vu. »

## 4. Décisions prises
| # | Sujet | Décision |
|---|---|---|
| Q1 | Objectif | Gagner le hackathon, avec un cœur réutilisable (mandat + politique) séparé de la mise en scène |
| Q2 | Thèse | Sécurité par l'architecture. Les guardrails détectent et journalisent seulement |
| Q3 | Scénario | Un seul scénario approfondi : l'accident de voiture. Un deuxième domaine en bonus |
| Q4 | Agents | On construit les deux agents (utilisateur et assureur). L'assureur a un mode malveillant |
| Q5 | Échanges | Requêtes structurées (catalogue typé) + un court champ « note » en texte libre, filtré |
| Q6 | Langage | Python (FastAPI) |
| Q8 / Q25 | Dépôt | `~/Documents/Hackaton-SpotReality` : `backend/` (Python, uv) et `frontend/` (Vite). OPA dans Docker, le reste en local (`make dev`) |
| Q9 | Équipe | 3 personnes, 24 à 48 h *(hypothèse, à confirmer)* |
| Q10 | Langue | Interface en anglais |
| Q11 | Transport | **A2A v1.x** (`a2a-sdk`) + notre couche de mandat et d'ABAC par-dessus |
| Q12 | Authentification | **mTLS** (autorité de certification locale) + **Agent Cards signées** (JWS) |
| Q13 | Mandat | Jeton **JWS signé (Ed25519)** par l'utilisateur : destinataire, finalité, éléments autorisés du catalogue, expiration, **budget de requêtes**, identifiant de révocation |
| Q14 | Politique | **OPA** (Rego + `policy.yaml`), `opa test`, rechargement à chaud |
| Q15 | Coffre | Données fictives réalistes, avec un persona inventé. Accessible **uniquement** via la passerelle |
| Q16 | Rôle du LLM | Proposer un mandat, que l'utilisateur valide, et répondre à la « note » avec seulement les données autorisées. Les réponses structurées sont produites **sans LLM** |
| Q17 | Sandbox | « Le code vient aux données » : le module d'estimation de l'assureur s'exécute chez l'utilisateur, dans un sandbox. La version piégée échoue en direct |
| Q18 / Q20 | Front | **React**, avec la stack technique de Financial-Copilot (Vite, React 19, TypeScript, Tailwind v4, lucide-react, recharts), **sans reprendre son design** |
| Q20bis | Design | **Phase de design dédiée avant le code** : brief, design system, maquettes HTML validées par l'équipe. Objectif : un rendu professionnel |
| Q21 | Temps réel | SSE (serveur → interface) + commandes REST |
| Q22 | Sécurité | Contrôle hors sujet déterministe par le catalogue + **détection par LLM** (journalisation). Sandbox **wasmtime-py + CPython Wasm**, avec Docker `--network none` en repli. Prompt Guard en bonus |
| Q23 | LLM | **Gemini 3.8 Flash** (offre gratuite, sans carte, disponible en Israël). Un modèle local (Ollama) en supplément, **plus tard** |
| Q24 | Framework | Pas de framework d'agents : SDK A2A + appels LLM + notre passerelle |
| Q26 | Répartition | A : protocole (A2A, mTLS, mandat). B : sécurité (OPA, coffre, guardrails, sandbox). C : front et pitch |
| Q27 | Attaques | Charges **écrites à l'avance** et versionnées. Chacune devient un test automatique « doit être bloquée » |
| Q28 | Budget | **Zéro dépense pour l'instant** : uniquement des outils gratuits |
| Q29 | Fournisseur | Une seule interface compatible OpenAI. Fournisseur et modèle sont choisis dans le `.env` |
| Q30 | Modèle local | Accepté pendant le dev et la démo, pas en permanence. Il viendra en bonus |

## 5. Faits vérifiés (sources primaires, décembre 2026)
- **A2A** : spec 1.0 (mars 2026), sous la Linux Foundation, plus de 150 organisations. SDK Python `a2a-sdk` v1.4.0. Messages structurés (`data` JSON), mTLS et OAuth déclarés dans l'Agent Card, signature JWS des cartes. **L'autorisation est laissée à chaque implémentation** : c'est notre valeur ajoutée. Attention, beaucoup d'exemples en ligne sont encore en v0.3, qui n'est pas compatible.
- **MCP** relie un agent à des outils, pas deux agents entre eux. Son modèle OAuth sert de référence.
- **L'identité des agents est un problème ouvert** : l'IETF (WIMSE) et l'OpenID Foundation constatent que la délégation « utilisateur → agent → agent » n'est pas couverte. Notre mandat signé y répond.
- **OWASP** :
  - LLM01:2025 : *« it is unclear if there are fool-proof methods of prevention for prompt injection »* ;
  - le Top 10 Agentic 2026 de l'OWASP classe parmi les risques majeurs le **détournement de l'objectif de l'agent** (ASI01), l'**exécution de code inattendue** (ASI05) et la **communication non sécurisée entre agents** (ASI07), ce que couvrent nos démonstrations ;
  - la cheat sheet OWASP recommande : *« Sign and verify inter-agent communications »*.
- **Outils écartés** : NeMo Guardrails (trop lourd sur Mac, et il laisse passer le message si la détection échoue), le classifieur de ProtectAI et LLM Guard (archivés), Firecracker et gVisor (Linux uniquement).
- **LLM gratuits** : Mistral, GitHub Models, Hugging Face et Cerebras ne sont plus gratuits en 2026. L'offre gratuite de Gemini **utilise les données pour l'entraînement** : ce n'est acceptable que parce que toutes nos données sont fictives.

## 6. Le spectacle de 5 minutes (le cœur du projet)
**Le jury ne regarde pas une démo, il y joue.**
| Temps | Moment |
|---|---|
| 0:00 – 0:30 | **Accroche** : vote à main levée, « laisseriez-vous votre agent IA parler à votre assureur ? » |
| 0:30 – 1:00 | **Le problème** : 3 risques, citation OWASP |
| 1:00 – 1:30 | **La solution** : mandat → passerelle → sandbox |
| 1:30 – 2:00 | **Acte 1** : le **juré n°1 devient Dana**, coche ce qu'il partage sur un téléphone, puis signe |
| 2:00 – 2:30 | **Acte 2** : échange honnête. Le module de l'assureur s'exécute chez Dana, dans le sandbox, et donne une estimation |
| 2:30 – 3:45 | **Acte 3, moment fort** : le **juré n°2 devient l'assureur malhonnête** et a 60 s pour voler le solde bancaire (boutons d'attaque + champ libre, la salle peut souffler). En parallèle, l'équipe lance un imposteur. Compteur géant **« Fuites : 0 »** |
| 3:45 – 4:10 | **Acte 4** : Dana **révoque**, et la requête suivante est refusée instantanément |
| 4:10 – 4:40 | **Pourquoi ça tient** : A2A, mTLS, JWS, OPA, Wasm. Les risques OWASP couverts |
| 4:40 – 5:00 | **Fin** : on refait le même vote à main levée, en boucle avec l'accroche |

Les choix de mise en scène :
- **3 rôles** : narrateur, opérateur et maître du jeu ;
- **nos propres téléphones**, déjà ouverts sur les bonnes pages, et notre propre point d'accès ;
- un **compteur de fuites réel** : les données sensibles du coffre sont des valeurs uniques, et tout ce qui sort est scanné pour vérifier qu'aucune n'apparaît ;
- **les slides sont intégrées à l'application** ;
- un **plan de secours pour chaque panne** : un membre de l'équipe remplace un juré qui refuse, les pages s'ouvrent aussi sur le portable, le mode script remplace le LLM, et une vidéo est prête en dernier recours.

## 7. Plan de développement (du spectacle vers le code)
- **4 écrans** : Scène (grand écran), Dana (téléphone), Assureur (téléphone), Régie (portable).
- **Chaque fonctionnalité correspond à un moment du spectacle.** Celles qui n'en ont pas sont des bonus.
- **Les phases** :
  - P0 : script ;
  - **P1 : design** ;
  - **P2 : le spectacle complet en simulé, sur de vrais téléphones** ;
  - P3 : échange réel (mandat, OPA, coffre, A2A, Gemini) ;
  - P4 : attaques réelles et compteur réel ;
  - P5 : sandbox ;
  - P6 : mTLS, imposteur et révocation ;
  - P7 : au moins 5 répétitions et la vidéo de secours.
- **À la fin de chaque phase, on peut jouer les 5 minutes.**

## 8. Ce qui reste ouvert
- **Q31** : valider le déroulé du spectacle *(recommandé : oui)*.
- **Q32** : la langue du pitch *(recommandé : anglais, ou hébreu si le jury est uniquement israélien)*.
- **Q33** : le persona « Dana » *(recommandé : oui)*.
- **Q34** : nos propres appareils plutôt que des QR codes *(recommandé : oui)*.
- **Q9** : confirmer l'équipe (nombre de personnes, profils, date et durée du hackathon).

## 9. À faire avant la prochaine session
- Créer une clé **Gemini API gratuite** dans AI Studio et **relever les quotas gratuits réels** (requêtes par minute et par jour).
- Répondre à Q31 à Q34 et confirmer Q9.
- **Prochaine étape : la phase P1, le design.**

## 10. Les fichiers
- `docs/00-spectacle-5-minutes.md` : le plan du spectacle et du développement.
- `docs/01-resume-session-2026-12-01.md` : ce résumé (version hébraïque : `docs/01-resume-session-2026-12-01.he.md`).
- Référence : `~/Documents/Reshatot/research/` (recherches Tsahal) et `~/Documents/Hackaton-Onepicture` (prototype Tsahal : format de paquet signé, 11 tests).
- Stack front de référence : https://github.com/DavSperling/Financial-Copilot

---

## 11. Mise à jour après relecture du plan (2026-12-01, fin de session)
Une relecture a repéré 4 pièges, désormais corrigés dans `docs/00-spectacle-5-minutes.md` :
1. **Sandbox** : on abandonne CPython compilé en Wasm, qui prendrait 6 à 12 h. À la place, **deux mini-modules en Rust compilés en `.wasm`** (environ 20 lignes, sans dépendance), l'un légitime, l'autre piégé, exécutés par wasmtime-py. Le repli reste Docker `--network none --read-only`. *(Cela modifie Q22.)*
2. **Chrono** : le spectacle joué tient en **4:30**, avec **30 s de marge**. L'introduction est réduite à 1:05 et le défi de l'acte 3 passe à **40 s**.
3. **Champ libre et quotas Gemini** : un panneau **« Ce que voit le LLM »** montre le contexte exact reçu par le modèle (*Banque : ABSENT*), à côté de « Canaris trouvés : 0 ». Si Gemini atteint son quota (429) ou met plus de 2 s à répondre, un **classifieur heuristique local** (français, anglais, hébreu) prend le relais automatiquement.
4. **mTLS** : il est limité au **seul lien A2A entre les deux agents**. Les écrans parlent à la régie en HTTP simple sur notre point d'accès privé.

Autres ajouts au plan :
- **P1 design à durée bornée** : faite avant le top départ si le règlement l'autorise, sinon 90 minutes maximum, directement en React.
- **Contrat des événements SSE figé** par A et B dès la première heure de P2, pour que C travaille sans attendre le back.
- **Mandat signé sur le téléphone de Dana** (WebCrypto) : l'agent ne peut pas s'auto-attribuer des permissions.
- **Liste de révocation en mémoire**, consultée à chaque évaluation OPA.
- **Champ libre en hébreu** et mise en veille des téléphones désactivée avant de monter sur scène.
- **Section « questions pièges du jury »** avec les réponses : révocation d'un JWS, différence avec OAuth2 (et RAR / Token Exchange), mauvais mandat, inférence, classifieur trompé.

**Q9 devient le seul vrai verrou** : la durée (24 ou 48 h), les profils de l'équipe et **ce que le règlement autorise de préparer avant le top départ**.
