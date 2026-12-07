---
status: accepted
---

# La sécurité vient de l'architecture, pas du LLM

Aucune défense connue ne rend un LLM fiable contre la prompt injection (OWASP LLM01:2025 ; « The Attacker Moves Second », 2025, qui contourne les 12 défenses par détection testées). On décide donc que **le LLM n'a jamais accès au coffre** : toute donnée sort par la passerelle, déterministe, qui applique le mandat ; les réponses aux requêtes sont reconstruites sans LLM, et le LLM ne répond qu'à la note, à partir des seuls éléments déjà autorisés. Les guardrails (classifieur LLM, heuristique locale) **détectent et journalisent**, ils ne décident jamais d'un blocage.

## Conséquences

- La passerelle et la politique deviennent la base de confiance (TCB) : elles doivent rester petites, testées, et la politique n'est jamais modifiable par un agent.
- Toute erreur d'évaluation refuse la requête (fail closed), y compris si la liste de révocation ou OPA est indisponible.
- Une donnée absente du catalogue ne peut pas être exposée : le catalogue est une condition d'exposition, pas une limite à contourner.
- Limite assumée : un texte libre sémantiquement fuyant dans la note n'est pas bloqué, il est rendu rare (note courte, contexte déjà filtré).
