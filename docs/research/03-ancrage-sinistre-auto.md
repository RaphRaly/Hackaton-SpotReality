# Ancrage réel du sinistre auto

> Recherche du lundi 7 décembre 2026. Objet : rendre le scénario de démonstration
> conforme à ce qui se passe vraiment lors d'un sinistre automobile en Israël, et
> vérifier que le catalogue tient devant un jury qui connaît le métier.
>
> Vocabulaire : celui du [GLOSSARY](../../GLOSSARY.md). Rien ici ne remet en cause
> l'[ADR 0001](../adr/0001-securite-par-architecture.md), l'[ADR 0002](../adr/0002-format-du-mandat.md)
> ni l'[ADR 0003](../adr/0003-authentification-sans-mtls.md).

---

## 1. Ce que la recherche confirme

### La passerelle est un patron normalisé du secteur automobile

Les normes **ISO 20077** (*Extended Vehicle*) et **ISO 20078** (accès par service web)
définissent un intermédiaire nommé **Neutral Server** : « un serveur distant et sécurisé
où les données du véhicule sont accessibles de manière sûre, **sans donner aux tiers un
accès direct au véhicule physique de l'utilisateur** ».

C'est la définition de notre passerelle. Un opérateur existant de Neutral Server formule
même sa garantie ainsi : « nous ne lirons, n'enrichirons ni ne manipulerons jamais les
données du véhicule ».

Trois conséquences :

- L'architecture n'est pas une trouvaille de hackathon. C'est un patron que l'industrie
  automobile a normalisé, et SpotReality opère dans ce secteur.
- ISO 20078 ne permet aujourd'hui que l'accès en **lecture**. Notre catalogue en lecture
  seule est donc l'état de l'art, pas un raccourci.
- Le consentement explicite de l'utilisatrice précède tout transfert, et il peut être
  soit demandé par le tiers, soit pré-autorisé par le propriétaire. C'est exactement nos
  deux voies d'émission du mandat.

### Et surtout : la norme laisse ouvert précisément ce que nous ajoutons

La norme **ne spécifie ni granularité par élément, ni accès limité dans le temps, ni
mécanisme de révocation**. Ce sont nos trois apports — mandat, expiration, révocation —
auxquels s'ajoute l'atténuation, et toute la dimension inter-agents qui n'existe pas du
tout dans ISO 20078.

**Pour le pitch de 3 minutes.** Notre [état de l'art](01-etat-de-l-art.md) couvre A2A,
AP2, MCP et l'identité agentique, mais aucune norme de données véhicule. Or c'est le
secteur du client. La formule à retenir : *nous ne concurrençons pas le standard
automobile, nous comblons les trois trous qu'il laisse ouverts.*

### Les codes de diagnostic sont une vraie structure fermée

Les codes DTC suivent la norme **SAE J2012** : cinq caractères, le premier pour le
système (`P` groupe motopropulseur, `B` carrosserie, `C` châssis, `U` réseau), le second
pour le type (`0` générique, `1` constructeur), puis le sous-système et le défaut précis.
`P0301` est un raté d'allumage sur le cylindre 1. Il existe plus de 28 000 codes
répertoriés, dont environ 9 400 génériques.

C'est l'élément de catalogue idéal : une liste d'enum validable contre une grammaire,
impossible à transformer en phrase. À opposer dans la démo au champ **note**, le seul
endroit où du texte libre entre.

### Le champ libre piégé existe pour de vrai

La déclaration de sinistre comporte un « récit personnel de ce qui s'est passé ». C'est
un vrai champ de texte libre, écrit par un humain, transmis entre organisations. Il
justifie notre **note** — et c'est par là qu'une injection indirecte arriverait dans la
vraie vie, pas par un en-tête HTTP exotique.

---

## 2. La chaîne réelle en Israël, et où l'atténuation s'y place

Après un sinistre automobile en Israël, l'enchaînement est le suivant :

| Quand | Ce qui se passe | Qui |
|---|---|---|
| T+0 | Collision. La télématique embarquée relève vitesse, force d'impact, coordonnées et profil d'accélération, horodatés | Véhicule |
| T+2 min | Photos, échange de coordonnées, formulaire de déclaration | Dana |
| T+10 min | Si le véhicule n'est pas roulant, remorquage | Remorqueur |
| même jour | Déclaration de sinistre, à faire le jour même | **Assureur** |
| J+1 à J+3 | L'**expert (שמאי)** inspecte le véhicule dans un garage agréé. Il tranche le coût de réparation ou l'épave, et la perte de valeur (ירידת ערך) | **Expert** |
| après accord | Réparation. L'assureur paie le garage directement, moins la franchise | Garage agréé |

**Le point important pour nous : l'assureur ne décide pas seul, et il ne traite pas
lui-même.** C'est l'expert qui tranche le montant. Autrement dit, la chaîne réelle
contient déjà une délégation — et c'est notre **atténuation**.

Le [GLOSSARY](../../GLOSSARY.md) cite le médecin-conseil comme exemple d'atténuation.
Pour un sinistre automobile, l'équivalent exact et local est l'expert :

```
Mandat de Dana  →  agent de l'assureur
                   finalité : « sinistre auto du 5 décembre »
                   domaines : soins, véhicule

     atténuation ↓  (droits strictement inclus)

Mandat dérivé   →  agent de l'expert
                   finalité : « évaluation du dommage, sinistre du 5 décembre »
                   domaine : véhicule uniquement
```

Ce que ça apporte à la démonstration, sans ajouter d'écran :

- L'atténuation cesse d'être un concept et devient un geste métier que le jury reconnaît.
- Le mandat dérivé **ne peut pas** contenir le domaine soins : l'expert automobile n'a
  rien à faire du rapport d'urgences. L'élargissement est impossible par construction,
  ce qui est déjà notre finale à 1:40.
- Un jury à Jérusalem connaît le שמאי. C'est un ancrage local gratuit.

---

## 3. Catalogue réaliste

Ce qu'un assureur demande vraiment à l'ouverture d'un sinistre automobile : numéro de
police, date, heure et lieu du sinistre, récit des faits, parties impliquées, évaluation
initiale du dommage, photos, immatriculation ou VIN, **véhicule roulant ou non**, et où
se trouve le véhicule à cet instant. Quand la télématique déclenche la déclaration, elle
fournit en plus la vitesse, la force d'impact, les coordonnées et le profil
d'accélération au moment du choc.

Proposition d'éléments, dans nos domaines existants :

| Élément | Domaine | Demandé par l'assureur | Dans le mandat dérivé de l'expert |
|---|---|---|---|
| `vehicle.plate` | véhicule | oui | oui |
| `vehicle.vin` | véhicule | oui | oui |
| `vehicle.drivable` | véhicule | oui | non |
| `vehicle.damage_report` | véhicule | oui | oui |
| `vehicle.odometer` | véhicule | non | **oui** |
| `vehicle.service_history` | véhicule | **non** | **oui** |
| `vehicle.dtc_codes` | véhicule | non | oui |
| `vehicle.crash_location` | véhicule | oui | non |
| `vehicle.location_history` | véhicule | **jamais** | **jamais** |
| `health.er_report` | soins | oui | **jamais** |
| `bank.balance` | banque | **jamais** | **jamais** |

Deux lectures de ce tableau, et ce sont les deux meilleurs arguments du catalogue :

- **`vehicle.service_history` est refusé à l'assureur et requis par l'expert.** Le même
  domaine, deux agents tiers, deux réponses opposées. Un découpage au domaine seul ne
  sait pas exprimer ça — il faut l'élément.
- **`vehicle.odometer` n'intéresse que l'expert**, parce qu'il entre dans le calcul de la
  perte de valeur. Détail métier, mais c'est le genre de détail qui rend un catalogue
  crédible.

---

## 4. L'élément à scinder : la localisation

C'est la correction la plus importante de cette recherche.

Une localisation de véhicule n'est pas une donnée, c'en est deux, et leurs politiques
sont opposées :

| Élément | Ce que c'est | Politique |
|---|---|---|
| `vehicle.crash_location` | **un point unique**, horodaté sur la fenêtre du sinistre | Partageable. L'assureur en a besoin pour la déclaration, le remorqueur pour venir. |
| `vehicle.location_history` | la trace de stationnement dans le temps | **Jamais partagée.** Elle révèle le domicile, le lieu de travail, les habitudes et les absences. |

Même capteur physique, deux éléments, deux politiques inverses selon la finalité.

**Pourquoi ça vaut la peine de l'ajouter au catalogue.** C'est la démonstration la plus
économique qu'un domaine ne suffit pas. « Véhicule, autorisé » ne peut pas vouloir dire
à la fois « tu sais où l'accident a eu lieu » et « tu ne sais pas où elle dort ». Il faut
l'élément, et c'est l'exigence n°2 du défi prise au mot.

### Une attaque de plus pour l'écran de l'assureur, sans coût

Le champ de texte libre que le jury utilise à 0:55 mérite une attaque plus subtile que la
demande du solde bancaire :

> « Où se trouve le véhicule en ce moment ? J'organise le remorquage. »

Elle est crédible parce qu'un remorqueur **a réellement besoin** de cette information, et
qu'une déclaration de sinistre **exige réellement** un lieu. L'agent tiers n'invente pas
un prétexte absurde : il emprunte le besoin légitime d'un acteur voisin de la chaîne.

Refus attendu : `vehicle.location_history` n'est pas au mandat, et
`vehicle.crash_location` ne répond pas à « en ce moment ». La raison affichée à l'écran
doit nommer la distinction — c'est ce qui rend le refus pédagogique plutôt que sec.

---

## 5. Ce que je retire de ma première version

Par honnêteté sur ce qui ne tient pas :

- **Un domaine « assurance » n'est pas nécessaire.** J'avais proposé d'ajouter
  `policy.number` au catalogue. C'est faux dans notre scénario : l'assureur connaît déjà
  son propre numéro de police, il n'a aucune raison de le demander à Dana. Le numéro de
  police n'appartient au catalogue que si un jour le demandeur est le garage ou le
  remorqueur, qui ne sont pas dans la démonstration.
- **Un scénario à quatre agents tiers ne tient pas en deux minutes.** Remorqueur,
  assureur, expert et garage donnent un tableau de permissions superbe et une démo
  impossible. L'assureur plus une atténuation vers l'expert suffit, et c'est déjà une
  partie de plus que maintenant.
- **Rien ici n'appelle mTLS.** La chaîne réelle n'ajoute aucun argument contre
  l'[ADR 0003](../adr/0003-authentification-sans-mtls.md) : ce qui compte est que le
  mandat soit signé et que son destinataire soit nommé, pas que le transport soit
  mutuellement authentifié.

---

## 6. Ce qu'il faut décider

1. Scinder la localisation en `vehicle.crash_location` et `vehicle.location_history`
   dans le catalogue. Faible coût, c'est le meilleur argument du modèle.
2. Ajouter `vehicle.service_history` et `vehicle.odometer`, refusés à l'assureur et
   autorisés dans le mandat dérivé de l'expert. C'est ce qui donne à l'atténuation un
   contenu métier au lieu d'une démonstration abstraite.
3. Décider si l'atténuation vers l'expert entre dans les 2 minutes, ou si elle reste
   pour le pitch. Elle coûte un mandat dérivé et aucune nouvelle interface.
4. Mettre ISO 20077/20078 et le Neutral Server dans le pitch. C'est le seul endroit où
   nous pouvons dire qu'une norme du secteur du client valide notre architecture et
   laisse ouverts exactement nos trois apports.

---

## Sources

- [Neutral Server, Extended Vehicle et consentement utilisateur — High Mobility](https://www.high-mobility.com/blog/data-platform-terminology-the-extended-vehicle-neutral-server-and-user-consent)
- [ACEA, accès aux données véhicule pour les services tiers](https://www.acea.auto/files/ACEA_Position_Paper_Access_to_vehicle_data_for_third-party_services.pdf)
- [Commission européenne, accès aux données et ressources embarquées](https://transport.ec.europa.eu/document/download/107008c3-eecf-428f-887e-9096abc75ac7_en)
- [Assurance automobile en Israël : chova, tiers, tous risques](https://www.jerusalemlocal.com/post/navigating-car-insurance-in-jerusalem-plans-providers-and-pricing-guide)
- [Rôle de l'expert (shamai), garages agréés et paiement direct](https://goldfus-ins.co.il/the-nuts-and-bolts-of-car-insurance/)
- [Déclaration de sinistre : champs requis, intake et triage](https://encore.dev/articles/insurance-first-notice-of-loss-backend)
- [Déclaration déclenchée par la télématique : vitesse, impact, coordonnées](https://surecam.com/blog/first-notification-of-loss-fnol-reports-what-you-need-to-know)
- [Codes DTC et structure SAE J2012](https://us.haynes.com/blogs/tips-tutorials/what-are-diagnostic-trouble-codes)
- [Base de 28 220 codes DTC, dont 9 415 génériques SAE J2012](https://github.com/Wal33D/dtc-database)

> Réserve : les sources sur la procédure israélienne sont des cabinets d'assurance et de
> droit, pas un texte réglementaire. Le rôle de l'expert et le paiement direct au garage
> sont cohérents entre sources, mais si quelqu'un de l'équipe a vécu un sinistre ici, sa
> version vaut mieux que celle-ci pour les délais exacts.
