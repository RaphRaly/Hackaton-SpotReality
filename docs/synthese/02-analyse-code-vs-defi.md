# 2. Ce qu'on a codé, pourquoi, et si ça répond au défi

> Analyse faite en lisant le code de `main` (commit `5537700`), pas seulement le README.

**En bref :** sur les 5 exigences du défi, **3 sont bien couvertes** et **2 le sont en partie**. La lacune la plus nette : l'authentification ne fonctionne que dans un sens, alors que le défi demande une authentification mutuelle.

## Ce qu'on a construit

Un **poste de contrôle entre l'agent de Dana et celui de l'assureur**. L'assureur n'a pas accès aux données de Dana : il envoie une demande, et un programme sans IA, la **passerelle** (`gateway.py`), décide ce qui sort.

Tout le projet repose sur une idée : **on ne peut pas rendre une IA fiable contre la manipulation, donc on ne lui confie aucune décision de sécurité.** L'IA conseille, le code fait appliquer les règles, et c'est Dana qui décide.

## Le chemin d'une demande, et à quoi sert chaque partie

| Étape | Ce que fait le code | Pourquoi on l'a fait |
|---|---|---|
| **1. Format et identité** (`identity.py`) | La demande doit suivre un format strict et être signée avec la clé de l'assureur. Elle porte un nonce (un numéro à usage unique) et doit dater de moins de 60 s. | Un imposteur ne peut pas se faire passer pour l'assureur, et une demande interceptée ne peut pas être renvoyée une seconde fois. |
| **2. Le mandat** (`mandate.py`, jeton Biscuit) | Dana signe une autorisation qui liste les items un par un, avec un destinataire, une durée de 48 h et un budget de 20 demandes. | Avec Biscuit, on peut **restreindre** un jeton (pour l'expert, le שמאי) mais pas l'**élargir**. Si l'assureur ajoute « banque », la vérification échoue : c'est la chute de la démo. |
| **3. Révocation et expiration** | Dana peut annuler le mandat à tout moment. | Elle garde le contrôle après avoir signé. |
| **4. Budget** | Un même item est servi au plus 3 fois, et l'échange s'arrête après 5 refus. | On empêche de reconstituer un secret par une série de petites questions. |
| **5. La décision, item par item** (OPA, `gateway.rego`) | Chaque item est accepté, refusé, soumis à Dana, ou remplacé par une version réduite. Biscuit et OPA doivent **tous les deux** être d'accord. | Les règles sont écrites et testables, et elles ne dépendent d'aucune IA. Le **Guard** est ici : il compare la demande à la liste de ce qui est normal pour un sinistre auto. Cette liste est figée dans `catalogue.py` ; il n'y a pas d'IA en direct. |
| **6. La réponse** | Elle est construite à partir du coffre, champ par champ, sans IA. | Aucun LLM n'écrit une valeur qui sort. |
| **Sandbox** (`sandbox.py`, wasmtime) | Le code de tarification de l'assureur tourne chez Dana : sans accès aux fichiers ni au réseau, avec une limite de calcul, et il ne renvoie qu'un nombre. | C'est le code qui vient aux données, pas l'inverse. Il tourne deux fois, la seconde avec de fausses données en plus : si le résultat change, c'est qu'il triche, et le résultat est retenu. |
| **7. L'Inspector** | Il propose une version réduite : la ville plutôt que l'adresse complète, « plus de 24 ans » plutôt que la date de naissance. Dana choisit. | C'est la minimisation des données. Gemini ne fait qu'écrire l'explication. |
| **8. La note** (`llm.py`, Gemini) | Gemini répond à la note de l'assureur en ne voyant **que** les items autorisés. | Même si on le manipule, il ne peut pas révéler ce qu'il n'a jamais vu. Au moindre doute, une réponse scriptée prend le relais. |
| **9. Scan de fuites** | Tout ce qui sort est vérifié contre des « canaris », des valeurs pièges placées dans le coffre. Le scan les reconnaît même encodées (base64, inversées, chiffres déguisés…). | C'est une ceinture de sécurité : c'est elle qui fait tourner le compteur « Fuites : 0 ». |

En plus de ce chemin :
- la red team a écrit **47 attaques** sous forme de tests, et beaucoup de trous ont été fermés ;
- l'app web montre tout ça en live (la page `#live`) et présente les 10 cas d'usage.

## Est-ce qu'on répond au défi ?

| Exigence du défi | Verdict | Détail |
|---|---|---|
| 1. Authentification **mutuelle** | ⚠️ **À moitié** | Dana vérifie bien l'assureur : signature, nonce, imposteur et rejeu refusés. **Mais l'assureur ne vérifie pas Dana.** Ses réponses ne sont pas signées, et l'assureur récupère la clé publique de Dana au même endroit que le jeton, sans l'avoir épinglée à l'avance. Un faux « côté Dana » ne serait pas détecté. → voir `03-consigne-p1-authentification-mutuelle.md` |
| 2. Permissions fines par domaine | ✅ | Items listés un par un, sans joker. Banque et historique de position jamais partagés. Items réservés à l'expert. Versions réduites calculées par le code. |
| 3. Filtrage en temps réel du hors-sujet | ✅ avec une nuance | Ce qui n'est pas attendu pour un sinistre auto est refusé avec une alerte du Guard. La note en texte libre, elle, n'est pas filtrée : elle est seulement privée de données. C'est défendable, mais il faut savoir l'expliquer. |
| 4. Protection contre l'injection | ✅ | Format strict, LLM qui ne voit que les items autorisés, note isolée par une balise aléatoire, vérification de la réponse du LLM, scan de fuites. Le README parle aussi d'un « détecteur qui signale l'injection » : **il n'existe pas dans le code**. |
| 5. Sandbox contre le code étranger | ✅ | Réel, avec 4 modules piégés et une sortie hors bornes qui échouent chacun pour leur raison. |

## Ce qui est simulé, et à assumer devant le jury

- **L'agent de l'assureur n'est pas une IA** : c'est un client avec des attaques préparées (`insurer_app.py`).
- **L'« agent personnel » de Dana n'existe pas encore comme IA sur `main`.** Côté Dana, il y a la passerelle et les écrans. L'assistant de la branche `preview/vault-ui` n'en est pas un non plus : c'est un formulaire où l'on saisit des valeurs pour faire un test.
- **`05-presentation.md` dit que l'« échange A2A » est réel.** C'est faux : le test S4 a conclu à un no-go, et l'échange est seulement *compatible* A2A. Il faut corriger cette réponse avant que le jury ne la conteste.

## Et la clé Gemini dans `.env` ?

Elle suffit pour ce qui existe déjà, mais **elle ne crée aucun agent IA**. Aujourd'hui, Gemini ne tient que **deux petits rôles, tous deux du côté de Dana** (`llm.py`) :
- **le rédacteur de note** : il répond à la question libre de l'assureur en ne voyant que les items autorisés ;
- **l'Inspector** : il rédige l'explication montrée à Dana.

Pour que la clé soit prise en compte :
- elle doit être dans **`backend/.env`**, pas dans un `.env` à la racine du projet ;
- la ligne doit être exactement `GEMINI_API_KEY=ta_clé` ;
- il faut **redémarrer le backend** ;
- `SPOTREALITY_LLM=scripted` ne doit pas être activé.

Pour vérifier, regarde l'étape 8 à l'écran. Elle affiche *« (LLM) »* quand Gemini a répondu, et *« (scripted fallback) »* quand c'est la réponse de secours qui a été utilisée.

### Avoir une vraie IA de chaque côté, est-ce le but du défi ?

**Oui et non.**
- **Ce que le défi demande de construire,** c'est « un protocole et une infrastructure d'échange contrôlé entre agents ». Le livrable, c'est **ce qui se trouve entre les agents**. Dans la vraie vie, les agents ne seraient pas à nous : ce seraient le ChatGPT ou le Gemini de Dana, et le bot de l'assureur.
- **Mais pour le prouver,** la démo doit montrer de vraies IA. Tout le problème du défi, c'est qu'une IA peut être manipulée. Si l'attaquant est un bouton, le jury peut se dire : « avec une vraie IA rusée, ça tiendrait ? ». Or « une solution qui marche » vaut 35 points sur 100.

**Pourquoi ça n'a pas été fait**, d'après les docs et les commits :
1. **La sécurité ne doit jamais dépendre d'une IA.** La priorité a donc été de rendre réel ce qui protège : signatures, OPA, sandbox, scan de fuites.
2. **La fiabilité sur scène.** Le test S3 a mesuré 2 à 3 s de réponse pour Gemini, avec des pics au-delà de 4 s, en plus des quotas et des réponses imprévisibles.
3. **Il en manque quand même une partie.** La décision 3 de l'équipe prévoyait que l'agent personnel de Dana soit un Claude ou un Gemini branché sur ses données, et la démo du README prévoit un champ de texte libre pour le juré. Rien de ça n'est construit.

→ Le plan pour y remédier est dans `05-plan-integration-agents-ia.md`.

## Ce que je ferais avant le gel de mardi 15:00, par priorité

1. **Rendre l'authentification vraiment mutuelle** (consigne P1).
2. **Corriger le README et la réponse du jury** : retirer le « détecteur d'injection », ou l'ajouter comme simple signal affiché qui ne bloque rien, et remplacer « A2A réel » par « compatible A2A ».
3. **Préparer une phrase pour le hors-sujet en texte libre** : « on ne filtre pas les mots, on prive le LLM des données ».
4. **Un problème trouvé en lisant le code :** quand Dana accepte la proposition de l'Inspector, la ville n'est envoyée qu'à ses propres écrans (`gateway.resolve`). Elle n'arrive jamais chez l'assureur.
