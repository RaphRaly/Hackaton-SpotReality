# SpotReality / ACE : synthèse du lundi 7 décembre 2026 au soir

Ce dossier rassemble l'analyse du dépôt [`RaphRaly/Hackaton-SpotReality`](https://github.com/RaphRaly/Hackaton-SpotReality) faite le lundi 7/12 au soir, et les plans d'action pour le gel des fonctionnalités, **mardi 8/12 à 15:00**.

Tout repose sur une lecture du code de `main` (commit `5537700`) et de la branche `preview/vault-ui` (commit `647fa82`), via l'API GitHub. **Rien n'a été modifié ni poussé dans le dépôt.**

## Les fichiers, dans l'ordre de lecture

| Fichier | Contenu | Pour qui |
|---|---|---|
| [01-etat-avancement.md](01-etat-avancement.md) | Tout ce qui a été fait depuis le choix de l'architecture (18:11), PR par PR, ce qui n'est pas encore sur `main`, ce qui reste, et les échéances | Toute l'équipe |
| [02-analyse-code-vs-defi.md](02-analyse-code-vs-defi.md) | Le chemin d'une demande dans le code et la raison de chaque partie, le verdict sur les 5 exigences du défi, ce qui est simulé, et ce que fait vraiment la clé Gemini | Toute l'équipe, et la préparation des questions du jury |
| [03-consigne-p1-authentification-mutuelle.md](03-consigne-p1-authentification-mutuelle.md) | La consigne technique pour rendre l'authentification vraiment mutuelle : Dana signe ses réponses, l'assureur les vérifie. Avec les tests à écrire | P1 · Protocole (à coller dans une issue GitHub) |
| [04-recherche-agents-ia.md](04-recherche-agents-ia.md) | Qui a déjà mis une vraie IA de chaque côté (ConVerse, pare-feux d'Abdelnabi, FLOWSEAL…), ce qui nous distingue, et les sources | P5, P6 (pitch) |
| [05-plan-integration-agents-ia.md](05-plan-integration-agents-ia.md) | Le plan pour avoir trois vraies IA Gemini dans la démo, sans qu'aucune ne décide de ce qui sort : l'IA de l'assureur, le rejeu ConVerse, l'agent personnel de Dana | P5, P3, P2 |
| [06-plan-integration-ui.md](06-plan-integration-ui.md) | Le plan pour que l'écran montre tout le travail : écran de scène en 3 colonnes, les 10 étapes, le tableau des 5 exigences, les téléphones, la régie | P4, P2, et un renfort |

## Les 5 points à retenir

1. **Le moteur est réel et solide.** Signatures Ed25519, mandat Biscuit, règles OPA, sandbox Wasm, scan de fuites et 47 attaques testées : tout est sur `main`, et la CI passe.
2. **Une exigence du défi n'est couverte qu'à moitié : l'authentification mutuelle.** Dana vérifie l'assureur, mais l'assureur ne vérifie pas Dana. → fichier 03.
3. **Aucun des deux « agents » n'est une IA aujourd'hui.** La clé Gemini ne sert qu'au rédacteur de note et aux explications de l'Inspector. Dans la recherche, la norme est d'avoir une IA de chaque côté. → fichiers 04 et 05.
4. **L'écran cache presque tout le travail.** Environ 80 % de ce qu'il faut montrer est déjà dans les événements du backend : c'est surtout du travail de frontend. → fichier 06.
5. **Le logo est ACE.** Le jeton ACE n'est encore que sur la branche `preview/vault-ui`.

## Les priorités jusqu'au gel de mardi 15:00

| Priorité | Quoi | Fichier |
|---|---|---|
| 1 | Authentification mutuelle | 03 |
| 2 | Écran de scène : les 10 étapes, « Fuites : 0 », le tableau des 5 exigences | 06 |
| 3 | IA de l'assureur (Gemini), avec les boutons en secours | 05, chantier A |
| 4 | Corriger le README et les réponses du jury (« A2A réel » → « compatible A2A », le « détecteur d'injection » qui n'existe pas) | 02 |
| 5 | Rejeu ConVerse pour le chiffre du pitch, puis l'agent personnel de Dana | 05, chantiers B et C |
| — | **Répétition sur l'ordinateur de scène, avec la vraie clé Gemini, mardi à 14:00** | 05 §5, 06 §10 |

## Décisions que l'équipe doit encore prendre

- **La langue** de la présentation et de l'interface : hébreu, anglais ou français. L'interface sur `main` est en anglais ; `preview/vault-ui` est en français.
- **Le sort de `preview/vault-ui`** : la fusionner (charte et jeton ACE), mais sortir l'écran « coffre vierge » de l'accueil.
- **Le nom du projet** : s'appelle-t-il aussi ACE ?
- **Qui présente, qui manipule la démo, et qui répond** à chacune des 6 questions du jury.

## À savoir

- **Les heures sont en heure d'Israël.**
- **Les fichiers 03, 05 et 06 sont des plans.** Rien n'y est encore codé.
- **Les estimations de temps sont indicatives.** Le temps de réponse de Gemini sur le partage de connexion du téléphone, et le quota du palier gratuit, restent à mesurer.
- **Ne jamais committer `backend/.env`**, qui contient la clé Gemini.
