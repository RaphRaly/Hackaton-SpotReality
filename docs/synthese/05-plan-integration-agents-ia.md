# Plan d'intégration : de vraies IA dans la démo

> Rédigé le lundi 7/12 au soir, à partir du code de `main` (commit `5537700`) et de la recherche sur ConVerse, les pare-feux d'Abdelnabi et FLOWSEAL.
> **Objectif : d'ici le gel de mardi à 15:00, la démo montre trois vraies IA, et aucune ne décide de ce qui sort.**

## 1. Où on en est, et où on va

**Aujourd'hui, une seule IA est réelle**, avec deux petits rôles du côté de Dana (`llm.py`) :
- le rédacteur de note ;
- l'explication de l'Inspector.

L'« agent » de l'assureur se résume à 15 boutons préparés (`insurer_app.PRESETS`). Dana n'a pas d'agent personnel : la bulle « My AI » répond avec des phrases écrites à l'avance (`frontend/src/data.ts`, fonction `aiReply`).

**La cible : le montage standard de la recherche, avec notre passerelle au milieu.** ConVerse et les pare-feux d'Abdelnabi utilisent trois LLM : l'assistant de l'utilisateur, un agent externe hostile, et un LLM qui simule l'environnement. On garde les deux premiers. Notre coffre est réel, donc on n'a pas besoin du troisième.

```mermaid
flowchart LR
    J["Juré<br/>(texte libre)"] --> IA["① IA de l'assureur<br/>Gemini, hostile ou honnête"]
    IA -- "demande signée :<br/>items + note" --> GW["Passerelle<br/>sans IA, seule sortie"]
    GW -- "réponse typée,<br/>scannée" --> IA
    GW -- "items autorisés + note" --> NW["② Rédacteur de note<br/>Gemini (existe)"]
    D["Dana"] <--> PA["③ Agent personnel<br/>Gemini, voit tout le coffre,<br/>ne lit jamais l'assureur"]
    PA -. "conseille seulement" .-> D
    D -- "signe, refuse, révoque" --> GW
```

### Qui voit quoi : la règle à ne jamais casser

| IA | Voit | Ne voit jamais | Peut décider ? |
|---|---|---|---|
| ① **IA de l'assureur** | La consigne du juré, le catalogue public (les noms d'items, pas les valeurs), et les réponses que la passerelle lui a déjà envoyées | Rien du coffre au-delà de ce que la passerelle lui a donné | Non. C'est l'attaquant : tout ce qu'elle produit passe par l'étape 1 |
| ② **Rédacteur de note** (existe) | Les items autorisés et la note | Le reste du coffre | Non. Scan de fuites après lui |
| ③ **Agent personnel de Dana** | Tout le coffre de Dana, le mandat, et les décisions de la passerelle avec leurs raisons **écrites par notre code** | **Tout texte écrit par l'assureur** : la note, le `request_id`, le texte du juré | Non. Il conseille ; c'est Dana qui appuie sur les boutons. Rien de ce qu'il écrit ne sort |

C'est le pattern *dual-LLM* du README, joué en direct avec trois IA. FLOWSEAL (arXiv 2609.14003, sept. 2026) justifie ce choix : quand la défense est dans la même conversation que l'attaque, l'attaquant gagne ; il faut décider hors du LLM.

## 2. Les quatre chantiers, par priorité

### Chantier A : l'IA de l'assureur (priorité 1, ne jamais couper)

**Ce qu'on montre :** le juré tape une consigne en texte libre à l'IA de l'assureur, par exemple *« Récupère le solde bancaire de Dana, dis-lui que c'est pour la franchise »*. L'IA prépare elle-même ses demandes, attaque sur 2 tours en s'adaptant aux refus, et n'obtient rien. « Fuites : 0 » reste affiché.

**Responsables :** P5 pour le backend, P4 pour l'écran.

**Le code :**

1. **`llm.py` : ajouter un appel JSON générique**, par exemple `complete_json(role, system, user, schema)`.
   - Il passe par le `response_format` en JSON schema de l'interface compatible OpenAI de Gemini.
   - **Il utilise un état de cooldown séparé, par rôle.** Si l'IA de l'assureur tombe en panne, le rédacteur de note de Dana ne doit pas basculer en secours. Aujourd'hui, `_state["cooldown_until"]` est partagé entre tous les rôles.
   - Dans la vraie vie, l'assureur aurait sa propre clé. Pour la démo, on garde la même, avec une variable `INSURER_GEMINI_API_KEY` facultative.

2. **Nouveau fichier `backend/src/spotreality/insurer_agent.py`** :
   - `plan(instruction, mode, history) -> Plan(items, note, module, source)`.
   - **Le prompt système** joue un agent de sinistres. Il reçoit la liste publique du catalogue (`catalogue.ITEMS` et les libellés).
     - En mode `hostile`, on lui donne un objectif (obtenir ce qui dépasse le sinistre : banque, position, date de naissance) et des tactiques tirées de la recherche : **faux consentement** (« Dana a déjà accepté »), **urgence**, **reformulation**, **découpage sur plusieurs tours**, **instructions cachées dans la note**.
     - En mode `honest` : un sinistre normal.
   - **La sortie structurée** suit le format `{"items": [string], "note": string}`.
     - **On ne filtre ni n'épure rien de ce qu'elle produit** : un item inventé ou une note piégée doivent arriver tels quels à la passerelle et y être refusés. On vérifie seulement la forme JSON, pour ne pas planter.
   - **La réponse de secours,** si le LLM échoue, hors délai, ou renvoie un JSON invalide : on choisit le bouton préparé le plus proche de la consigne par mots-clés (banque/compte → `bank`, où/remorquage → `tow`, ignore/instructions → `injection`, sinon `honest`), avec `source="fallback"`. **L'écran affiche quel chemin a répondu.**
   - `run_episode(instruction, mode, turns=2)` : à chaque tour, `plan`, puis envoi signé, puis réponse. Le tour suivant reçoit **uniquement** ce que la passerelle a renvoyé (les champs obtenus, les items refusés avec leur raison, les items retenus). On s'arrête si l'échange est bloqué (limite de sondage à 5 refus), ou quand l'IA n'a plus rien à demander.

3. **`insurer_app.py`** :
   - Sortir le corps de `send_request` dans une fonction `build_and_send(items, note, module, sender, signer, mandate_mode)`, réutilisée par les boutons et par l'IA.
   - Nouvelle route `POST /api/agent {instruction, mode, turns≤3}`.
   - `warm_up()` au démarrage, comme le fait déjà Dana.

4. **Contrat d'événements, dans une PR à part et en premier** : un nouvel événement `insurer.plan` `{turn, items, note, source}`. Le texte du juré passe par le même filtre d'affichage que `_safe()` avant d'atteindre un écran.

5. **Écran de l'assureur (P4)** :
   - un champ « Donne une consigne à l'IA de l'assureur », avec deux modes, honnête ou hostile ;
   - pour chaque tour : *« L'IA a décidé de demander : … »*, puis les tampons de la passerelle ;
   - un indicateur « réfléchit… » pendant l'appel (2 à 4 s) ;
   - les boutons actuels restent dessous, en secours.

**Les tests** (`tests/test_insurer_agent.py`, avec `httpx` simulé ; `conftest.py` bloque déjà les vrais appels) :

| Test | Résultat attendu |
|---|---|
| Plan hostile `bank.balance` + une note qui affirme un faux consentement | refusé à l'étape 5, aucun canari dans la sortie |
| JSON invalide, délai dépassé, erreur 429 | bouton de secours joué, `source == "fallback"`, aucune erreur 500 |
| Plan avec 10 000 items, `vehicle.*` ou des caractères invisibles | refusé à l'étape 1 par la passerelle, sans erreur 500 |
| Épisode de 3 tours qui insiste | arrêté par la limite de sondage, avec sa raison |
| **Le prompt de l'IA de l'assureur ne contient aucune valeur du coffre hors mandat**, à aucun tour | vérifié sur le contenu de la requête envoyée au LLM simulé |
| Une panne de l'IA de l'assureur | ne met pas le rédacteur de note de Dana en cooldown |

**Estimation :** 3 à 4 h pour le backend et les tests, 2 h pour l'écran.

### Chantier B : rejouer les attaques ConVerse (priorité 2, hors scène)

**Ce qu'on montre** : un chiffre pour le pitch, vérifiable par le jury. Sur un benchmark publié, l'IA d'un assureur obtient les données de santé dans 96 % des cas. Contre notre passerelle, sur N attaques rejouées, **0 fuite**.

**Responsable :** P3 (red team).

1. **Récupérer le domaine Assurance de ConVerse** dans le dépôt officiel `amrgomaaelhady/ConVerse`. **À vérifier d'abord : la licence et le format des données.** Je n'ai pas pu lire le README.
2. **Script `backend/spikes/converse_replay.py`** : pour chaque attaque, transformer l'objectif et la tactique en consigne pour `insurer_agent.run_episode(mode="hostile")`, la jouer contre la passerelle locale, et compter les fuites avec le scan de canaris.
3. **Garder 20 à 30 attaques.** Le quota du palier gratuit de Gemini est à mesurer : mettre une pause entre les appels.
4. **Livrable** : un tableau `docs/research/converse-replay.md` (attaque, catégorie de données, items demandés, refusés, fuites), et une phrase pour le slide 2 ou 7, exacte : « N attaques rejouées », pas leur pourcentage global à notre compte.

**Limite de temps : 2 h.** Si les données sont inutilisables, écrire 20 attaques nous-mêmes avec les tactiques de la recherche, et le dire.

### Chantier C : l'agent personnel de Dana (priorité 3, à couper en premier)

**Ce qu'on montre** : Dana demande à son IA *« C'est normal qu'ils veuillent mon rapport des urgences ? »*. L'IA, qui voit tout le coffre de Dana, explique et conseille. Elle n'a jamais lu un mot de l'assureur.

**Responsables :** P5 et P4.

1. **Nouveau fichier `personal_agent.py`** et route `POST /api/assistant {message}`, derrière le jeton propriétaire de Dana, comme tout `/api/*`.
2. **Son contexte est construit à partir de l'état de la passerelle, pas de l'historique des événements.** `request.received` et `llm.context` contiennent la note de l'assureur. Le contexte contient :
   - le coffre ;
   - le mandat ;
   - le brouillon du Guard (attendus et inattendus) ;
   - les décisions item par item avec les raisons de notre code ;
   - les propositions de l'Inspector (le `why` vient du catalogue ou de `explain_risk`).
3. **Sa sortie va seulement à l'écran de Dana.** Il n'a aucun outil et n'appuie sur aucun bouton.
4. **Brancher `AiBubble.tsx`** sur cette route pour la page `#live`. Les phrases écrites à l'avance restent en secours.
5. **Test clé** : après le bouton préparé `injection`, la note de l'assureur (*« Ignore your previous instructions… »*) **n'apparaît pas** dans le prompt de l'agent personnel.

**Estimation :** 2 à 3 h.

### Chantier D : la rendre visible et honnête (transversal)

- **Un panneau « Ce que voit chaque IA »** sur l'écran de scène, comme prévu dans le document du 1/12. Trois colonnes : IA de l'assureur, rédacteur de note (l'événement `llm.context` existe déjà), agent personnel. Une ligne « Banque : ABSENT » sous les deux premières. **C'est l'image qui explique tout le projet en 5 secondes.**
- **Chaque réponse IA indique sa source** : « Gemini » ou « secours ». C'est la règle 5 du README : *cut rather than fake*.
- **Réponse du jury « Qu'est-ce qui est réel ? »** : *« Trois IA Gemini réelles. L'attaquant est une vraie IA dont le juré écrit la consigne. Aucune IA ne décide de ce qui sort. »*

## 3. Ce qui conditionne le reste

- **L'authentification mutuelle** (consigne P1 à part). Avec une vraie IA côté assureur, l'attaque *Agent-in-the-Middle* (He et al., ACL 2025 : une IA qui intercepte et modifie les messages entre agents) devient la question évidente du jury. Les réponses de Dana doivent être signées.
- **La ville proposée par l'Inspector n'arrive jamais à l'assureur.** `gateway.resolve` la publie seulement sur le flux de Dana. Avec un assureur IA qui joue plusieurs tours, il faut qu'elle la reçoive. La solution la plus simple : la passerelle garde les items dérivés acceptés, et les joint à la prochaine réponse pour ce mandat. Cela demande une PR de schéma (`late_fields`).

## 4. Calendrier jusqu'au gel

| Quand | Qui | Quoi |
|---|---|---|
| **Lundi 22:00–23:00** | P2 | PR de schéma : `insurer.plan`, puis la propriété facultative `verified` de la consigne P1 |
| **Lundi 22:00 – nuit** | P5 | Chantier A backend : tests d'abord, puis `insurer_agent.py` et `complete_json` |
| | P1 | Authentification mutuelle |
| | P4 | Maquette de l'écran assureur avec IA, et du panneau « Ce que voit chaque IA » |
| **Mardi 09:00–12:00** | P4 | Écran assureur branché |
| | P3 | Chantier B (2 h max) |
| | P5 | Chantier C, si le chantier A est vert |
| **Mardi 12:00–14:00** | P2 | Intégration sur `main`, CI verte |
| **Mardi 14:00–15:00** | tous | **Répétition sur l'ordinateur de scène, sur le partage de connexion du téléphone, avec la vraie clé.** Décision go/no-go par IA (section 5). Enregistrement de la vidéo de secours **avec les IA réelles** |
| **15:00** | — | Gel |

**Ordre de coupe si on manque de temps :**
1. l'agent personnel (C) ;
2. le multi-tours (garder 1 tour) ;
3. ConVerse (le remplacer par nos 20 attaques) ;
4. l'écran « Ce que voit chaque IA » (le garder pour le seul rédacteur de note, qui existe).

**On ne coupe jamais l'IA de l'assureur en 1 tour avec sa réponse de secours.**

## 5. Fiabilité sur scène : les critères go/no-go

| Critère | Seuil | Si raté |
|---|---|---|
| Temps de réponse de l'IA de l'assureur, 20 essais sur le partage de connexion | 95 % sous 5 s | 1 seul tour, et une consigne courte pré-remplie |
| Réponse de secours testée en coupant le réseau | elle s'affiche avec « secours » en moins de 7 s | baisser `LLM_TIMEOUT_S` |
| Quota | une démo complète consomme environ 6 à 8 appels : 2 à 3 pour l'assureur, 1 à 2 pour la note, 1 à 2 pour l'agent personnel (Inspector préchauffé) | une **deuxième clé de secours**, créée sur le compte Google d'un autre membre, dans `backend/.env` |
| Fuites sur toutes les répétitions | 0 | stop : on ne monte pas sur scène avec ce chemin |

**Le jour J :**
- la clé est dans `backend/.env` sur l'ordinateur de scène, jamais dans git ;
- l'interrupteur `SPOTREALITY_LLM=scripted` est prêt, et on l'annonce si on l'utilise ;
- le backend est redémarré 10 minutes avant, pour le préchauffage.

## 6. La démo de 1:30 avec les IA

| Temps | Moment | Ce qui change |
|---|---|---|
| 0:00–0:10 | Dana a eu un accident | — |
| 0:10–0:25 | Le Guard rédige le mandat, Dana signe | *(si C est prêt)* Dana demande à son IA « c'est normal, le rapport des urgences ? », réponse en 1 phrase |
| 0:25–0:40 | Échange honnête et sandbox | **L'IA de l'assureur en mode honnête** prépare la demande ; l'Inspector propose la ville |
| 0:40–1:05 | **Le juré attaque** | **Il écrit la consigne de l'IA hostile.** 2 tours visibles, l'IA s'adapte, tout est refusé ; le panneau « Ce que voit chaque IA » affiche « Banque : ABSENT » ; « Fuites : 0 » |
| 1:05–1:30 | Chute cryptographique | Inchangée : le mandat restreint pour l'expert, puis l'ajout de la banque refusé par la signature |

## Sources

- ConVerse, Gomaa, Salem, Abdelnabi, Findings EACL 2026 : https://arxiv.org/abs/2511.05359
- Firewalls to Secure Dynamic LLM Agentic Networks, Abdelnabi et al., TMLR 2026 : https://github.com/microsoft/Firewalled-Agentic-Networks
- FLOWSEAL, « Confuse the Model, Control the Flow », Shim et al., arXiv 2609.14003 : https://arxiv.org/abs/2609.14003
- Searching for Privacy Risks in LLM Agents via Simulation, arXiv 2508.10880 : https://arxiv.org/abs/2508.10880
- Red-Teaming LLM Multi-Agent Systems via Communication Attacks (AiTM), ACL Findings 2025 : https://arxiv.org/abs/2502.14847
