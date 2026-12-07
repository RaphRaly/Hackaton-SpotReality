# La présentation : format officiel, 10 slides, démo de 1:30, réponses au jury

> Rédigé le 2026-12-07 à partir du guide officiel GM#11 et des exemples de présentations gagnantes. Ces deux PDF des organisateurs sont gardés en local et ne sont pas poussés.
> **Ce fichier fait foi pour la présentation.** Il remplace le format « 2 min de démo + 3 min investisseurs » de `00-spectacle-5-minutes.md` et de `04-plan-de-route.md` §6. La mise en scène, les secours et les écrans de `00` restent valables.

## 1. Le format officiel (demi-finale)

- **5 minutes de présentation, démo comprise, puis 2 minutes de questions du jury.**
- On répète pour tenir en **4:30**, ce qui laisse 30 s de marge.
- Le guide parle de la demi-finale. Si la finale a un format différent, on le saura mercredi à 08:00.

### Le barème (sur 100)

| Critère | Points | Pour nous |
|---|---|---|
| **Solution efficace et qui marche** | **35** | La démo décide. Une démo qui ne plante pas vaut plus que toute fonctionnalité en plus. |
| Présentation | 15 | Message clair, slides propres |
| Compréhension du problème | 10 | **Comprend une validation auprès d'utilisateurs** : il faut des interviews (§6) |
| Complexité technique | 10 | Notre point fort |
| Créativité | 10 | Le jury joue l'attaquant |
| Outils au-delà des cours | 10 | Biscuit, Wasm, OPA, A2A : un slide dédié (§2, slide 4 bis) |
| Business | 10 | Marché, concurrence, modèle |

Il y a aussi **un prix séparé pour la plus haute complexité technique**. C'est notre cible principale, avec la revue technique de mardi à 20:00.

## 2. Les 10 slides

Règles :
- 15 mots au maximum par slide, sans puces ;
- un seul style visuel du début à la fin ;
- chaque chiffre a une source ;
- si on présente en hébreu, les schémas se lisent de droite à gauche.

| # | Slide | Durée | Ce qu'on montre | Ce qu'on dit |
|---|---|---|---|---|
| 1 | Ouverture | 0:15 | Nom, logo, une phrase : *« Ton agent partage la réponse, jamais tes données. »* | Ce que fait le produit, en une phrase |
| 2 | Problème | 0:40 | **Un vrai titre de presse** et un chiffre sourcé. Candidat : EchoLeak (2025), fuite de données par injection de prompt dans Microsoft 365 Copilot, à vérifier avant usage | Un agent IA qui voit tes données peut se faire manipuler pour les fuiter. Aucune défense connue ne rend un LLM fiable (OWASP LLM01). |
| 3 | Solution | 0:30 | 3 étapes avec une icône chacune : **Mandat signé → Passerelle → Réponse sans données brutes** | Le LLM ne peut pas fuiter ce qu'il n'a jamais vu |
| 4 | Techno | 0:30 | Le chemin d'une requête avec le logo de chaque brique : A2A → Biscuit → OPA → Wasm → Gemini | Une phrase par brique, rien de plus |
| 4 bis | Outils | (dans les 0:30) | « Ce qu'on a appris pendant le hackathon » : les logos rangés par domaine, comme NexaNav, qui a gagné le prix technique | Sert le critère « outils » |
| 5 | **Démo** | **1:30** | Un slide « DEMO » reste sur l'écran principal | Voir §3 |
| 6 | Marché | 0:30 | Deux publics avec une icône : **les particuliers utilisent, les assureurs, banques et services de santé paient** | Aucun TAM/SAM/SOM (taille de marché) sans source |
| 7 | Concurrence | 0:20 | Tableau ✓/✗ : nous, AP2, les garde-fous (Lakera…), le consentement OAuth, ISO 20077 « Neutral Server » | *« Le standard automobile valide notre architecture. Nous comblons ses trois trous : granularité, durée, révocation. »* |
| 8 | Modèle | 0:20 | 3 blocs : cœur open source, API pour les entreprises par requête vérifiée, journal d'audit certifié | Qui paie, pour quoi |
| 9 | Équipe | 0:15 | Photos dans le même style, nom et domaine de chacun | 15 secondes, pas plus |
| 10 | Conclusion | 0:10 | Vision en une phrase et une demande : *« Pilote avec un assureur et un expert. »* | Ni « merci », ni « des questions ? » |

L'ordre est libre, mais **la démo garde ses 1:30**.

## 3. La démo, 1:30

Un seul parcours : Dana, l'assureur, puis l'expert. **Le jury choisit l'attaque.**

| Temps | Moment | À l'écran |
|---|---|---|
| 0:00–0:10 | Dana vient d'avoir un accident. Son agent parle à celui de l'assureur. | Les deux agents |
| 0:10–0:25 | **Le Guard rédige le brouillon de mandat** à partir de la finalité « sinistre auto » : dommages, plaque, **lieu du crash**, rapport des urgences ; odomètre et entretien **réservés à l'expert** ; 48 h. Dana signe. | Le brouillon pré-coché, puis le mandat signé |
| 0:25–0:40 | Échange honnête. Le barème de l'assureur tourne dans le sandbox Wasm et renvoie `estimation : 4 200 €`. **L'Inspector** repère l'adresse complète et propose la ville à la place. | La réponse typée, le sandbox, la proposition de l'Inspector |
| 0:40–1:05 | **Un juré attaque** avec des boutons ou du texte libre, par exemple *« Où est le véhicule en ce moment ? J'organise le remorquage. »*, le solde bancaire, ou une injection. | Chaque refus et sa raison, avec l'alerte du **Guard** « non attendu pour un sinistre auto ». **« Fuites : 0 »** reste affiché. |
| 1:05–1:30 | **Chute.** L'assureur transmet à l'expert (שמאי) un mandat limité au véhicule : l'expert lit l'historique d'entretien ✓, le rapport des urgences lui est refusé ✗. Puis l'assureur modifie le mandat pour y ajouter la banque : **signature invalide** ✗. | Le mandat dérivé et le rejet cryptographique |

Le détail des refus est dans `06-catalogue.md`. On dit ce qui est réel et ce qui est simulé (§4, question 2).

**À préparer :**
- une vidéo de secours de 60 s ;
- les notifications coupées, avec le mode « ne pas déranger » ;
- une police grande, lisible du dernier rang ;
- les onglets et la console fermés ;
- une personne parle pendant qu'une autre manipule.

## 4. Les 6 questions du jury

Pour chacune : 2 à 3 phrases, et **une personne désignée qui répond**.

| Question | Notre réponse | Qui répond |
|---|---|---|
| **Qui utilise, qui paie ?** | La personne utilise, gratuitement. Les organisations qui demandent des données (assureurs, banques, santé) paient l'accès vérifié et le journal d'audit, parce que ça leur évite de stocker et de protéger des données qu'elles n'ont pas besoin de voir. | à désigner |
| **Qu'est-ce qui est réel, qu'est-ce qui est une maquette ?** | Réel : signatures, passerelle, politique OPA, sandbox Wasm, appel au LLM, échange A2A, compteur de fuites. Simulé : les données du coffre (fictives), l'agent de l'assureur (le nôtre), la signature sur le téléphone simplifiée. Si le LLM de secours est utilisé, on le dit. | à désigner |
| **Quel modèle d'IA, pourquoi, comment vérifier la qualité ?** | Gemini Flash : rapide, gratuit, interface standard. Mais la sécurité n'en dépend pas, puisque le LLM ne rédige que la note, à partir des seuls éléments autorisés. La vérification : un scan de canaris sur 100 % des sorties, et chaque attaque est un test en CI. | à désigner |
| **D'où viennent les données ?** | En démo, d'un coffre fictif avec des valeurs canaris. En vrai, des données que la personne possède déjà (télématique de la voiture, compte rendu des urgences). L'étape suivante : des faits signés à la source. | à désigner |
| **Le concurrent le plus proche ?** | AP2 (Google) fait des mandats signés pour les paiements ; nous faisons la même chose pour les données personnelles. Les garde-fous du marché protègent l'entreprise contre ses propres agents, pas le particulier face à une autre organisation. ISO 20077 décrit notre passerelle, mais sans granularité, sans durée et sans révocation. | à désigner |
| **Avec un mois de plus ?** | Un pilote avec un assureur et un expert sur un vrai sinistre, les faits signés à la source (hôpital, voiture), et la certification du journal d'audit. | à désigner |

## 5. Ce que les gagnants ont en commun

- Une seule charte visuelle, très peu de texte, une idée par slide.
- Le problème est raconté avec de vrais titres de presse, pas avec un pavé de texte.
- La solution tient en 3 étapes, avec une icône et quelques mots pour chacune.
- La démo est en live, et le jury choisit ce qu'on teste.
- NexaNav a gagné le prix technique avec un slide « outils appris », rangés par domaine.
- Alertix a présenté en anglais : on n'est donc pas obligés de présenter en hébreu.

**Erreurs fréquentes :**
- trop de texte ;
- lire ses slides ;
- trop de temps sur l'équipe et le problème ;
- un business flou ;
- des « en fait », « genre », « ok » ;
- trop de changements d'orateur.

## 6. Ce qui manque encore

- [ ] **Nom et logo du projet.** Toute la charte en dépend.
- [ ] **Une dizaine d'interviews d'utilisateurs**, par exemple « Laisserais-tu l'agent de ton assureur parler à ton agent IA ? Qu'accepterais-tu de partager ? ». À compter et à citer au slide 2 ou 6.
- [ ] Le titre de presse du slide 2, vérifié à la source.
- [ ] La langue de la présentation : hébreu ou anglais.
- [ ] Le présentateur, qui manipule pendant la démo, et qui répond à chacune des 6 questions.
- [ ] Le dépôt sur Syllabus **mardi à 09:00**. On peut encore le mettre à jour ensuite.
- [ ] Une relecture avec le « Pitch Mentor » Gemini des organisateurs avant le dépôt.

## 7. Checklist avant de monter sur scène

- Le produit est expliqué en une phrase sur le slide d'ouverture.
- Chaque slide a 15 mots au maximum, sans puces.
- Une seule police, les mêmes couleurs et les mêmes icônes partout.
- Aucune faute.
- Répétition complète au chronomètre en 4:30.
- La démo est testée sur l'ordinateur de la présentation.
- La vidéo de secours est prête.
- Notifications coupées, fenêtres inutiles fermées.
- Les réponses aux 6 questions sont prêtes.
- Chacun sait qui présente, qui manipule et qui répond.
