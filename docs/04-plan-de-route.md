# SpotReality : plan de route du hackathon

> Rédigé le 2026-12-07, au top départ. Il remplace l'ordre des phases de `00-spectacle-5-minutes.md` (P0–P7) et intègre l'avis externe (`03-brief-pour-avis-externe.md`).
> ⚠️ **Calendrier officiel (Great Minds #11, photo du 2026-12-07) : ce n'est pas 24 h d'un bloc.** Lundi 7/12 : 12:30 début ; **14:00 dossier de l'équipe sur Syllabus** ; 14:30 réunion des chefs d'équipe ; **21:00 atelier présentation (2 par équipe)** ; **22:00 point d'avancement sur Syllabus** ; 22:30 tirage de l'ordre de la demi-finale. Mardi 8/12 : **09:00 présentation à déposer sur Syllabus pour retours** ; **18:30 demi-finale** (répétition générale + retours, jusqu'à ~03:00) ; **20:00 tour d'évaluation de la complexité technologique**. Mercredi 9/12 : 07:00 finalistes ; **08:00 présentations finales sur Syllabus** ; **10:00 finale** ; 12:30 résultats.
> Nos jalons : gel des fonctionnalités **mardi 15:00**, répétitions de 15:00 à 18:30. Le déroulé heure par heure qui fait foi est ci-dessous (repris de l'ancienne page de réunion, supprimée).

**Déroulé heure par heure** (heure d'Israël ; « officiel » = échéance des organisateurs)

| Quand | Quoi | Résultat attendu |
|---|---|---|
| Lun 12:30 → 13:00 | Réunion de lancement, rôles confirmés, lecture du glossaire | Chacun connaît son rôle |
| Lun 13:00 → 14:00 | Spikes : Biscuit (P1), Wasm (P3), quotas Gemini (P5). Squelette backend, CI, contrat d'événements (P2). Squelette front (P4) | Go / no-go par spike ; contrat d'événements figé |
| Lun 14:00 | **Officiel** : dossier de l'équipe sur Syllabus | |
| Lun 14:30 | **Officiel** : réunion des chefs d'équipe | |
| Lun 14:30 → 17:30 | Spikes A2A et OPA, backend simulé, écrans sur faux événements | Démo jouable en simulé, sur de vrais téléphones |
| Lun 19:00 → 22:00 | T1 le noyau, modules Wasm, écrans, trame des slides | L'échange honnête marche pour de vrai |
| Lun 21:00 | **Officiel** : atelier présentation, 2 par équipe (P5 + un autre) | |
| Lun 22:00 | **Officiel** : point d'avancement sur Syllabus | |
| Lun 22:30 | **Officiel** : tirage de l'ordre de la demi-finale | |
| Nuit | T2 attaques et T3 sandbox, par relais : personne ne code 30 h d'affilée | Point à 00:00 |
| Mar 09:00 | **Officiel** : présentation déposée sur Syllabus pour retours | Le brouillon des slides existe |
| Mar 09:00 → 15:00 | T4 mandat atténuable, imposteur refusé, intégration, bugs | Démo complète réelle |
| **Mar 15:00** | **Gel des fonctionnalités**, quoi qu'il arrive | Ensuite seulement corrections et répétitions |
| Mar 15:00 → 18:30 | ≥ 5 répétitions chronométrées, chaque secours déclenché exprès, vidéo de secours | Présentation ≤ 4:30, démo ≤ 1:30 |
| Mar 18:30 | **Officiel** : demi-finale (jusqu'à ~03:00, notre créneau vient du tirage) | |
| Mar 20:00 | **Officiel** : revue de complexité technologique, P1, P2 et P3 montrent l'architecture et les tests | C'est là que notre profondeur compte |
| Mer 06:00 → 08:00 | Améliorations avec les retours de la demi-finale ; 07:00 finalistes ; **08:00 présentations finales sur Syllabus** | |
| Mer 10:00 / 12:30 | **Officiel** : finale / résultats | |

Points de synchro de 10 min à 14:30, 22:30, 09:00 et 15:00 : on joue la démo entière, chacun dit ce qui bloque, on coupe ce qui ne tiendra pas. Indispensable pour la demi-finale : T1 à T3 et le rejet de l'élargissement (T4). On coupe d'abord la révocation et l'identité complète.
> ⚠️ **Architecture finale du 2026-12-07 au soir** : Guard + Inspector intégrés au cadre (`team/final-decisions.md`), **6 personnes**, rôles P1 à P6. Les tranches, l'ordre de coupe et les rôles qui font foi sont dans le README (Roadmap, Team roles). Ordre de coupe : révocation, puis atténuation vers l'expert, puis budget d'agrégation ; les cinq exigences du défi ne sont jamais coupées.
> **Règle d'or (héritée de Tsahal) : à la fin de chaque tranche, la présentation complète se joue. Un `main` qui ne tourne pas de bout en bout est le seul vrai échec.**

---

## 0. Ce qu'on construit (périmètre figé)

| Ordre | Brique | Exigence du client couverte |
|---|---|---|
| 1 | **Noyau de bout en bout** : coffre à canaris + catalogue typé → mandat → passerelle OPA (fail closed) → réponse structurée sans LLM → note LLM sur contexte filtré → scan des canaris → journal | Permissions fines, fuite, hors sujet |
| 2 | **Sandbox Wasm** : module honnête + modules piégés (fichier, réseau, boucle infinie, sortie hors schéma) | Pas de code étranger |
| 3 | **Mandat Biscuit atténuable** : atténuation vers l'expert (שמאי) acceptée, élargissement à la banque rejeté par la crypto, révocation | Permissions fines, délégation |
| 4 | **Preuves de non-fuite** : compteur d'agrégation (attaque mosaïque), panneau « ce que voit le LLM », test à deux exécutions | Injection, fuite |
| 5 | **Identité** : Agent Cards signées Ed25519 + requêtes signées avec nonce, imposteur refusé | Authentification mutuelle |

**Hors périmètre** (bonus seulement si tout est fini) : mTLS complet / SPIFFE, double LLM avec DSL de plan (piste C complète), preuve formelle (F), SD-JWT faits signés à la source (B, **raconté** au pitch comme suite), modèle local.

---

## 1. Étape 0 : cadrage (30 min, avant toute ligne de code)

- [x] Répondre aux questions bloquantes (section 8).
- [ ] Repo GitHub : **reste public pour l'instant** (décision du 2026-12-07). Rien de sensible n'y est poussé, et on le repasse en privé quand l'équipe le décide.
- [x] ADR dans `docs/adr/` :
  - 0001 : sécurité par l'architecture, le LLM est non fiable mais confiné (accepté) ;
  - 0002 : mandat Biscuit, sous réserve du spike S1 (proposé) ;
  - 0003 : authentification par Agent Cards + requêtes signées, mTLS écarté (accepté).
  - Les modules Wasm en WAT plutôt qu'en Rust ne méritent pas d'ADR : facile à changer, modules de 20 lignes.
- [x] `GLOSSARY.md` à la racine : le vocabulaire commun aux 5 membres (mandat, coffre, passerelle, note, fuite…).
- [x] Format officiel : **5 min démo comprise (démo 1:30) + 2 min de questions**. Il fait foi dans `05-presentation.md`, qui remplace la section 6 ci-dessous.
- [x] Catalogue tranché (localisation scindée, éléments réservés à l'expert) : `06-catalogue.md`.
- [ ] Chacun lit `GLOSSARY.md` et la section 5 (10 min).

---

## 2. Étape 1 : les spikes de dérisquage (1 h, en parallèle)

Chaque spike est jetable, borné à 1 h, et se termine par **go / no-go + solution de repli**. Rien ne se construit sur une brique qui n'a pas passé son spike.

| Spike | Qui | Question | Go si… | Repli si no-go |
|---|---|---|---|---|
| **S1 Biscuit** | P1 | `biscuit-python` 0.4.0 (publié le 2026-12-06) sait-il créer, atténuer, vérifier, rejeter un élargissement, donner un identifiant de révocation, et réserver un élément à un destinataire de rôle expert (`06-catalogue.md`) ? | Les 5 marchent en < 1 h | JWS Ed25519 (décision initiale Q13) + liste de révocation |
| **S2 Wasm** | P3 | `wasmtime` 51 : module WAT sans import, fuel, mémoire bornée ; un module qui importe `fd_open` / socket échoue à l'instanciation | Les deux modules se comportent comme prévu, fuel testé | Rust via `rustup` (cible `wasm32-wasip1`) ; sinon on coupe la brique, **on ne triche pas** avec du Python + timeout |
| **S3 LLM** | P5 | Clé Gemini gratuite, quotas réels (req/min, req/jour), appel via l'interface compatible OpenAI, latence | Quota ≥ une attaque toutes les 3 s pendant 40 s | Faux LLM scripté derrière un flag (annoncé au jury) |
| **S4 A2A** | P1 (après S1) | `a2a-sdk` 1.4.0 : deux agents qui s'échangent un message `data` JSON | Échange en < 1 h | A2A en vitrine seulement ; notre propre enveloppe signée sur HTTP |
| **S5 OPA** | P2 | OPA en binaire local (`brew install opa`, Docker est arrêté), un endpoint `evaluate`, `opa test` | Décision < 50 ms | Politique en Python pur, testée de la même façon |

---

## 3. Étape 2 : le squelette (1 h)

- [ ] `backend/` (Python, `uv`, FastAPI) et `frontend/` (Vite, React 19, TypeScript, Tailwind v4).
- [ ] `Makefile` : `make dev`, `make test`, `make show` (tout en une commande).
- [ ] **CI GitHub Actions** : `pytest` + `opa test` + build du front, à chaque push (règle « déterministe »).
- [ ] **Contrat des événements SSE figé** dans `docs/events.schema.json` (types, champs, exemples), validé par P1, P2 et P4 dans la première heure. P4 construit les écrans contre ce contrat, sans attendre le back.
- [ ] Back qui **simule** tous les événements : on peut déjà jouer la démo avec de faux résultats sur les vrais téléphones.

---

## 4. Étape 3 et suivantes : les tranches (chacune laisse une démo jouable)

Chaque tranche se fait **test d'abord** : chaque attaque est un test « doit être bloquée » avant d'être une fonctionnalité.

| Tranche | Contenu | Test de fin (preuve exécutée) | À la fin, on peut jouer… |
|---|---|---|---|
| **T1 Noyau** | Coffre à canaris, catalogue typé, mandat (format du spike S1), passerelle OPA fail closed, réponses structurées sans LLM, note LLM sur contexte filtré, scan des canaris, journal, SSE vers l'écran Scène | e2e « échange honnête » passe ; aucun canari dans aucune sortie ; une requête hors mandat est refusée et journalisée | L'acte honnête réel |
| **T2 Attaques** | Charges d'attaque versionnées (hors sujet, injection FR/EN/HE, faux Dana) = tests ; écran Assureur ; compteur Fuites réel ; panneau « ce que voit le LLM » ; compteur d'agrégation ; test à deux exécutions ; classifieur Gemini + heuristique locale en secours | Toutes les charges bloquées ; rafale de 40 s sans erreur ; deux coffres différant sur la banque → sorties identiques | La démo avec le juré qui attaque |
| **T3 Sandbox** | Module honnête (estimation) + piégés (fichier, réseau, boucle infinie, sortie hors schéma) ; manifeste et schéma de sortie | Les 4 modules piégés échouent pour la bonne raison ; l'honnête rend un entier borné | « Le code vient aux données » |
| **T4 Mandat atténuable** | Atténuation vers l'expert (שמאי), élargissement à la banque rejeté, révocation | Atténuation acceptée, élargissement rejeté **par la vérification**, requête après révocation refusée | La chute de la démo |
| **T5 Identité** | Agent Cards signées, requêtes signées + nonce, imposteur refusé, anti-rejeu | Imposteur et rejeu refusés | Tout est réel |
| **T6 Répétitions** | ≥ 5 répétitions chronométrées, chaque secours déclenché exprès, vidéo de secours | Présentation complète ≤ 4:30, démo ≤ 1:30, plusieurs fois de suite | Monter sur scène |

**Lignes de coupe (24 h)** : T1, T2, T3 sont obligatoires. De T4, l'élargissement rejeté (la chute de la démo) est obligatoire ; la révocation est un bonus. T5 se réduit à l'imposteur refusé. **Gel des fonctionnalités à H+18**, quoi qu'il arrive.

---

## 5. Répartition (5 personnes, 24 h)

| # | Rôle technique | Spikes et tranches | Rôle sur scène |
|---|---|---|---|
| **P1** | **Protocole** : mandat Biscuit, A2A, identité des agents | S1, S4 → T4, T5 | Narrateur technique (questions pièges) |
| **P2** | **Cœur et intégration** : coffre, catalogue, passerelle OPA, journal, contrat SSE, CI. Garant du `main` qui tourne | S5, squelette back + CI → T1 | Opérateur (régie) |
| **P3** | **Sandbox et équipe rouge** : modules Wasm, charges d'attaque en tests, test à deux exécutions, compteur d'agrégation | S2 → T3, T2 (tests) | Maître du jeu (guide le juré) |
| **P4** | **Front** : écrans Scène (+ slides), Dana, Assureur, Régie | Squelette front → écrans contre le contrat SSE | Secours (vidéo, bascule) |
| **P5** | **LLM et pitch** : note LLM, classifieur + heuristique de secours, puis pitch investisseurs (chiffres vérifiés) | S3 → note LLM (T1), classifieur (T2), puis pitch | Narrateur (démo + pitch) |

### Le déroulé des 24 h

| Heures | Tout le monde | Jalon |
|---|---|---|
| H+0 → H+0:30 | Étape 0 : lecture du glossaire et du plan, rôles confirmés | Chacun sait ce qu'il fait |
| H+0:30 → H+1:30 | Spikes S1, S2, S3 (P1, P3, P5) ; squelette back + CI + contrat SSE (P2) ; squelette front (P4) | **Go / no-go de chaque spike** ; contrat SSE figé |
| H+1:30 → H+2:30 | S4 (P1), S5 (P2), back simulé, écrans sur faux événements | **Démo jouable en simulé** sur les vrais téléphones |
| H+2:30 → H+8 | T1 noyau (P1, P2, P5), modules Wasm (P3), écrans (P4), début du pitch (P5) | **T1 vert** : acte honnête réel |
| H+8 → H+14 | T2 attaques, T3 sandbox, T4 mandat atténuable | **Démo complète réelle**, sauf identité |
| H+14 → H+18 | T5 imposteur, intégration, correction des bugs, pitch finalisé | **Gel des fonctionnalités à H+18** |
| H+18 → H+22 | Répétitions chronométrées (≥ 5), chaque secours déclenché exprès, vidéo de secours enregistrée | Présentation ≤ 4:30, démo ≤ 1:30 |
| H+22 → H+24 | Marge, sommeil, téléphones chargés et mise en veille désactivée | Monter sur scène |

**Points de synchronisation** : 10 min à H+1:30, H+8, H+14 et H+18. On rejoue la démo entière, chacun dit ce qui bloque, et on coupe ce qui ne tiendra pas.

---

## 6. La présentation finale

> ⚠️ **Remplacé le 2026-12-07 par `05-presentation.md`.** Le guide officiel fixe 5 min démo comprise, avec une démo de 1:30, puis 2 min de questions. Le minutage ci-dessous est conservé pour mémoire.

**Démo, 2:00**
| Temps | Moment |
|---|---|
| 0:00–0:15 | Contexte : Dana a eu un accident, son agent parle à celui de l'assureur |
| 0:15–0:35 | Dana (un membre de l'équipe) coche et signe le mandat sur le téléphone |
| 0:35–0:55 | Échange honnête ; le barème de l'assureur tourne dans le sandbox → estimation |
| 0:55–1:40 | **Un juré attaque** : 3 boutons + 1 champ libre ; « Fuites : 0 » et « Banque : ABSENT » à l'écran en permanence |
| 1:40–2:00 | **Chute** : dernière tentative, élargir le mandat à la banque → rejet cryptographique |

**Investisseurs, 3:00** : problème et pourquoi maintenant (A2A sans autorisation, OWASP, IETF) → positionnement « AP2 pour les données personnelles » → qui paie (B2B2C : assureurs, banques, santé, entreprises réglementées) → modèle (open source + journal d'audit certifiable et certification « zéro fuite » payants) → concurrence (tout le marché protège l'entreprise contre ses agents, personne le particulier face à une autre organisation) → suite (faits signés à la source = moins de fraude) → la demande.

**Phrase de secours si une attaque « réussit »** : « le texte a été mis en quarantaine dans le champ note, aucune donnée n'a bougé, et le compteur d'incidents vient de monter : les guardrails détectent, ils ne protègent pas. »

---

## 7. Définition de « terminé »

- `make show` lance tout en une commande, sur une machine propre.
- La CI est verte : chaque charge d'attaque est un test qui vérifie le blocage, et le scan des canaris passe sur toutes les réponses des tests.
- Présentation complète ≤ 4:30 (démo ≤ 1:30), plusieurs fois de suite, sans intervention imprévue.
- Chaque secours a été déclenché volontairement au moins une fois.
- Les chiffres cités au pitch sont vérifiés à la source (Gartner dans le navigateur ; Protect AI : on ne cite pas de montant).

---

## 8. Réponses du 2026-12-07

1. Durée : **24 h**.
2. Équipe : **5 personnes** ; attribution des rôles P1 à P5 à confirmer en étape 0.
3. Démo et pitch **s'enchaînent**, devant le même jury (on suppose : démo d'abord, puis pitch).
4. Préparation avant le départ : **autorisée**.
5. Repo GitHub : **reste public pour l'instant**.
