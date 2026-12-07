# SpotReality

Échange contrôlé entre l'agent IA d'une personne et l'agent d'une organisation tierce : seul ce que la personne a autorisé, pour une finalité donnée, peut sortir.

## Les acteurs

**Utilisatrice** :
La personne à qui appartiennent les données et qui seule peut accorder un mandat. Dans la démo, c'est Dana.
_À éviter_ : client, propriétaire, user

**Agent personnel** :
L'assistant IA de l'utilisatrice. Il voit toutes ses données et lui parle, mais il ne lit jamais un texte écrit par l'extérieur : il ne reçoit que des messages validés par un schéma. Il ne fait rien sortir lui-même.
_À éviter_ : agent de l'utilisatrice, assistant, agent de Dana (dans le code : `personal_agent`)

**Guard** :
Le composant qui fait face à l'agent tiers. Il ne détient aucune donnée personnelle. À partir de la finalité seule, il établit la liste attendue, la compare aux éléments demandés, rédige le brouillon de mandat et signale ce qui n'est pas attendu. Il détecte et propose, il ne bloque jamais.
_À éviter_ : gardien, filtre, pare-feu

**Inspector** :
Le composant qui vérifie qu'une réponse est minimale, y compris ce qu'on pourrait en déduire. Il propose un élément dérivé et explique le risque à l'utilisatrice. Il n'écrit jamais de valeur.
_À éviter_ : vérificateur, contrôleur, censeur

**Rédacteur de note** :
Le LLM qui répond à la note, en ne voyant que les éléments autorisés.
_À éviter_ : le LLM (trop vague), agent de réponse

**Agent tiers** :
L'agent d'une organisation extérieure (dans la démo, l'assureur) qui demande des données pour une finalité. Il est toujours considéré comme potentiellement malveillant.
_À éviter_ : agent externe, agent partenaire, contrepartie

**Expert** :
L'expert en sinistres automobiles (שמאי) mandaté par l'assureur pour évaluer le dommage. Il reçoit de l'assureur un mandat dérivé, limité au véhicule.
_À éviter_ : évaluateur, assessor (dans le code : `expert`), médecin-conseil

**Imposteur** :
Un agent qui se présente comme un agent tiers sans en avoir l'identité signée.
_À éviter_ : faux agent, usurpateur

## Les données

**Coffre** :
L'ensemble des données de l'utilisatrice (soins, véhicule, banque, données personnelles). Seuls la passerelle et l'agent personnel y ont accès, et seule la passerelle en fait sortir quelque chose.
_À éviter_ : base, vault, stockage

**Catalogue** :
La liste fermée et typée des éléments qu'un agent tiers peut demander. Ce qui n'est pas au catalogue ne peut pas être demandé.
_À éviter_ : schéma, menu, API

**Élément** :
Une entrée du catalogue, rattachée à un domaine (par exemple « dégâts du véhicule », domaine véhicule).
_À éviter_ : champ, attribut, donnée

**Élément dérivé** :
Une version réduite d'un élément, calculée par du code (la ville à partir de l'adresse complète, « plus de 24 ans » à partir de la date de naissance).
_À éviter_ : reformulation, version anonymisée

**Domaine** :
Une famille d'éléments que l'utilisatrice autorise ou refuse d'un bloc : soins, véhicule, banque, e-mails.
_À éviter_ : catégorie, scope

**Canari** :
Une valeur unique et reconnaissable placée dans un domaine sensible du coffre, pour détecter toute fuite.
_À éviter_ : marqueur, honeytoken, traceur

## L'autorisation

**Mandat** :
L'autorisation signée par l'utilisatrice qui fixe l'agent tiers destinataire, la finalité, les éléments autorisés, l'expiration et le budget de requêtes.
_À éviter_ : jeton, token, permission, consentement

**Finalité** :
La raison unique pour laquelle un mandat est accordé (par exemple « sinistre auto du 5 décembre »).
_À éviter_ : objectif, but, contexte

**Modèle de finalité** :
La liste figée des éléments normalement attendus pour une finalité. Générée une fois par un LLM, relue, puis figée dans le repo.
_À éviter_ : template, profil, gabarit

**Liste attendue** :
La liste que le Guard établit pour un échange, à partir du modèle de finalité, sans rien savoir de l'utilisatrice.
_À éviter_ : prédiction, ניחוש (dans le code : `expected`)

**Atténuation** :
La création, par le détenteur d'un mandat, d'un mandat dérivé aux droits strictement inclus dans les siens (par exemple pour l'expert). L'inverse, l'élargissement, est impossible.
_À éviter_ : sous-délégation, restriction

**Révocation** :
L'annulation d'un mandat par l'utilisatrice, qui annule aussi tous les mandats dérivés.
_À éviter_ : retrait, annulation, désactivation

**Budget de requêtes** :
Le nombre maximal de requêtes qu'un mandat autorise.
_À éviter_ : quota, limite

**Budget d'agrégation** :
La quantité maximale d'information qu'un agent tiers peut accumuler au fil des réponses, pour bloquer la reconstitution d'une donnée interdite par petites questions.
_À éviter_ : budget de bits, compteur d'inférence

## L'échange

**Passerelle** :
Le composant déterministe, sans LLM, qui reçoit chaque requête d'un agent tiers, l'évalue contre le mandat et la politique, et reconstruit la réponse à partir du coffre.
_À éviter_ : proxy, gateway, pare-feu, PEP

**Requête** :
Une demande typée d'un agent tiers portant sur des éléments du catalogue.
_À éviter_ : question, appel, demande

**Note** :
Le court champ de texte libre d'une requête, le seul auquel un LLM répond, et seulement à partir des éléments déjà autorisés.
_À éviter_ : message, prompt, commentaire

**Module** :
Le code d'un agent tiers (par exemple son barème d'estimation) exécuté chez l'utilisatrice, dans le sandbox, dont seul un résultat borné repart.
_À éviter_ : plugin, script, barème (dans le code)

**Fuite** :
La présence, dans ce qui sort vers un agent tiers, d'une valeur du coffre que le mandat n'autorise pas.
_À éviter_ : exfiltration, leak, divulgation

**Journal** :
L'historique en ajout seul de chaque requête, décision et réponse, consultable par l'utilisatrice.
_À éviter_ : logs, audit trail, historique
