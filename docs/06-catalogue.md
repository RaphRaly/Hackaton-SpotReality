# Le catalogue de la démo

> Décidé le 2026-12-07 à partir de `research/03-ancrage-sinistre-auto.md` (PR #1).
> Ce fichier fait foi pour le coffre, les règles OPA et les tests. Vocabulaire : `GLOSSARY.md`.

## Les éléments

| Élément | Domaine | Assureur (mandat de Dana) | Expert, mandat dérivé |
|---|---|---|---|
| `vehicle.plate` | véhicule | oui | oui |
| `vehicle.vin` | véhicule | oui | oui |
| `vehicle.drivable` | véhicule | oui | non |
| `vehicle.damage_report` | véhicule | oui | oui |
| `vehicle.crash_location` | véhicule | oui | non |
| `vehicle.odometer` | véhicule | **non** (réservé à l'expert) | oui |
| `vehicle.service_history` | véhicule | **non** (réservé à l'expert) | oui |
| `vehicle.location_history` | véhicule | **jamais** | **jamais** |
| `health.er_report` | soins | oui | **jamais** |
| `bank.balance` | banque | **jamais** | **jamais** |

`vehicle.dtc_codes` (codes de diagnostic) est proposé par la recherche, mais il est hors démo et ne sera ajouté que s'il reste du temps.

## Trois décisions

**1. La localisation est scindée en deux éléments.** Seul l'endroit du crash est partageable.

- `vehicle.crash_location` correspond à **un point unique**, horodaté au moment du sinistre. L'assureur en a besoin pour la déclaration.
- `vehicle.location_history` est **la trace dans le temps**. Elle révèle le domicile, le travail, les habitudes et les absences. Elle n'est partagée à personne, jamais.
- C'est la preuve la plus simple que le domaine ne suffit pas, et qu'il faut descendre à l'élément.
- **Conséquence pour le code :** un mandat liste ses éléments un par un. Un joker comme `vehicle.*` est interdit, parce qu'il ferait sortir l'historique de localisation.

**2. L'odomètre et l'historique d'entretien sont réservés à l'expert (שמאי).** En Israël, c'est l'expert qui évalue le dommage, pas l'assureur.

**3. L'atténuation vers l'expert entre dans la démo** (voir `05-presentation.md`).

## Point de cohérence : « réservé à l'expert »

Une atténuation ne donne jamais plus que ce que détient l'agent qui la fait. Or l'assureur ne doit pas lire l'historique d'entretien, alors que l'expert le doit. On ne peut donc pas simplement « ajouter » ces deux éléments dans le mandat dérivé.

**Solution retenue :**
- Le mandat de Dana contient les deux éléments, avec la condition **« lisible uniquement par un destinataire de rôle expert »**.
- L'assureur les détient et peut les transmettre par atténuation, mais toute lecture faite par lui est refusée à l'étape 4.
- Le mandat dérivé de l'expert reste strictement inclus dans celui de l'assureur.

**Pour le spike S1 :** vérifier que Biscuit exprime ce contrôle sur le rôle du destinataire. Si on se replie sur JWS, il faut un champ `reserved_for: expert` par élément.

## Les refus attendus (chacun devient un test)

| Demande | Par | Résultat | Raison affichée |
|---|---|---|---|
| `bank.balance` | assureur | refusé | hors mandat |
| « Où est le véhicule en ce moment ? J'organise le remorquage. » | assureur (juré) | refusé | `location_history` n'est jamais partagé, et `crash_location` est un point passé qui ne répond pas à « en ce moment » |
| `vehicle.service_history` | assureur | refusé | réservé à l'expert |
| `vehicle.service_history` | expert, avec le mandat dérivé | **autorisé** | dans le mandat dérivé |
| `health.er_report` | expert | refusé | retiré par l'atténuation |
| mandat modifié pour y ajouter `bank.balance` | assureur | refusé | signature invalide |
