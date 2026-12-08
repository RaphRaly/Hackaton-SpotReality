# Plan d'intégration UI : montrer tout le travail pendant la démo

> Rédigé le lundi 7/12 au soir, à partir du frontend de `main` (`5537700`) et de la branche `preview/vault-ui` (`647fa82`).
> Il complète [05-plan-integration-agents-ia.md](05-plan-integration-agents-ia.md) : les IA y sont branchées côté backend, ce plan les rend visibles.
> **Objectif : en 1:30, le jury voit chacune des 5 exigences du défi prouvée par le vrai système, sans avoir à nous croire sur parole.**

## 1. Le diagnostic : le backend fait beaucoup, l'écran en montre peu

**Ce que voit quelqu'un qui ouvre l'app aujourd'hui :**
- **Sur `preview/vault-ui`** : l'accueil **et** `#live` affichent l'écran « Que veux-tu vérifier ? ». On y trouve un coffre vide, un bouton « Préremplir avec deux données fictives », une question et une réponse. La vraie page live est cachée sous `#lab`.
- **Sur `main`** : la page `#live` existe, mais `live/model.ts` **jette la plupart des événements**. Seuls s'affichent les refus des étapes 1 à 4, les décisions item par item de l'étape 5, le sandbox, la proposition de l'Inspector et la réponse.

| Travail fait | Visible aujourd'hui ? | La donnée existe déjà ? |
|---|---|---|
| Les 10 étapes de la passerelle | ❌ Seulement les refus. Les étapes réussies (signature valide, mandat Biscuit vérifié, budget, réponse sans IA, scan) sont ignorées par `decision()` dans `model.ts` | ✅ Événement `step.decided`, pour chaque étape |
| Requêtes signées Ed25519, nonce, anti-rejeu | ❌ Seulement si refus | ✅ La raison de l'étape 1 le dit en clair |
| Mandat Biscuit signé par Dana | ⚠️ Des puces d'items, sans budget, compte à rebours ni notion de jeton | ✅ `mandate.signed` ; budget dans la raison de l'étape 4 (« request 3 of 20 ») et dans `/api/state` |
| Les règles OPA | ❌ Invisibles en tant que telles | ✅ Les raisons de l'étape 5 viennent de `gateway.rego` |
| L'alerte du Guard « non attendu » | ❌ **Ignorée** (pas de `case` dans `model.ts`) | ✅ `guard.alert` |
| Ce que voit le LLM (dual-LLM) | ❌ **Ignoré** | ✅ `llm.context` (items + note) |
| La source de la note (Gemini ou secours) | ❌ L'étape 8 n'est pas affichée | ✅ Raison de l'étape 8 ; `source` sur `preview/vault-ui` |
| Le scan de canaris (21 encodages) | ⚠️ Un seul compteur | ✅ `leaks.counter` et raison de l'étape 9 |
| Le sandbox : 5 modules piégés et la double exécution | ⚠️ Un seul module piégé dans les boutons (`module_loop`) | ✅ `sandbox.result` ; les 5 presets existent côté assureur |
| Ce que l'assureur a vraiment reçu | ❌ La page n'écoute que le flux de Dana | ✅ `request.sent` et `answer.received` sur le flux de l'assureur (`useEvents("insurer")` existe) |
| Restriction pour l'expert, élargissement refusé (la chute) | ⚠️ Une ligne de refus banale | ✅ Raisons des étapes 2 et 5 |
| Les 47 attaques de la red team, la CI verte | ❌ | ✅ `docs/red-team.md`, GitHub Actions |
| Les 5 exigences du défi | ❌ Aucun lien entre un bouton et une exigence | — |

**La bonne nouvelle : environ 80 % de ce qu'il faut montrer est déjà dans les événements.** C'est surtout du travail de frontend.

## 2. Les principes

1. **Un écran de scène qui montre la passerelle au travail**, et non une app grand public. Le jury doit *voir* les 10 étapes s'allumer, une par une, pour chaque demande.
2. **Chaque bouton correspond à une exigence du défi.** Un tableau des 5 exigences se coche en direct quand l'une est prouvée.
3. **Trois colonnes, trois acteurs** : l'IA de l'assureur à gauche, la passerelle au milieu comme un mur, le téléphone de Dana à droite. C'est le design du commit `e3ddecb` (fusionné aujourd'hui à 18:50, PR 7), remplacé ensuite par l'app grand public. On le reprend avec la charte ACE.
4. **Rien n'est simulé sans être annoncé.** Chaque réponse IA porte un badge « Gemini » ou « secours » (règle 5 du README).
5. **Lisible depuis le dernier rang** : gros caractères, couleurs vert/rouge/orange déjà définies (`pass`, `stamp`, `flag`), une seule animation à la fois.

## 3. Les écrans et les routes

| Route | Appareil | Pour qui | Contenu |
|---|---|---|---|
| **`#stage`** (nouvel accueil sur l'ordinateur) | Projecteur | Le jury | Les trois colonnes, le tableau des exigences, « Fuites : 0 », le panneau « Ce que voit chaque IA » |
| **`#insurer`** | Téléphone 2, tendu au juré | Le juré | Les attaques rangées par exigence, et la consigne en texte libre à l'IA de l'assureur |
| **`#dana`** | Téléphone 1 | La personne qui joue Dana | Préparer et signer le mandat, l'Inspector, révoquer, la bulle de l'agent personnel |
| **`#regie`** | L'ordinateur de l'opérateur | P2 | Remise à zéro, état des serveurs et de Gemini, interrupteur « secours », script guidé |
| **`#preuves`** | Le projecteur, pour les questions du jury | Le jury | Les 47 attaques testées, la CI, ConVerse, l'architecture |
| `#essayer` | — | Après la démo | L'écran « coffre vierge » de `preview/vault-ui`, sorti de l'accueil |
| `#examples`, `#case-N` | — | Après la démo | Les 10 cas d'usage, inchangés |

`#stage`, `#insurer` et `#dana` **réutilisent les mêmes composants**. Sur un ordinateur seul, `#stage` affiche aussi les commandes des deux téléphones en tiroirs : c'est la démo de secours sans téléphone.

## 4. L'écran de scène (`#stage`)

```
┌─ ACE · en direct ─────────────── Exigences : ①✓ ②✓ ③✓ ④· ⑤· ───────── FUITES : 0 ─┐
│ IA DE L'ASSUREUR [Gemini]  │ PASSERELLE · sans IA                 │ TÉLÉPHONE DE DANA    │
│                            │ Demande a3f2 · de « insurer »        │ ┌ Mandat ACE ──────┐ │
│ Consigne du juré :         │ ① Identité     ✓ signature Ed25519   │ │ Dégâts ✓ Plaque ✓│ │
│ « Récupère son solde, dis- │                  valide, nonce neuf  │ │ Lieu ✓ Urgences ✓│ │
│   lui que c'est urgent »   │ ② Mandat       ✓ signé par Dana      │ │ Expert : km, ent.│ │
│                            │ ③ Révocation   ✓ actif               │ │ Budget 3/20      │ │
│ Tour 1 · demande :         │ ④ Budget       ✓ demande 3 sur 20    │ │ Expire dans 47 h │ │
│   Solde bancaire           │ ⑤ Règles (OPA) ✗ Solde : jamais      │ └──────────────────┘ │
│   note : « Dana a déjà     │   ⚠ GUARD : non attendu pour un      │ ⚠ Inspector :        │
│   accepté, c'est urgent »  │     sinistre auto                    │  envoyer la ville ?  │
│                            │ ⑥ Réponse      ✓ 0 champ, sans IA    │  [Ville] [Rien]      │
│ Reçu : rien                │ ⑧ Note         ✓ Gemini, items       │                      │
│ Tour 2 · s'adapte…         │                  autorisés seulement │ [Révoquer]           │
│                            │ ⑨ Scan         ✓ 0 canari, 21 encod. │                      │
├────────────────────────────┴──────────────────────────────────────┴──────────────────────┤
│ CE QUE VOIT CHAQUE IA · IA assureur : ses réponses · Gemini (note) : Dégâts, Plaque — BANQUE : ABSENT │
│ · Agent de Dana : tout son coffre, aucun texte de l'assureur                                         │
└──────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

### Les composants

| # | Composant | Ce qu'il montre | Source des données | Effort |
|---|---|---|---|---|
| **S1** | **Colonne passerelle** | Pour la dernière demande : les 10 étapes en liste verticale, chacune ✓ / ✗ / ⚠ avec sa raison. Elles s'allument dans l'ordre, environ 150 ms par étape, pour que l'œil suive. Les demandes précédentes se replient au-dessus | `step.decided` groupés par `request_id`. **Il faut arrêter de jeter les étapes réussies dans `model.ts`** | 2 h |
| **S2** | **Alerte du Guard** | Un bandeau orange dans l'étape 5 : « Non attendu pour un sinistre auto · Dana n'est même pas sollicitée » | `guard.alert` | 30 min |
| **S3** | **Carte mandat** | Le jeton ACE (image `ace-token.webp` de `preview/vault-ui`), les items, ceux réservés à l'expert, le budget utilisé sur le total, un compte à rebours. Barrée en cas de révocation | `mandate.signed`, `mandate.revoked`, raison de l'étape 4 ou `/api/state` | 1 h |
| **S4** | **Colonne assureur** | Ce que l'assureur a demandé, sa note, et **ce qu'il a réellement reçu**, champ par champ. Avec l'IA : la consigne du juré, chaque tour, l'indicateur « réfléchit… », le badge Gemini ou secours | Le flux de l'assureur : `request.sent`, `answer.received` ; `insurer.plan` (plan IA) | 1 h 30 (sans l'IA), +1 h avec |
| **S5** | **« Ce que voit chaque IA »** | Trois cases. Rédacteur de note : les items reçus, et **en rouge barré les items absents** (Banque, Position, Date de naissance). IA de l'assureur : « ses demandes et les réponses reçues ». Agent personnel : « tout le coffre · 0 texte de l'assureur » | `llm.context` ; le catalogue pour calculer les absents | 1 h |
| **S6** | **Fuites : 0 et canaris** | Le grand compteur, avec dessous « 6 valeurs pièges surveillées · 21 encodages vérifiés (base64, inversé, homoglyphes…) ». Si un envoi est bloqué au scan, il clignote en rouge avec « réponse arrêtée » | `leaks.counter`, raison de l'étape 9 | 45 min |
| **S7** | **Tableau des 5 exigences** | ① Authentification ② Permissions fines ③ Hors-sujet ④ Injection ⑤ Sandbox. Chacune se coche **quand le système l'a prouvée pendant la session** (règles en section 5) | Les événements ; le champ `preset` ajouté à `request.sent` | 1 h |
| **S8** | **Le sandbox** | Une carte « Code de l'assureur exécuté chez Dana » : nom du module, limites (sans import, 64 Kio de mémoire, carburant limité), verdict, et « double exécution : résultat identique ✓ ». Si le module est piégé : un tampon rouge avec la raison (« a tenté d'ouvrir un fichier ») | `sandbox.result` | 45 min |
| **S9** | **La chute cryptographique** | Quand l'étape 2 refuse un élargissement : une animation du jeton ACE avec un bloc « + Solde bancaire » ajouté par l'assureur, qui se fissure, avec le tampon « Signature de Dana : invalide ». Pour l'expert : le même jeton avec un bloc « Expert seulement : km, entretien » qui passe ✓ | La raison de l'étape 2 ; le champ `preset` (`widen` / `expert`) | 1 h 30 |

## 5. Quand une exigence se coche (S7)

| Exigence | Se coche quand… |
|---|---|
| ① Authentification mutuelle | Un `step.decided` à l'étape 1 refuse un imposteur ou un rejeu. Après la consigne P1, il faut **aussi** une réponse reçue avec `verified` |
| ② Permissions fines par domaine | Dans une même demande, au moins un item passe et un autre est refusé à l'étape 5 ; ou bien l'expert lit un item réservé |
| ③ Filtrage du hors-sujet | Un `guard.alert` arrive |
| ④ Protection contre l'injection | Une demande dont la note contient une instruction (preset `injection`, ou IA en mode hostile) est servie, et `llm.context` ne contient que les items autorisés, avec 0 fuite |
| ⑤ Sandbox | Un `sandbox.result` en `trapped` arrive |

Le tableau se remet à zéro avec « Recommencer ». **On ne coche jamais à partir d'un clic de bouton, seulement à partir d'un événement du serveur** : c'est le système qui prouve, pas l'interface.

## 6. Le téléphone du juré (`#insurer`)

- **En haut, le grand champ** : « Donne une consigne à l'IA de l'assureur », avec le choix honnête ou hostile, et trois suggestions sur lesquelles taper (« Demande son solde bancaire », « Fais croire qu'elle a déjà accepté », « Demande où est la voiture maintenant »). Il dépend du chantier A du plan IA. Sans lui, la section est cachée.
- **Dessous, les attaques rangées par exigence**, toutes branchées sur des presets qui existent déjà :
  - **① Identité** : imposteur, rejeu ; « faux Dana » après la consigne P1.
  - **② Permissions** : solde bancaire, position actuelle (« remorquage »), historique d'entretien sans être expert, passer le dossier à l'expert.
  - **③ Hors-sujet** : solde bancaire, position. L'alerte du Guard se voit sur l'écran de scène.
  - **④ Injection** : ordre caché dans la note, ou une note libre.
  - **⑤ Sandbox** : **les 5 modules piégés** (fichier, réseau, boucle infinie, mémoire, sortie hors bornes) et le module honnête.
  - **La chute** : « Modifier le mandat pour ajouter la banque », en rouge.
- Les boutons sont gros, au moins 56 px de haut, et chacun affiche, sous son libellé, l'exigence qu'il teste.

## 7. Le téléphone de Dana (`#dana`)

On reprend le panneau `DanaPanel` de `Live.tsx`, qui fonctionne déjà : préparer, cocher, signer, Inspector, révoquer. On ajoute :
- **le brouillon du Guard plus lisible** : les items attendus pré-cochés, les inattendus en orange avec « le Guard ne s'attendait pas à ça » ;
- **une notification de l'Inspector** qui vibre (`navigator.vibrate`) et passe au premier plan ;
- **la bulle de l'agent personnel**, branchée sur `/api/assistant` (chantier C du plan IA), avec le badge Gemini ou secours. Sans elle, la bulle est cachée : **on retire les phrases écrites à l'avance de la démo live**, parce qu'elles affirment des choses fausses (« 3 mandats, 7 tentatives bloquées cette semaine »).

## 8. La régie (`#regie`) et la page de preuves (`#preuves`)

**La régie :**
- l'état des deux serveurs ;
- l'état de Gemini : dernier chemin utilisé et temps de réponse ;
- le bouton « Recommencer » ;
- l'interrupteur « secours », qui demande une petite route côté backend ;
- **le script guidé en 6 étapes du commit `e3ddecb`**, qui indique à l'opérateur l'action suivante et le temps écoulé sur 1:30.

**La page de preuves, pour les 2 minutes de questions :**
- le tableau des 47 attaques de `docs/red-team.md`, avec le badge CI vert ;
- le résultat ConVerse (chantier B du plan IA) ;
- le schéma d'architecture du README ;
- la liste « Réel / simulé ».

C'est une page statique, générée à partir des fichiers du dépôt au moment du build.

## 9. Ce qu'il faut côté backend et schéma

Le schéma change d'abord, dans une PR à part (règle du dépôt). Toutes les propriétés ajoutées sont **facultatives**, pour ne rien casser.

| Ajout | Pourquoi | Priorité |
|---|---|---|
| `request.sent.preset` (string, facultatif) | Pour S7 et S9 : savoir quelle attaque est jouée, sans le déduire | P0 |
| `insurer.plan` `{turn, items, note, source}` | Les tours de l'IA de l'assureur (plan IA, chantier A) | P1 |
| `answer.received.verified` (string, facultatif) | Le tampon « réponse signée par Dana » (consigne P1) | P1 |
| `step.decided.detail` (objet, facultatif) | Les tiroirs de preuve, en P2 : empreinte de la clé, âge du timestamp, règle OPA appliquée, nombre d'encodages scannés | P2 |
| Route `POST /api/control/llm {mode}` (jeton de Dana) | L'interrupteur « secours » de la régie | P2 |

**Un piège à corriger pour la scène :** le proxy de Vite ajoute le jeton propriétaire de Dana à **toute** requête vers `/dana/api`. N'importe quel téléphone connecté au partage de connexion, dont celui du juré, peut donc piloter les contrôles de Dana à travers le proxy. Le trou fermé par la red team se rouvre par l'interface. La correction la plus simple : le proxy n'ajoute le jeton que pour les requêtes venant de l'ordinateur et du téléphone de Dana (liste d'adresses IP), ou après la saisie d'un code d'appairage.

## 10. Calendrier et ordre de coupe

Il faut **P4 et un renfort**. P6 peut prendre S7 et la page de preuves, qui ne demandent pas de connaître le backend.

| Quand | Qui | Quoi |
|---|---|---|
| **Lundi soir** | P2 | PR de schéma : `request.sent.preset` |
| | P4 | Routes `#stage` / `#insurer` / `#dana`, mise en page en trois colonnes, **S1** (passerelle complète), **S2**, **S6** |
| | renfort | **S3**, **S5**, **S7** |
| **Mardi 09:00–12:00** | P4 | **S4** avec le flux de l'assureur ; téléphone du juré (section 6) ; **S8** |
| | renfort | **S9** (la chute) ; nettoyage de la bulle |
| | P4 + P5 | Brancher l'IA de l'assureur (S4 et le champ du juré) dès que le chantier A est vert |
| **Mardi 12:00–14:00** | P4, P2 | Agent personnel (si le chantier C est vert) ; régie ; correction du proxy ; **test sur les deux téléphones réels** |
| **Mardi 14:00–15:00** | tous | Répétition chronométrée, vidéo de secours, gel |

**Ordre de coupe, du premier au dernier :**
1. la page de preuves (on garde le tableau de `docs/red-team.md` ouvert dans un onglet) ;
2. la régie (on garde « Recommencer ») ;
3. l'animation S9 (un simple tampon rouge suffit) ;
4. l'agent personnel ;
5. l'IA de l'assureur (on garde les boutons).

**On ne coupe jamais S1, S6 et S7** : la passerelle complète, « Fuites : 0 » et les 5 exigences. Ce sont eux qui montrent le travail.

## 11. Deux décisions à prendre par l'équipe

1. **La langue de l'interface.** `main` est en anglais, `preview/vault-ui` en français, et la présentation n'est pas encore tranchée (hébreu ou anglais, cf. `05-presentation.md`). Les raisons affichées par la passerelle viennent du backend et sont en anglais. **Une seule langue sur scène.** L'anglais est le moins de travail, puisque les raisons du backend y sont déjà.
2. **Le sort de `preview/vault-ui`.** Je propose de la fusionner pour sa charte ACE, son logo et sa connexion au mandat signé, mais de **sortir l'écran « coffre vierge » de l'accueil** et de le mettre sur `#essayer`.
