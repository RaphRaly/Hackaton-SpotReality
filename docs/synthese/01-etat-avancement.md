# 1. Où on en est : tout ce qui a été fait depuis le choix de l'architecture

> État du dépôt `RaphRaly/Hackaton-SpotReality` le lundi 7/12/2026 au soir. Heures en heure d'Israël.
> Source : l'historique GitHub, le README, `docs/red-team.md` et `docs/05-presentation.md`.

**L'architecture finale a été adoptée aujourd'hui (lundi 7/12) à 18:11.** Depuis, **10 pull requests** ont été fusionnées sur `main`, et la CI de `main` passe.

## Étape par étape

**0. Le choix de l'architecture (PR 4, 18:11)**
Votée par l'équipe entre 16:54 et 17:32. Le principe : le Guard et l'Inspector ajoutent une couche d'IA, mais ils restent à l'intérieur du cadre de la passerelle. L'IA détecte et propose ; une passerelle sans LLM fait appliquer le mandat signé, et c'est la seule sortie. Le README, le catalogue, le glossaire et `docs/team/` (en hébreu) ont été mis à jour.

**1. Le squelette (PR 5, 18:20)**
- Le backend FastAPI : le côté de Dana sur le port 8001 (la passerelle en 10 étapes, un brouillon du Guard, les propositions de l'Inspector, le scan de fuites) et le côté de l'assureur sur le port 8002 (les attaques préparées).
- Le contrat d'événements figé (`docs/events.schema.json`).
- Une première politique OPA, le frontend React relié en SSE, le Makefile et la CI GitHub Actions.
- Les parties risquées étaient encore simulées dans `ports.py`.

**2. Les écrans (PR 6 et 7, 18:28 à 18:50)**
- Correction des routes : `/dana` et `/insurer` renvoyaient l'erreur 404 du backend.
- Une page de démo unique : l'assureur à gauche, la passerelle au milieu comme un mur, le téléphone de Dana à droite, avec un script guidé en 6 étapes.

**3. Le vrai moteur, à la place des simulations (PR 8, fusionnée à 19:48)**
Plusieurs branches ont été intégrées en parallèle :
- **OPA** décide l'étape 5 pour de vrai, avec une raison en clair pour chaque item. Si OPA est absent, lent ou plante, tout est refusé (*fail closed*).
- **Le mandat est un vrai jeton Biscuit** signé en Ed25519 (test de risque S1 : go). L'élargissement du mandat est refusé par cryptographie, la révocation fonctionne, et l'assureur peut restreindre le mandat pour l'expert (שמאי).
- **L'identité** : les Agent Cards et les requêtes sont signées en Ed25519, avec un nonce et une fenêtre de 60 s. L'imposteur et le rejeu sont vraiment refusés. Le test A2A (S4) conclut à un no-go pour recâbler l'échange sur `a2a-sdk` ; on reste « compatible A2A ».
- **Le sandbox wasmtime** : un module de tarification honnête et 4 modules piégés (fichier, réseau, boucle infinie, mémoire), plus une sortie hors bornes. Tous échouent avec leur raison.
- **Gemini** écrit la note et les explications de l'Inspector, avec une réponse scriptée de secours au moindre doute. Le modèle choisi est `gemini-3.5-flash`, avec un timeout de 6 s et un préchauffage au démarrage.
- **La red team** : 47 attaques écrites comme tests, et beaucoup de trous fermés : budget d'agrégation, double exécution du module, schéma strict, liaison au destinataire, scan de fuites durci contre base64, rot13, homoglyphes, etc.
- Le dernier trou ouvert a été fermé : les contrôles de Dana (`/api/*`) exigent maintenant son jeton propriétaire.

**4. La nouvelle app web (commit `acc6413`, puis PR 9 à 19:48)**
- Le frontend a été remplacé par l'app « Gateway » : un accueil avec des scénarios jouables, des conversations, des contacts, un profil et une bulle « My AI ».
- Puis un restyle façon formulaire administratif officiel, avec les décisions affichées comme des tampons.

**5. L'app branchée sur le vrai backend (PR 10, 19:54)**
La page `#live` joue l'échange réel sur les serveurs : Dana signe, répond à l'Inspector et révoque ; le jury déclenche les attaques.

**6. Les dix cas d'usage de l'équipe (PR 11, 20:09)**
Ils remplacent les 4 scénarios sur l'accueil. Chaque cas présente le déroulé sans et avec nous, ce qui est construit aujourd'hui, et une tentative en live.

## Ce qui n'est pas encore sur `main`

- **La branche `preview/vault-ui` contient 2 commits non fusionnés, et aucune PR n'est ouverte** (20:33 et 21:05) :
  - les nouvelles requêtes sont branchées sur la passerelle signée, avec un reçu côté assureur ;
  - un assistant « coffre vierge » avec un consentement à usage unique, et le jeton ACE (modèle Blender).
- La branche `frontend-attempt` est périmée : son contenu est déjà dans `main` (commit `acc6413`). On peut la supprimer.
- La branche `design/bureaucratic-restyle` est déjà fusionnée.

## Ce qu'il reste à faire

**Côté technique**
- Toutes les tranches de la feuille de route sont construites. Le statut en tête du README (« skeleton in progress ») est périmé.
- Des trous restent ouverts, et c'est assumé (`docs/red-team.md`) : les fuites sémantiques (une paraphrase d'un montant, par exemple), les canaux temporels, et deux problèmes de concurrence mineurs.
- Un ajout au schéma d'événements serait utile : un verdict `withheld` pour le sandbox et l'affichage du budget d'agrégation.

**Côté présentation** (`docs/05-presentation.md` §6)
- ~~le nom et le logo~~ : **le logo existe, c'est ACE.** Le jeton ACE (modèle `design/blender/ace-token.blend`, image `frontend/src/assets/ace-token.webp`) n'est encore que sur `preview/vault-ui`. Reste à confirmer si le projet s'appelle aussi ACE.
- une dizaine d'interviews d'utilisateurs ;
- un titre de presse vérifié pour le slide 2 ;
- la langue, hébreu ou anglais ;
- qui présente, qui manipule la démo, et qui répond à chacune des 6 questions du jury ;
- la vidéo de secours de 60 s.

**Prochaines échéances**

| Quand | Quoi |
|---|---|
| Lundi 7/12, 22:00 | Rapport d'avancement sur Syllabus |
| Mardi 8/12, 09:00 | Dépôt de la présentation |
| **Mardi 8/12, 15:00** | **Gel des fonctionnalités** |
| **Mardi 8/12, 18:30** | **Demi-finale** |
| Mardi 8/12, 20:00 | Revue de complexité technique |
| **Mercredi 9/12, 10:00** | **Finale** |
