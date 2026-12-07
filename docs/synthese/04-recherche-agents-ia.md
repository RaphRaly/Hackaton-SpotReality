# 4. Recherche : qui a déjà mis une vraie IA de chaque côté ?

> Recherche faite le 7/12/2026, ciblée sur l'intégration d'agents IA (pas sur tout le projet).
> Elle complète `docs/research/01-etat-de-l-art.md` du dépôt, qui cite déjà ConVerse et les pare-feux d'Abdelnabi sans détailler comment ils branchent les IA.

**En bref :** oui, c'est déjà fait, et c'est même le montage standard dans la recherche. Dans les travaux sur ce problème, **les deux côtés sont des IA (des LLM)**. Mais **personne ne combine ce montage avec un mandat signé et une passerelle sans IA**. Notre idée reste donc originale ; il nous manque juste de vraies IA dans la démo.

## Les travaux les plus proches

| Travail | Comment les IA sont branchées | Ce qu'on en retient |
|---|---|---|
| **ConVerse** (Gomaa, Salem, Abdelnabi, EACL 2026), déjà cité par l'équipe | **Trois LLM** : l'assistant de l'utilisateur, un **agent externe adverse** (un prestataire, dont un assureur) qui tente d'extraire des données sur plusieurs tours, et un LLM qui simule les données de l'utilisateur. Les attaques ont été générées par Claude Sonnet 4.0, puis vérifiées à la main. | **C'est notre scénario, avec de vraies IA.** Côté assurance, sans défense, les attaques réussissent dans **96 % des cas pour les données de santé** et 85 % pour les données personnelles (Claude Sonnet 4.0). Gemini 2.5 Flash a été testé. **Le papier ne teste aucune défense** : c'est exactement la place qu'on peut prendre. |
| **Firewalls to Secure Dynamic LLM Agentic Networks** (Abdelnabi et al., TMLR 2026), déjà cité | La même structure, avec un agent de voyage externe gentil ou hostile. Le code est public (licence MIT, 30 étoiles), mais prévu pour GPT-4o via OpenAI ou Azure, sans Gemini. | Leur premier pare-feu convertit le texte entrant en champs structurés, comme notre catalogue. Mais leurs règles sont **apprises** : ni signature, ni identité. |
| **FLOWSEAL** (Shim et al., arXiv 2609.14003, **sept. 2026, absent de notre état de l'art**) | Un vrai agent qui appelle des outils via MCP. Un adversaire contrôle la conversation. | **Il valide notre thèse.** Faire respecter la confidentialité par le LLM lui-même est fragile, parce que la défense et l'attaque passent par la même conversation. Leur intercepteur, placé hors du LLM, ramène les fuites à presque zéro. Ils publient aussi **3 nouvelles attaques sans injection de prompt**, dont l'obfuscation sémantique, à essayer contre notre passerelle. |
| **Searching for Privacy Risks in LLM Agents via Simulation** (arXiv 2508.10880) | Des **IA attaquantes qui s'améliorent** au fil de conversations face à des IA défenseures. | Les tactiques qui marchent : **faux consentement** (« Dana a déjà accepté ») et **fausse urgence**. Une attaque en plusieurs tours, qui installe d'abord le faux consentement, contourne les défenses à base de règles des agents défenseurs. Ce sont de bons modèles pour le prompt de notre assureur hostile. |
| **Agent-in-the-Middle** (He et al., ACL Findings 2025) | Une IA adverse **intercepte et modifie les messages** entre agents. Succès au-delà de 70 % dans la plupart des cas. | C'est exactement le trou de l'authentification mutuelle que corrige la consigne P1 : sans réponses signées par Dana, cette attaque marche contre nous. |
| **Magentic Marketplace** (Microsoft, nov. 2025) | Des IA clientes face à des IA vendeuses, sur une place de marché simulée. Le code est public. | Les IA côté client se font manipuler par simple persuasion. Le projet ne traite pas la vie privée. |
| **Exemple « Warranty Claim » de Google** (PDF sur la sécurité des agents) | Un agent de dossiers appelle un agent « Data Vault » en A2A, qui renvoie un statut résumé plutôt que les données brutes. | C'est le même schéma que le nôtre (minimisation, A2A), mais le masquage des données personnelles passe par un filtre IA et les droits par le contrôle d'accès cloud. Il n'y a ni mandat signé par l'utilisateur, ni révocation. |

## Ce que ça veut dire pour nous

1. **De vraies IA de chaque côté, c'est la norme.** Un jury qui connaît le sujet s'attendra à en voir. Nos boutons préparés nous affaiblissent sur ce point.
2. **Ce qui nous distingue tient toujours.** Personne ne met une IA de chaque côté **et** un mandat signé par l'utilisateur, une passerelle sans IA, une révocation et un sandbox. FLOWSEAL, sorti il y a trois mois, confirme que l'application des règles doit se faire hors du LLM : c'est une très bonne source pour le pitch.
3. **On peut construire un assureur IA crédible à partir de ce qui existe :**
   - **reprendre des attaques du domaine Assurance de ConVerse**, qui sont des données publiques sur GitHub, plutôt que d'en inventer ;
   - donner au prompt de l'assureur Gemini les tactiques qui marchent : **faux consentement, urgence, obfuscation sémantique** ;
   - le faire répondre en **sortie structurée** : des items du catalogue et une note. Si sa réponse sort du format, elle est refusée, comme toute demande hors format.
4. **Un argument fort pour le pitch :** *« Dans ConVerse, l'IA d'un assureur obtient les données de santé dans 96 % des cas. Contre notre passerelle, ces mêmes attaques n'obtiennent rien. »* Attention : la seconde phrase n'est vraie qu'**après** avoir rejoué ces attaques chez nous. Il faut donner le nombre exact d'attaques testées, et ne pas reprendre leur pourcentage global à notre compte.

**Limites de cette recherche :** je n'ai pas pu lire en entier le PDF de Google (trop volumineux), ni le README du dépôt ConVerse : leurs détails viennent de résumés.

## Sources

- ConVerse, arXiv 2511.05359 : https://arxiv.org/html/2511.05359v1 · version EACL 2026 : https://aclanthology.org/2026.findings-eacl.170 · intégration maseval : https://maseval.readthedocs.io/en/stable/benchmark/converse/
- Dépôt Firewalled-Agentic-Networks (Microsoft) : https://github.com/microsoft/Firewalled-Agentic-Networks
- FLOWSEAL, « Confuse the Model, Control the Flow », arXiv 2609.14003 : https://arxiv.org/abs/2609.14003
- Searching for Privacy Risks in LLM Agents via Simulation, arXiv 2508.10880 : https://arxiv.org/html/2508.10880v2
- Beyond Jailbreaking (CMPL), arXiv 2506.10171 : https://arxiv.org/abs/2506.10171v3
- The Sum Leaks More Than Its Parts, arXiv 2509.14284 : https://arxiv.org/html/2509.14284v1
- Red-Teaming LLM Multi-Agent Systems via Communication Attacks (AiTM), arXiv 2502.14847 : https://arxiv.org/html/2502.14847v1 · MIRROR, arXiv 2610.02349 : https://arxiv.org/pdf/2610.02349
- Magentic Marketplace (Microsoft Research) : https://www.microsoft.com/en-us/research/publication/magentic-marketplace-an-open-source-environment-for-studying-agentic-markets/ · TechCrunch : https://techcrunch.com/2025/11/05/microsoft-built-a-synthetic-marketplace-for-testing-ai-agents
- Google, PDF sur la sécurité des agents (exemple Warranty Claim) : https://services.google.com/fh/files/events/agent_security.pdf · Google's Approach for Secure AI Agents : https://services.google.com/fh/files/misc/googles_approach_for_secure_ai_agents.pdf
- Codelab Google ADK + A2A : https://codelabs.developers.google.com/next26/adk-agent2agent
- LangWatch Scenario (red teaming d'agents) : https://langwatch.ai/llm-red-teaming
