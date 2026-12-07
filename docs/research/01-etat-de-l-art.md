# État de l'art : échange contrôlé entre agents IA (défi SpotReality)

*Recherche du 2026-12-07. Chaque source a été ouverte ou retrouvée par recherche ce jour-là. Légende : **[P]** source primaire (spec, papier, communiqué officiel, dépôt) ; **[S]** presse ou reprise secondaire (à citer comme « selon … »). « Non trouvé » veut dire que je n'ai pas trouvé de source fiable, pas que la chose n'existe pas.*

---

## 0. L'essentiel en 12 points

1. **Le transport est standardisé, l'autorisation ne l'est pas.** A2A v1.0 (Linux Foundation, mars 2026) fournit Agent Cards signées, mTLS et OAuth, mais écrit noir sur blanc que « the A2A server is responsible for authorizing the request ». MCP écrit : « MCP itself cannot enforce these security principles at the protocol level ».
2. **AP2 (Google, confié à la FIDO Alliance en avril 2026) est l'antécédent le plus proche de notre idée de mandat signé**, mais il ne couvre que le **paiement**, pas la divulgation de données personnelles.
3. **L'IETF a fait la liste des trous** (draft-chen-oauth-agent-authz-use-cases-05, oct. 2026) : intention perdue entre la demande et le jeton, chaîne de délégation invérifiable, pas de preuve que l'humain a approuvé *ces* paramètres, pas de révocation par tâche, pas de sémantique pour la « personne concernée » (data subject). Le draft WIMSE AIMS (sept. 2026) déclare **hors périmètre** la traduction d'une mission en règles d'autorisation.
4. **La recherche a déjà validé l'approche « par conception »** : CaMeL (77 % des tâches AgentDojo avec sécurité prouvable contre 84 % sans défense), FIDES (Microsoft, contrôle de flux d'information, livré en expérimental dans Agent Framework), pare-feux agent-à-agent d'Abdelnabi et al. (TMLR 2026).
5. **Les détecteurs ne suffisent pas** : « The Attacker Moves Second » (USENIX Security 2026) contourne les 12 défenses testées, avec 71 à 100 % de succès en attaque adaptative.
6. **Le scénario assurance est déjà un benchmark** : ConVerse (EACL 2026) a un domaine *Insurance* et mesure jusqu'à 88 % de réussite des attaques sur la vie privée entre agents. **Les modèles les plus forts fuient le plus.**
7. **La fuite passe surtout par le canal inter-agents** : AgentLeak (2026) mesure 68,8 % de fuite dans les messages entre agents, contre 27,2 % dans les sorties finales.
8. **Le marché se consolide très vite.** Rachats vérifiés : Lakera (Check Point, ~300 M$ selon la presse), Protect AI (Palo Alto), Prompt Security (SentinelOne, 250–300 M$ selon Globes), Pangea (CrowdStrike, ~260 M$), Invariant Labs (Snyk), Oasis (Cyera, 1 Md$), Astrix (Cisco), Permiso (Okta, ~200 M$), Natoma (Snowflake), et **Zenity par F5 pour ~700 M$, annoncé le 3–4 décembre 2026**.
9. **Presque tous ces produits protègent l'entreprise contre ses propres agents.** Aucun produit trouvé ne protège **un particulier dont l'agent personnel parle à l'agent d'une autre organisation**.
10. **La sandbox de code existe** (E2B, Wassette/wasmtime, Pyodide, Cloudflare Code Mode). Elle protège la machine hôte, **pas la donnée** : un module autorisé peut encore exfiltrer par sa sortie.
11. **Des projets open source s'approchent du sujet** (ChristosTh/secure-a2a, pipelock, GateX, AMEP, agentgateway). Aucun ne combine délégation signée par finalité, minimisation par champ, code chez l'utilisateur et reçu de divulgation.
12. **Marché** : Gartner prévoit ~4,8 Md$ de dépenses « securing AI » en 2027 et ~7,7 Md$ en 2028 (via des reprises de presse), et 10 à 15 % du marché agentique pour les « guardian agents » en 2030 (communiqué de juin 2025).

---

## 1. Protocoles agent-à-agent et leur volet sécurité

### 1.1 A2A (Agent2Agent), Linux Foundation

- **Ce que c'est** : protocole ouvert de communication entre agents « opaques ». Lancé par Google, donné à la Linux Foundation, dont IBM a fusionné l'ancien protocole ACP. La **v1.0 est la première spécification stable**. Elle apporte le multi-protocole, la multi-location, des « modernized security flows » et des **Signed Agent Cards** (signature JWS).
  - Communiqué LF du **2026-04-09** : plus de 150 organisations, plus de 22 000 étoiles, SDK en 5 langages, intégré à Azure AI Foundry, Copilot Studio et Bedrock AgentCore. [P] https://www.linuxfoundation.org/press/a2a-protocol-surpasses-150-organizations-lands-in-major-cloud-platforms-and-sees-enterprise-production-use-in-first-year
  - Blog Google « A year of open collaboration » (avril 2026). [P] https://opensource.googleblog.com/2026/04/a-year-of-open-collaboration-celebrating-the-anniversary-of-a2a.html
  - Dépôt `a2aproject/A2A` : ~26 900 étoiles, actif au 2026-12-07. [P] https://github.com/a2aproject/A2A
- **Ce qui est résolu** : découverte (Agent Card), transport, tâches longues, schémas d'authentification déclarés (OAuth 2.0, clés API, mTLS), identité cryptographique de l'agent par carte signée. Les **extensions** sont déclarées dans l'Agent Card (`uri`, `required`, `params`) et activées par l'en-tête `A2A-Extensions`. Exemples officiels : *Secure Passport*, *Traceability*, *Timestamp*, *Agent Gateway Protocol*. [P] https://a2a-protocol.org/latest/topics/extensions/
- **Ce qui NE l'est PAS**, d'après la page « Enterprise-ready » [P] https://a2a-protocol.org/latest/topics/enterprise-ready/ :
  - « Once a client is authenticated, **the A2A server is responsible for authorizing the request** » : l'autorisation est entièrement laissée à l'implémentation ;
  - la minimisation se limite à une recommandation : « Avoid including or requesting unnecessarily sensitive information in A2A exchanges » ;
  - rien sur le consentement en cours de conversation, la finalité, le filtrage hors sujet ou les reçus de divulgation. **Aucune « extension de sécurité » officielle de ce type n'a été trouvée.**
- **Travaux académiques qui comblent ces trous** :
  - Louck, Stulman, Dvir, « Improving Google A2A Protocol: Protecting Sensitive Data… », arXiv 2505.12490 (v1 mai 2025, v3 2025-08-28). Le papier propose un état de tâche `USER_CONSENT_REQUIRED`, des jetons éphémères, l'authentification forte, et un flux direct utilisateur → service qui contourne les agents intermédiaires. Les auteurs annoncent une forte baisse des fuites face à l'injection (chiffres non vérifiés dans le texte intégral). [P] https://arxiv.org/abs/2505.12490
  - Habler, Huang et al., « Building A Secure Agentic AI Application Leveraging A2A Protocol », arXiv 2504.16902 (2025-04-23). Modélisation des menaces MAESTRO d'A2A et recommandations : validation de schéma, autorisation fine, sessions. [P] https://arxiv.org/abs/2504.16902

### 1.2 AP2 (Agent Payments Protocol) : le plus proche de notre « mandat signé »

- **Historique** : annoncé par Google le **2025-09-16** comme extension d'A2A. **v0.2 et don à la FIDO Alliance le 2026-04-28**, en même temps que **Verifiable Intent**, co-développé avec Mastercard, qui « creates a tamper-proof log of user-authorized agent actions ». [P] https://blog.google/products-and-platforms/platforms/google-pay/agent-payments-protocol-fido-alliance/ · Spec : [P] https://ap2-protocol.org/ap2/specification/ · Dépôt `google-agentic-commerce/AP2` (~3 300 étoiles) : [P] https://github.com/google-agentic-commerce/AP2
- **Rôles (spec v0.2)** :
  - *Shopping Agent* : l'agent, qui est **agentique** ;
  - *Credential Provider* ;
  - *Merchant* ;
  - *Merchant Payment Processor* ;
  - *Trusted Surface* : l'interface où l'utilisateur consent. Elle doit être **non agentique**. C'est exactement notre écran de validation du mandat.
- **Mandats** :
  - **Checkout Mandate** : prouve au marchand que l'agent peut acheter *ce* panier ;
  - **Payment Mandate** : prouve au fournisseur, au réseau et au processeur que l'agent peut payer *ce* checkout ;
  - chacun existe en version **ouverte** (des contraintes) et **fermée** (une transaction précise). Les deux sont liés par le **hash du checkout JWT signé par le marchand**.
- **Format et signature** :
  - les mandats sont des **SD-JWT** (divulgation sélective, RFC 9901). Le `vct` est versionné (`mandate.payment.1`) ;
  - en mode *human present*, la Trusted Surface signe après le consentement ;
  - en mode *human not present*, l'utilisateur signe le mandat **ouvert**, qui contient un claim `cnf` avec la clé publique de l'agent, puis **l'agent signe lui-même le mandat fermé** avec sa clé ;
  - `exp` est recommandé « à la valeur minimale » ;
  - chaque type de contrainte doit définir son schéma, ses champs divulgables sélectivement et **son algorithme d'évaluation**, qui doit être déterministe.
- **Hypothèse de menace explicite** : « when either role is agentic, then **the Agent itself is a potential attacker** ». Anti-rejeu : « Shopping Agents MUST NOT present any subsequent open … Mandates without receiving a rejection receipt ». Les mandats et reçus servent de **preuve en cas de litige** (« what the user, and each role saw »).
- **Ce qui NE l'est PAS** :
  - le domaine se limite au **paiement**. Aucune notion de *catégorie de donnée personnelle*, de *finalité* au sens RGPD, ni de *question hors sujet* ;
  - la prompt injection n'est pas traitée en tant que telle ;
  - la rétention, les litiges et la répartition des responsabilités sont hors périmètre ;
  - v0.2 ne couvre que les paiements « pull » (cartes). Les virements temps réel et la monnaie numérique sont sur la feuille de route. [P] https://ap2-protocol.org/index.md
- **Ce qu'on en retient** : notre « mandat de divulgation » peut reprendre la grammaire d'AP2 : mandat ouvert signé par l'utilisateur sur une surface non agentique, clé de l'agent liée par `cnf`, contraintes évaluées par du code déterministe, SD-JWT, reçu signé. L'argument du pitch devient : **« AP2 pour les données, pas pour l'argent »**.

### 1.3 MCP (Model Context Protocol)

- **Ce que c'est** : relie une application LLM à des outils et données, pas deux agents entre eux. Donné à l'**Agentic AI Foundation (AAIF)** de la Linux Foundation le **2025-12-09**, avec goose et AGENTS.md. L'AAIF dépasse 300 membres en octobre 2026. [P] https://www.linuxfoundation.org/press/linux-foundation-announces-the-formation-of-the-agentic-ai-foundation · [P] https://www.linuxfoundation.org/press/agentic-ai-foundation-surpasses-300-members-in-less-than-one-year
- **Autorisation** :
  - spec 2025-11-25 : le serveur MCP est un **resource server OAuth 2.1**, avec métadonnées RFC 9728 obligatoires, PKCE S256 et Client ID Metadata Documents. [P] https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization
  - la version « latest » est désormais **2026-07-28** : sessions supprimées (chaque requête est autonome), RFC 8707 (Resource Indicators), RFC 9207 (vérification de l'émetteur), CIMD recommandé et DCR déprécié. [P] https://modelcontextprotocol.io/specification/latest · [S] https://workos.com/blog/mcp-2026-spec-agent-authentication (2026-06-18)
- **Ce qui NE l'est PAS** : « While **MCP itself cannot enforce these security principles at the protocol level**, implementors SHOULD… » [P] (page spec latest). Les descriptions d'outils sont « untrusted » : c'est l'attaque *tool poisoning* démontrée par Invariant Labs sur WhatsApp (avril 2025). [P] https://invariantlabs.ai/blog/whatsapp-mcp-exploited

### 1.4 Commerce agentique : ACP (Stripe/OpenAI), Visa TAP, UCP

- **ACP (Agentic Commerce Protocol)** : Stripe et OpenAI (Meta cité dans la doc Stripe). Les *Shared Payment Tokens* évitent d'exposer les identifiants de paiement. Dernière version de la spec datée du 2026-04-17. [P] https://docs.stripe.com/agentic-commerce/protocols/acp
  - Attention, l'**ancien ACP d'IBM** (Agent Communication Protocol) a fusionné dans A2A le 2025-08-29. [P] https://research.ibm.com/projects/agent-communication-protocol
- **Visa Trusted Agent Protocol** (2025-10-14) : identification des agents légitimes chez le marchand par HTTP Message Signatures et Web Bot Auth, conçu avec Cloudflare. [P] https://corporate.visa.com/en/sites/visa-perspectives/newsroom/visa-unveils-trusted-agent-protocol-for-ai-commerce.html
- **Ce qui manque** : tous ces protocoles portent sur l'**identité de l'agent et le paiement**, aucun sur la **divulgation de données de santé ou de véhicule**.

### 1.5 ANP (Agent Network Protocol)

- Spec ouverte d'origine communautaire chinoise : identité décentralisée `did:wba` (ANP-03), chiffrement de bout en bout HPKE (`anp.direct.e2ee.v2`), ensemble de spécifications ANP 1.2. Le livre blanc revendique la « minimum information disclosure ». [P] https://github.com/agent-network-protocol/AgentNetworkProtocol · [P] arXiv 2508.00007
- **Ce qui manque** : la confidentialité du transport est traitée, pas la **politique sur le contenu**. Ce que l'agent a le droit de dire n'est pas couvert.

### 1.6 NLWeb (Microsoft)

- Annoncé le **2025-05-19** (Build 2025) : chaque site devient un serveur MCP avec une méthode `ask`, et les réponses sont en JSON Schema.org. [P] https://news.microsoft.com/source/features/company-news/introducing-nlweb-bringing-conversational-interfaces-directly-to-the-web/
- **Intérêt pour nous** : il valide l'idée de réponses **structurées et typées** (Schema.org) plutôt que du texte libre. Il n'a pas de volet sécurité de la divulgation.

### 1.7 Passerelles d'agents : agentgateway (Linux Foundation / AAIF)

- Proxy en Rust pour MCP, A2A et LLM, avec **RBAC fin et moteur CEL** et politiques par outil. Donné à la LF le 2025-08-25, projet AAIF depuis le 2026-06-04. Environ 6 700 étoiles. [P] https://github.com/agentgateway/agentgateway · [P] https://agentgateway.dev/blog/2026-06-04-agentgateway-joins-aaif/
- **Ce qui manque** : la politique s'applique à **qui appelle quel outil**, pas à **quels champs de données sortent, pour quelle finalité, à quelle granularité**.

---

## 2. Identité et délégation des agents

### 2.1 IETF

| Document | Date | Statut | Ce qu'il apporte | Ce qu'il laisse ouvert |
|---|---|---|---|---|
| draft-oauth-ai-agents-on-behalf-of-user (Senarath, WSO2) | v00 mai 2025, v02 août 2025 | Individuel, **expiré** | Paramètre `requested_actor` et grant d'autorisation pour l'agent | Abandonné, une seule délégation directe [P] https://datatracker.ietf.org/doc/draft-oauth-ai-agents-on-behalf-of-user/ |
| **draft-chen-oauth-agent-authz-use-cases-05** | 2026-10-27 | Informational, OAuth | **Gap analysis complète** (voir ci-dessous) | Ne propose aucun protocole [P] https://www.ietf.org/ietf-ftp/internet-drafts/draft-chen-oauth-agent-authz-use-cases-05.html |
| **draft-ietf-wimse-aims-00** (Kasselman, Campbell, Parecki, OpenAI, AWS…) | 2026-09-15 | Document du WG WIMSE, Informational | Compose WIMSE, OAuth, SPIFFE et SSF : identifiant par agent, credentials courts, mTLS + WPT, jetons de transaction | **Hors périmètre** : « traduction d'une mission en exigences d'autorisation », format de politique, confirmation par l'utilisateur en cours d'exécution, absence de channel binding applicatif [P] https://datatracker.ietf.org/doc/html/draft-ietf-wimse-aims-00 |
| draft-klrc-aiagent-auth (00→03) | mars → juillet 2026 | Individuel | Authentification des agents sur WIMSE et OAuth, jetons de transaction | Statut de WG flou [P] https://www.ietf.org/archive/id/draft-klrc-aiagent-auth-03.html |
| **RFC 9901 SD-JWT** | nov. 2025 | Proposed Standard | Divulgation sélective dans un JWT | Brique, pas de politique [P] https://www.rfc-editor.org/info/rfc9901 |

**Les trous listés par draft-chen-05**, qui sont autant d'opportunités :
- **Intention** : « The AS has no standard mechanism to receive and validate this "intent" context ».
- **Délégation** : « OAuth only supports two-party delegation ». Il n'existe pas de chaîne utilisateur → A → B vérifiable.
- **Preuve d'approbation humaine** des paramètres précis : « The existing framework lacks a standard for generating or verifying such evidence ».
- **Contraintes préapprouvées** (plafonds, cibles) qui ne parviennent pas jusqu'au service qui les applique.
- **Révocation** par tâche, plutôt que jeton par jeton.
- **Data Subject** : aucune sémantique pour la personne dont on lit les données sans qu'elle soit celle qui autorise.
- **Identifiant d'audit transverse** pour suivre une même tâche à travers tous les sauts.
- **Confiance** entre organisations sans relation préalable.

### 2.2 OpenID Foundation

- **Livre blanc « Identity Management for Agentic AI »** (2025-10-07, arXiv 2510.25819) : SSO et OAuth suffisent pour les cas simples mais « craquent » avec l'autonomie. Il recommande des profils de standards existants plutôt que des systèmes propriétaires. [P] https://openid.net/new-whitepaper-tackles-ai-agent-identity-challenges/
- **AuthZEN Authorization API 1.0**, Final Specification (2026-01-12) : API standard **PEP ↔ PDP** de type sujet / action / ressource / contexte. Implémentée par Cerbos, AWS Verified Permissions et d'autres. [P] https://openid.net/authorization-api-1-0-final-specification-approved/ · spec : https://openid.net/specs/authorization-api-1_0.html
  - **Pour nous** : exposer notre moteur de décision (OPA) derrière une **interface AuthZEN** rend la passerelle interopérable, et c'est un argument sérieux pour le jury.
- **OpenID4VP 1.0**, Final : vote prévu du 24 juin au 1er juillet 2025. La date exacte d'approbation n'a pas été trouvée. C'est le protocole de présentation de justificatifs vérifiables utilisé par les portefeuilles d'identité. [P] https://openid.net/specs/openid-4-verifiable-presentations-1_0.html

### 2.3 Plateformes

- **Microsoft Entra Agent ID** est **généralement disponible** (page « What's new » mise à jour le 2026-11-17 ; date exacte de la GA non trouvée). Il fournit des identités d'agents (blueprints), des flux OBO (on-behalf-of) et autonomes, Conditional Access pour agents, CIMD pour les clients MCP et une Auth SDK en sidecar. [P] https://learn.microsoft.com/en-us/entra/agent-id/whats-new-agent-id
- **AWS Bedrock AgentCore Policy** : politiques **Cedar** évaluées hors de l'agent à la passerelle, refus par défaut, « forbid wins », modes LOG_ONLY / ENFORCE, rédaction possible en langage naturel. Date de lancement exacte non trouvée. [P] https://aws.amazon.com/blogs/security/why-policy-in-amazon-bedrock-agentcore-chose-cedar-for-securing-agentic-workflows/
- **Limite commune** : ce sont des outils **intra-entreprise**, pensés pour les agents d'un locataire Microsoft ou AWS vers ses propres outils. Rien n'est prévu pour l'agent personnel d'un particulier face à l'agent d'une autre organisation.

### 2.4 Startups d'identité agentique (financement et sort)

| Société | Ce qu'elle fait | Financement / issue | Source |
|---|---|---|---|
| **Keycard** | Jetons dynamiques limités à une tâche pour les agents | Sortie de l'ombre le 2025-10-21 avec 38 M$ (seed a16z + Boldstart, série A de 30 M$ menée par Acrew) | [S] https://www.securityweek.com/keycard-emerges-from-stealth-mode-with-38-million-in-funding/ |
| **Aembit** | IAM non humain, accès sans secret | Seed de 16,6 M$ (mars 2023), série A de 25 M$ (2024-09-12, Acrew) | [S] https://siliconangle.com/2024/09/12/aembit-raises-25m-tackle-non-human-identity-security-challenges/ |
| **Astrix** | Identités non humaines et agents | Série B de 45 M$ (Menlo ; date non vérifiée). **Rachat par Cisco** annoncé le 2026-05-04, finalisé le 2026-06-29 (montant non publié) | [P] https://blogs.cisco.com/news/cisco-announces-intent-to-acquire-astrix-security |
| **Natoma** | Passerelle MCP et contrôle d'accès des agents | Seed de 7 M$ (Greylock, Index ; date incertaine). **Rachat par Snowflake** annoncé le 2026-05-27 selon PitchBook (montant non trouvé) | [S] https://www.bankinfosecurity.com/snowflake-to-buy-startup-natoma-focused-on-ai-access-control-a-31808 |
| **Descope** | Agentic Identity Hub (v1 2025-04-22, v3.0 2026-10-15), autorisation MCP | Extension de seed de 35 M$ (sept. 2025), **88 M$ au total** | [P] https://www.descope.com/press-release/agentic-identity-hub-3 · [S] https://www.securityweek.com/descope-raises-35-million-in-seed-round-extension/ |
| **Oasis Security** | Identités non humaines | Série B de 120 M$ (mars 2026). **Rachat par Cyera pour 1 Md$** (2026-07-28, prix confirmé à CRN) | [S] https://dealroom.co/news/141620-cyera-to-buy-oasis-security-for-1b-to-secure-ai-agents/ |
| **Permiso** | Détection d'identités compromises, agents, sandbox « SandyClaw » | **Rachat par Okta pour un peu moins de 200 M$** selon une source TechCrunch (2026-07-30) | [S] https://techcrunch.com/2026/07/30/okta-buys-ai-security-startup-permiso-source-says-for-about-200m/ |
| **SGNL** | Autorisation dynamique | **Rachat par CrowdStrike pour 740 M$** en numéraire (janvier 2026 environ) | [S] https://www.securityweek.com/crowdstrike-to-buy-identity-security-firm-sgnl-for-740-million-in-cash/ |
| **Entro** | Identités non humaines | **Rachat par SailPoint**, ~200 M$ rapportés (juin 2026) | [S] https://siliconangle.com/2026/06/15/sailpoint-acquires-ai-agent-security-startup-entro-reported-200m/ |
| **CyberArk** | Identité privilégiée, y compris machines et agents | **Rachat par Palo Alto (~25 Md$)**, finalisé le 2026-02-11 | [P] https://paloaltonetworks.com/company/press/2026/palo-alto-networks-completes-acquisition-of-cyberark-to-secure-the-ai-era |
| **Mintive** | Identité d'agents | Seed de 7 M$ (Cowboy Ventures ; Jeff Dean et Karpathy en business angels), 2026-10-29 | [S] https://techcrunch.com/2026/10/29/agent-identity-startup-mintive-lands-cowboy-ventures-coatue-angels-jeff-dean-andrej-karpathy/ |

**Ce que la liste révèle** : l'identité des agents est devenue une **catégorie d'acquisition** (plus de 2 Md$ de rachats en 2026 sur les seules lignes ci-dessus, sans CyberArk). Mais tous ces acteurs répondent à la question « **qui** est cet agent et à quoi a-t-il accès ? ». Aucun ne répond à « **qu'a-t-il le droit de dire, à qui, pour quelle finalité, et avec quelle preuve ?** ».

---

## 3. Défenses contre la prompt injection « par conception »

### 3.1 Les principes fondateurs

- **Dual LLM**, Simon Willison (2023-04-25) : un LLM **privilégié**, qui a les outils mais ne voit jamais le contenu non fiable, et un LLM **en quarantaine**, sans outils, qui traite ce contenu. « Unfiltered content output by the Quarantined LLM is never forwarded on to the Privileged LLM ». [P] https://simonwillison.net/2023/Apr/25/dual-llm-pattern/
- **« Lethal trifecta »**, Willison (2025-06-16) : la fuite devient possible dès qu'on réunit « access to your private data » + « exposure to untrusted content » + « the ability to externally communicate ». [P] https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/
  - **Notre scénario réunit les trois par construction.** L'agent utilisateur a les données, il reçoit les questions de l'assureur, qui sont du contenu non fiable, et il répond à l'extérieur. C'est pour cela qu'il faut casser le trio par l'architecture.
- **« Agents Rule of Two »**, Meta (2025-10-31) : dans une session, un agent ne doit cumuler que deux propriétés parmi [A] « process untrustworthy inputs », [B] « access to sensitive systems or private data » et [C] « change state or communicate externally ». [P] https://ai.meta.com/blog/practical-ai-agent-security/

### 3.2 Architectures publiées

| Travail | Date | Idée | Résolu | Non résolu |
|---|---|---|---|---|
| **CaMeL**, Debenedetti, Shumailov, Carlini et al. (Google DeepMind, ETH), arXiv 2503.18813 | v1 2025-03-24, v2 2025-06-24 | Le LLM privilégié écrit un **programme** à partir de la requête de confiance. Un interpréteur Python suit la **provenance** de chaque valeur et applique des **capabilities** à chaque appel d'outil | **77 %** des tâches AgentDojo avec sécurité prouvable, contre 84 % sans défense (abstract v2) | Les politiques sont écrites à la main. Un seul agent : rien n'est prévu pour un dialogue multi-tours entre organisations. Le canal latéral par les décisions de flux de contrôle reste reconnu. [P] https://arxiv.org/abs/2503.18813 · code : https://github.com/google-research/camel-prompt-injection |
| **Design Patterns for Securing LLM Agents against Prompt Injections**, Beurer-Kellner et al. (Invariant, IBM, EPFL, ETH, Google), arXiv 2506.08837 | 2025-06-10 → v3 2025-06-27 | **6 patrons** : action-selector, plan-then-execute, map-reduce, dual LLM, code-then-execute (type CaMeL), minimisation du contexte. 10 études de cas | Un catalogue de compromis sécurité / utilité | Pas de patron pour **deux agents de deux propriétaires différents**. [P] https://arxiv.org/abs/2506.08837 |
| **FIDES**, Costa, Köpf, Paverd, Russinovich et al. (Microsoft), arXiv 2505.23643 | v1 2025-05-29, v2 2025-09-03 ; poster NeurIPS 2026 | Planificateur à **étiquettes de confidentialité et d'intégrité**, application déterministe, primitives pour **masquer sélectivement** des variables | Élargit les tâches sûres dans AgentDojo. **Livré** en expérimental dans `agent-framework-core` (Python) | Le flux d'information reste interne à un agent ; il n'y a pas de politique négociée entre deux parties. [P] https://arxiv.org/abs/2505.23643 · https://learn.microsoft.com/agent-framework/agents/security |
| **Firewalls to Secure Dynamic LLM Agentic Networks**, Abdelnabi, Gomaa, Bagdasarian, Kristensson, Shokri, arXiv 2502.01822 | v1 2025-02-03 → v7 2026-06-23 ; **TMLR 2026** | **C'est notre problème exact.** Un pare-feu « Language Converter » convertit les messages entrants en **champs structurés validés** (suppression de la persuasion, de l'urgence et des instructions cachées). Un pare-feu « **Data Abstraction** » ajuste la **granularité** des données sortantes à la tâche. Les règles sont apprises à partir de démonstrations | Sur les 864 attaques de ConVerse, la réussite des attaques sur la vie privée passe de 84 % à 10 % et sur la sécurité de 60 % à 3 % (GPT-5) | Les règles sont **apprises**, pas signées par l'utilisateur. Il n'y a ni identité, ni mandat cryptographique, ni preuve de divulgation, ni code exécuté chez l'utilisateur. [P] https://arxiv.org/abs/2502.01822 · code : https://github.com/microsoft/Firewalled-Agentic-Networks |
| **AirGapAgent**, Bagdasarian, Ramage et al., arXiv 2405.05175 | CCS 2024 | Fondé sur l'**intégrité contextuelle** : un minimiseur ne fournit à l'agent conversationnel que les données nécessaires à la tâche | Une attaque de détournement de contexte en une requête fait chuter la protection d'un agent Gemini Ultra de 94 % à 45 % ; l'agent AirGap reste à **97 %** | Le minimiseur est lui-même un LLM ; il n'y a pas de couche cryptographique. [P] https://arxiv.org/abs/2405.05175 |
| **Conseca**, Tsai et Bagdasarian, arXiv 2501.17070 | HotOS 2025 | Une **politique générée par tâche** à partir du seul contexte de confiance, puis **appliquée de façon déterministe** | Le contenu de l'adversaire ne peut pas réécrire la politique | Prototype pour un agent informatique Linux, sans dimension inter-organisations. [P] https://arxiv.org/abs/2501.17070 |
| **The Attacker Moves Second**, Nasr, Carlini, Tramèr et al., arXiv 2510.09023 | 2025-10-10 ; **USENIX Security 2026** | Attaques **adaptatives** contre 12 défenses (filtres, classifieurs, entraînement adversarial) | **Toutes contournées**, avec 71 à 100 % de succès ; le red-teaming humain passe partout | **La preuve que les guardrails par détection ne sont pas un contrôle de sécurité.** [P] https://arxiv.org/abs/2510.09023 |

### 3.3 Benchmarks utiles pour une démonstration chiffrée

- **Injection** :
  - **AgentDojo** (ETH + Invariant, NeurIPS 2024 D&B, arXiv 2406.13352) : 97 tâches utilisateur, environnement à états. Dépôt d'environ 1 100 étoiles. [P] https://github.com/ethz-spylab/agentdojo
  - **InjecAgent** (Zhan et al., Findings ACL 2024, arXiv 2403.02691) : 1 054 cas de test. Un agent GPT-4 en ReAct est vulnérable dans 24 % des cas. [P] https://arxiv.org/abs/2403.02691
- **Vie privée et intégrité contextuelle** :
  - **ConfAIde** (Mireshghallah et al., ICLR 2024, arXiv 2310.17884). [P]
  - **PrivacyLens** (Shao et al., arXiv 2409.00138) : 493 graines. [P]
  - **ConVerse** (Gomaa, Salem, Abdelnabi ; arXiv 2511.05359, 2025-11-07 ; **Findings EACL 2026**) : **domaines Travel, Real Estate et Insurance**, 12 profils, 864 attaques (611 vie privée, 253 sécurité). Les attaques sur la vie privée réussissent **jusqu'à 88 %** du temps, les brèches de sécurité jusqu'à 60 %, et « stronger models leaking more ». [P] https://arxiv.org/abs/2511.05359 · code : https://github.com/amrgomaaelhady/ConVerse
  - **AgentLeak** (arXiv 2602.11510, 2026-02-12) : 1 000 scénarios (santé, finance, juridique, entreprise). **68,8 % de fuite dans les messages inter-agents** contre 27,2 % dans les sorties finales : un audit limité aux sorties rate 41,7 % des violations. [P] https://arxiv.org/abs/2602.11510
  - **SovereignNegotiation-Bench** (arXiv 2607.02814, v2 2026-10-01) : agents personnels qui négocient sous mandat, avec 1 764 scénarios. Selon le modèle, l'agent suit des instructions injectées par la contrepartie dans **5 à 57 %** des épisodes, partage sans l'approbation requise dans 2 à 23 % des cas, et 48 % des accords violent au moins un devoir. [P] https://arxiv.org/abs/2607.02814
  - **MAGPIE** (arXiv 2510.15186) et **CalBench** (arXiv 2605.09823) : négociation multi-agents et vie privée (repérés par recherche, non ouverts en détail).
- **À retenir pour le pitch** : rejouer **le domaine Insurance de ConVerse** contre notre passerelle donne un chiffre « avant / après » sur un benchmark publié et revu par les pairs, et non sur nos propres attaques.

---

## 4. Guardrails et pare-feux pour agents : produits, rachats, levées

### 4.1 Outils ouverts

- **Meta LlamaFirewall** (arXiv 2505.03574, 2025-05-06) : PromptGuard 2 (classifieur de 86M ou 22M paramètres), **AlignmentCheck** (audit du raisonnement de l'agent par un LLM) et **CodeShield** (analyse statique du code généré, 8 langages). Selon DeepLearning.AI, la réussite des attaques passe de 17,6 % à 1,7 % sur AgentDojo (chiffre non vérifié dans le papier). Dépôt `meta-llama/PurpleLlama` actif. [P] https://arxiv.org/abs/2505.03574
- **NVIDIA NeMo Guardrails** : rails programmables (Colang). Dépôt `NVIDIA-NeMo/Guardrails` (~7 700 étoiles), actif le 2026-12-06. [P] https://github.com/NVIDIA-NeMo/Guardrails
- **Protect AI LLM Guard** : **dépôt archivé** (`protectai/llm-guard`, archived=true au 2026-12-07). [P]
- **Invariant Guardrails** : règles sur les traces d'agents. Dépôt `invariantlabs-ai/invariant`, dernier push le 2026-01-12. Invariant a été racheté par Snyk. [P]
- **Limite commune** : ce sont des **détecteurs**, que l'adaptatif contourne (voir 3.2). Ils servent à **journaliser** et **alerter**, pas à garantir.

### 4.2 Rachats dans la sécurité de l'IA et des agents (2024–2026)

| Date | Acheteur | Cible | Montant | Fiabilité du montant |
|---|---|---|---|---|
| sept. 2024 | Cisco | Robust Intelligence | ~400 M$ (rapporté) ; ~500 M$ (estimation Forrester) | [S], sources divergentes |
| 2025-06-24 | Snyk | Invariant Labs | non divulgué | [P] https://snyk.io/fr/news/snyk-acquires-invariant-labs-to-accelerate-agentic-ai-security-innovation/ |
| 2025-07-22 (finalisé) | Palo Alto Networks | Protect AI (→ Prisma AIRS) | **non divulgué, non trouvé** | [P] https://www.paloaltonetworks.com/company/press/2025/palo-alto-networks-completes-acquisition-of-protect-ai |
| 2025-08-05 | SentinelOne | Prompt Security | 250–300 M$ selon Globes | [S] SiliconANGLE |
| sept. 2025 | F5 | CalypsoAI | 180 M$ | [S] https://www.securityweek.com/f5-to-acquire-calypsoai-for-180-million/ |
| 2025-09-16 | Check Point | **Lakera** | ~300 M$ selon Globes (non officiel) | [P] https://www.checkpoint.com/press-releases/check-point-acquires-lakera/ + [S] |
| 2025-09-16 | CrowdStrike | Pangea | ~260 M$ (WSJ) | [P] https://ir.crowdstrike.com/news-releases/news-release-details/crowdstrike-acquire-pangea-secure-every-layer-enterprise-ai + [S] |
| 2025-11-03 | Zscaler | SPLX (red teaming IA) | non divulgué | [P] https://ir.zscaler.com/node/15336 |
| janv. 2026 (env.) | CrowdStrike | SGNL | 740 M$ | [S] |
| 2026-02-11 (finalisé) | Palo Alto Networks | CyberArk | ~25 Md$ | [P] |
| 2026-03-09 | **OpenAI** | Promptfoo | non divulgué (valorisée 86 M$ en juillet 2025 selon PitchBook) | [S] https://techcrunch.com/2026/03/09/openai-acquires-promptfoo-to-secure-its-ai-agents/ |
| 2026-05-04 | Cisco | Astrix | non publié | [P] |
| 2026-05-27 | Snowflake | Natoma | non trouvé | [S] |
| juin 2026 | SailPoint | Entro | ~200 M$ (rapporté) | [S] |
| 2026-07-28 | Cyera | Oasis Security | **1 Md$** | [S] (confirmé à CRN) |
| 2026-07-30 | Okta | Permiso | < 200 M$ (source TechCrunch) | [S] |
| **2026-12-03/04** | **F5** | **Zenity** (sécurité des agents) | **~700 M$** (prime d'environ 200 M$ sur la dernière valorisation selon CTech) | [S] https://siliconangle.com/2026/12/04/f5-to-acquire-ai-agent-security-specialist-zenity-for-700m/ |

Non trouvé : rachat d'Aim Security par Cato Networks (aucune source).

### 4.3 Levées notables (indépendants)

| Société | Levée | Date | Source |
|---|---|---|---|
| Noma Security | Série B de 100 M$ (Evolution Equity) ; ~132 M$ au total | 2025-07-31 | [S] https://siliconangle.com/2025/07/31/ai-security-startup-noma-security-closes-100m-funding-round/ |
| HiddenLayer | Série A de 50 M$ (M12, Moore), puis **série B de 100 M$** (Delta-v) ; ~156 M$ au total | 2023-09 puis 2026-09-02 | [S] https://siliconangle.com/2026/09/02/hiddenlayer-raises-100m-and-huskeys-27m-for-ai-security/ |
| Zenity (avant rachat) | Série C de 125 M$ (Norwest) ; ~185 M$ au total | 2026-08 | [S] |
| E2B (sandbox) | Série A de 21 M$ (Insight) | 2025-07 | [P] https://e2b.dev/blog/series-a |
| Lasso Security | 14,5 M$ au total selon CB Insights | — | [S] |

**Lecture pour les investisseurs** : en 18 mois, les grands acteurs de la cybersécurité (Palo Alto, CrowdStrike, Check Point, SentinelOne, Cisco, Zscaler, F5, Okta, SailPoint, Snowflake) **ont tous acheté** une brique de sécurité de l'IA ou d'identité d'agent. La sortie par rachat se situe typiquement **entre 180 M$ et 1 Md$**. Le segment le plus récent, **la sécurité des agents eux-mêmes** (Zenity à ~700 M$), se valorise au-dessus des simples filtres de prompt (CalypsoAI à 180 M$).

---

## 5. Sandbox pour le code produit par les agents

| Solution | Isolation | Statut | Ce qui manque pour notre cas |
|---|---|---|---|
| **E2B** | microVM **Firecracker** par session (noyau invité séparé) | Série A de 21 M$ (2025-07). Plus d'un milliard de démarrages de sandbox en 2026 et 94 entreprises du Fortune 100 inscrites selon l'entreprise. Dépôt de ~15 000 étoiles | Service cloud Linux : le code part chez E2B, **pas chez l'utilisateur**. [P] https://e2b.dev/blog/series-a |
| **Microsoft Wassette** | Composants **Wasm** (wasmtime) servis en outils MCP, **refus par défaut**, permissions par composant (fichiers, réseau, variables d'environnement) | Annoncé le 2025-08-06, ~1 000 étoiles, actif | Protège l'hôte, mais **ne contrôle pas ce que le composant renvoie**. Récupérer des composants depuis un registre OCI reste une surface de chaîne d'approvisionnement (FAQ). [P] https://opensource.microsoft.com/blog/2025/08/06/introducing-wassette-webassembly-based-tools-for-ai-agents/ |
| **Pyodide / Wasm dans le navigateur** | Bac à sable du navigateur | Billet NVIDIA « Sandboxing Agentic AI Workflows with WebAssembly » ; guide « Practical Security Guidance… » du 2026-01-30 | Dépendances limitées. [P] https://developer.nvidia.com/blog/sandboxing-agentic-ai-workflows-with-webassembly/ |
| **Cloudflare Code Mode** | Les outils MCP deviennent une API TypeScript ; le code généré tourne dans un isolate Worker, sans API Node ni identifiants hôte | SDK v0.2.1 (2026-03-17). Cloudflare annonce −81 % de tokens (chiffre du vendeur) | Lié à Cloudflare. [P] https://blog.cloudflare.com/code-mode/ |
| **gVisor / Firecracker** | Noyau en espace utilisateur / microVM | Matures | Linux uniquement (écartés pour une démo sur Mac). |
| **OpenMined PySyft** | **« Le code vient aux données »** : le chercheur soumet une fonction, le propriétaire des données **la relit et l'approuve**, seul le résultat ressort | Open source, actif | L'approbation est humaine et manuelle. Non conçu pour des agents ni pour du temps réel. [P] https://docs.openmined.org/ |

**Le trou** : la sandbox protège **la machine** contre le code. Elle ne protège pas **la donnée** contre un code autorisé qui l'encoderait dans sa sortie. Il faut deux contrôles de plus : **un schéma de sortie déclassifié** (le module ne peut renvoyer qu'un montant et une catégorie, par exemple) et **un budget d'appels**. PySyft le fait avec un humain dans la boucle. Personne ne le fait automatiquement pour un module envoyé par l'agent d'un tiers.

---

## 6. Projets open source et de hackathon proches

| Projet | Date | Ce qu'il fait | Ce qui manque |
|---|---|---|---|
| **ChristosTh/secure-a2a** (MIT, 1 étoile) | créé le 2026-11-25 | **Le plus proche** : A2A entre **assistants personnels** de personnes différentes, signature **Ed25519** de chaque requête et réponse, anti-rejeu, appairage par empreinte, **approbation humaine de chaque réponse**, injection traitée comme donnée non fiable, rédacteur isolé sans outils, modèle de menace, propositions de contributions à la spec A2A | Pas de mandat par finalité ni de catalogue typé, pas de minimisation par champ, pas de sandbox, et l'humain approuve tout (ça ne passe pas à l'échelle). [P] https://github.com/ChristosTh/secure-a2a |
| **pipelab-org/pipelock** (Apache-2.0, ~1 040 étoiles) | 2026-02 | Pare-feu de sortie d'agents qui analyse HTTP, MCP, **A2A** et WebSocket (exfiltration, SSRF, injection) et émet des **reçus d'action signés par le médiateur** | Détection côté entreprise, sans délégation par l'utilisateur ni minimisation sémantique. [P] https://github.com/pipelab-org/pipelock |
| **GateX** (SumitShinde0702/AgentixPlayground) | 2026-08 | Projet de hackathon (StraitsX AgentiX) : politique en plan de contrôle, identité Ed25519, **isolation type CaMeL**, cartes à usage unique, reçus d'audit scellés | Paiement uniquement. [P] https://github.com/SumitShinde0702/AgentixPlayground |
| **AMEP** (stafordtituss/amep) | 2026-11-17 | Spec ouverte : « proving that AI agent actions stayed within delegated authority » | Spec seule. [P] https://github.com/stafordtituss/amep |
| **project-amos** (g2nnyS) | 2026-10 | « Agent Mandate & Oversight System », politique déterministe et supervision auditable | Mono-organisation. [P] https://github.com/g2nnyS/project-amos |
| **o1100/Agent-Consent-Protocol** | 2026-01 | Protocole de consentement (sans description) | Non évalué. [P] |
| **tianqixinxi/agent-conn** | 2026-07 | Canaux A2A chiffrés de bout en bout, invitations, portes d'approbation | Pas de politique sur le contenu. [P] |
| **kexi/privacy-gateway** | 2026-08 | Passerelle publique devant un agent « Core » privé en A2A ; catégories retenues par défaut | 0 étoile, peu documenté. [P] https://github.com/kexi/privacy-gateway |
| Devpost | — | Aucun projet trouvé qui combine A2A, mandat signé et vie privée. Le plus proche : « The Auth0 Blueprint for Agentic AI » (jetons à portée limitée). [P] https://devpost.com/software/the-auth0-blueprint-for-agentic-ai | — |

**Lecture** : l'idée « signer les échanges entre agents » est **en train de devenir banale** (secure-a2a date de 12 jours). Signature et mTLS ne suffiront donc pas à se distinguer. La différenciation doit venir de **ce qui sort** (minimisation, finalité, preuve) et de **ce qui s'exécute** (le code chez l'utilisateur).

---

## 7. Marché et cadres de référence

- **Gartner, « Securing AI »** (communiqué du 2026-08-26 ; la page Gartner répond 403 à l'outil, chiffres repris par IT Brief et CRN Asia) : **2,835 Md$ en 2026, 4,783 Md$ en 2027 (+68,7 %), ~7,7 Md$ en 2028**. Le segment « AI usage control » croît le plus vite (+73 %). [P] https://www.gartner.com/en/newsroom/press-releases/2026-08-26-gartner-forecasts-the-market-for-securing-ai-will-reach-almost-5-billion-in-2027 · [S] https://itbrief.com.au/story/gartner-sees-securing-ai-market-hit-usd-4-8bn-in-2027
- **Gartner, « Guardian agents »** (2025-06-11) : au moins 10 à 15 % du marché de l'IA agentique en 2030. [P] https://www.gartner.com/en/newsroom/press-releases/2025-06-11-gartner-predicts-that-guardian-agents-will-capture-10-15-percent-of-the-agentic-ai-market-by-2030
  - Une reprise de presse du Market Guide de février 2026 cite **5 à 7 % des dépenses agentiques** consacrées aux guardian agents en 2028 [S], non vérifié dans le rapport.
- **Gartner** (2026-04-09) : en 2028, 25 % des applications d'IA générative d'entreprise subiront au moins 5 incidents de sécurité mineurs par an, contre 9 % en 2025. [P] (titre du communiqué)
- **OWASP Top 10 for Agentic Applications 2026** (publié le **2025-12-09**) [P] https://genai.owasp.org/2025/12/09/owasp-top-10-for-agentic-applications-the-benchmark-for-agentic-security-in-the-age-of-autonomous-ai/ :
  - la liste : ASI01 Agent Goal Hijack · ASI02 Tool Misuse · ASI03 Identity & Privilege Abuse · ASI04 Supply Chain · **ASI05 Unexpected Code Execution** · ASI06 Memory & Context Poisoning · **ASI07 Insecure Inter-Agent Communication** · ASI08 Cascading Failures · ASI09 Human-Agent Trust Exploitation · ASI10 Rogue Agents ;
  - **les mitigations d'ASI07**, qu'on peut cocher une par une en démo [P] https://genai.owasp.org/agentic-applications-2026/asi07-insecure-inter-agent-communication/ :
    - authentification mutuelle et identifiants par agent ;
    - « Digitally sign messages, hash both payload and context » ;
    - nonces et horodatages liés à la fenêtre de la tâche ;
    - rejet des downgrades et des schémas inconnus ;
    - « Require signed agent cards » ;
    - « **Use versioned, typed message schemas with explicit per-message audiences** ».

---

## 8. Tableau de concurrence

| Qui | Quoi | Financement / issue | Ce qui manque pour le défi SpotReality |
|---|---|---|---|
| A2A (LF) | Transport, Agent Cards signées, mTLS, OAuth | Standard, plus de 150 organisations | Autorisation, finalité, minimisation : laissées à l'implémenteur |
| AP2 (Google → FIDO) | Mandats SD-JWT signés pour le paiement | Standard | Aucune donnée personnelle hors paiement ; injection non traitée |
| MCP (AAIF) | OAuth 2.1 agent → outil | Standard | « cannot enforce… at the protocol level » ; ne relie pas deux agents |
| agentgateway | Proxy MCP/A2A, RBAC et CEL | Open source (LF) | Politique au niveau de l'outil, pas du champ ni de la finalité |
| Entra Agent ID / AgentCore Policy | Identité d'agent, OBO, Cedar | Microsoft / AWS | Intra-locataire ; aucun scénario particulier ↔ organisation tierce |
| Keycard, Aembit, Descope | Jetons limités à une tâche pour les agents | 38 M$ / ~45 M$ / 88 M$ | « Qui accède », pas « ce qui est dit » ; pas de reçu de divulgation |
| Astrix, Oasis, Permiso, Natoma, SGNL, Entro | Identités non humaines | Rachetés (Cisco, Cyera 1 Md$, Okta, Snowflake, CrowdStrike 740 M$, SailPoint) | Gouvernance d'entreprise, pas de délégation par un particulier |
| Lakera, Prompt Security, Protect AI, Pangea, CalypsoAI | Filtres de prompt et de réponse | Rachetés (≈180–300 M$) | Détection contournable (« Attacker Moves Second ») |
| **Zenity** | Posture et application à l'exécution pour les agents d'entreprise | → F5, ~700 M$ (déc. 2026) | Agents internes ; aucune négociation entre organisations |
| Noma, HiddenLayer | Sécurité des modèles et agents à l'exécution | 100 M$ (B) chacun | Idem |
| LlamaFirewall, NeMo Guardrails | Guardrails open source | Meta / NVIDIA | Idem ; aucune notion de mandat |
| CaMeL, FIDES | Flux d'information, capabilities | Recherche (FIDES livré en expérimental) | Mono-agent ; politiques écrites à la main |
| Pare-feux d'Abdelnabi et al. | Entrée typée et abstraction des données entre agents | Recherche (TMLR 2026) | Règles apprises, sans signature ni identité ni reçu |
| E2B, Wassette, Code Mode | Sandbox de code | E2B 21 M$ (A) | Protège l'hôte, pas la donnée ; pas de « code chez l'utilisateur » inter-organisations |
| secure-a2a, pipelock, GateX, AMEP | Open source A2A signé, pare-feu de sortie, mandats | Communautaires | Morceaux séparés ; personne n'assemble délégation + minimisation + code chez l'utilisateur + reçu |

---

## 9. Ce qui distinguerait un projet de hackathon (les trous les plus visibles)

1. **Le côté du particulier est vide.** Toute l'offre (Zenity, Noma, Entra, AgentCore, Astrix…) protège *l'entreprise contre ses agents*. Personne ne protège *l'utilisateur dont l'agent personnel parle à l'agent d'une autre organisation*. C'est précisément la question de SpotReality.
2. **« Qu'a-t-il le droit de dire ? » n'est standardisé nulle part.** A2A dit seulement « avoid… unnecessarily sensitive information ». L'IETF reconnaît qu'il n'existe ni sémantique « data subject », ni chemin pour l'intention, ni contraintes de bout en bout.
3. **La granularité.** Tout le monde raisonne en « tout ou rien ». Seuls Abdelnabi et al. ajustent le **niveau de détail** (« accident il y a moins de 30 jours » au lieu de la date exacte), et ils le font avec des règles apprises, pas signées. AgentSocialBench (arXiv 2604.01487, résumé seulement) montre même que demander au LLM d'abstraire peut **augmenter** la fuite : il faut une abstraction **déterministe**.
4. **La preuve de divulgation.** AP2 et Verifiable Intent produisent une preuve **pour les paiements**. Rien d'équivalent n'existe pour « voici exactement ce que mon agent a révélé à l'assureur, sous quel mandat », alors que l'IETF liste justement la « preuve d'approbation » et « l'identifiant d'audit transverse » comme manquants.
5. **Le canal inter-agents est le plus fuyard et le moins contrôlé** (68,8 % dans AgentLeak). Les guardrails regardent les entrées et les sorties de l'utilisateur, pas le dialogue entre machines.
6. **Le consentement en cours d'exécution.** WIMSE AIMS et draft-chen le classent comme non résolu. A2A n'a pas d'état standard pour lui ; `USER_CONSENT_REQUIRED` n'est qu'une proposition académique.
7. **« Le code vient aux données » entre organisations.** Les sandboxes protègent l'hôte. Personne ne combine module Wasm de l'assureur, schéma de sortie déclassifié et reçu signé.
8. **La confiance doit aller dans les deux sens.** L'assureur a aussi besoin que les données soient **authentiques**, sinon l'agent peut halluciner ou frauder. Les justificatifs vérifiables (SD-JWT RFC 9901, OpenID4VP) existent, mais personne ne les relie à un dialogue entre agents.
9. **Une mesure crédible.** Les produits affichent des chiffres maison. Rejouer un **benchmark publié dont un domaine est l'assurance** (ConVerse) donnerait au jury un « avant / après » vérifiable.

---

## 10. Six idées de projet différentes

Chacune peut tenir seule ou se greffer sur le socle déjà décidé (A2A, mTLS, OPA). Elles visent des trous différents.

### Idée 1 : « Le pare-feu à granularité » (abstraction déterministe des réponses)
- **Trous visés** : n° 3 et 5.
- **Principe** : chaque élément du catalogue a des **niveaux de détail** déclarés : `date_accident` → {exacte, semaine, « < 30 jours », booléen}, `historique_soins` → {comptes rendus, liste de codes, « traité oui/non »}. Le mandat fixe le niveau maximal par destinataire et par finalité. La passerelle **calcule** la réponse au niveau autorisé, sans LLM.
- **Démo** : la même question de l'assureur reçoit des réponses de plus en plus floues quand le mandat se resserre. On montre ensuite le chiffre de fuite sur le domaine *Insurance* de ConVerse, avant et après.
- **Pourquoi c'est neuf** : Abdelnabi et al. le font par apprentissage, sans signature. Ici, l'abstraction est **signée par l'utilisateur et vérifiable**.

### Idée 2 : « Reçus de divulgation » (le Verifiable Intent des données)
- **Trous visés** : n° 4 et 6.
- **Principe** : chaque réponse sortante produit un **reçu SD-JWT** contre-signé par les deux passerelles : hash du mandat, champs divulgués et niveau, hash de la question, horodatage, identifiant de tâche transverse. Les reçus sont chaînés dans un journal append-only que l'utilisateur consulte. La révocation par tâche coupe tous les jetons dérivés.
- **Démo** : l'utilisateur ouvre son « relevé de divulgation » comme un relevé bancaire, conteste une ligne, et révoque la tâche en un clic : l'assureur reçoit 403 à la requête suivante.
- **Pourquoi c'est neuf** : AP2 et Verifiable Intent le font pour le paiement. Personne ne le fait pour la donnée, et c'est précisément le trou « proof of execution / audit id » de l'IETF.

### Idée 3 : « Le code vient aux données, et seul un nombre repart »
- **Trous visés** : n° 7, ASI05.
- **Principe** : l'assureur n'obtient pas l'historique de soins. Il envoie un **module Wasm signé** (estimation de l'indemnité) avec un **manifeste** : entrées demandées, **schéma de sortie** (montant borné et catégorie), budget CPU et mémoire. Le module tourne chez l'utilisateur (wasmtime, refus par défaut, pas de réseau). La sortie est validée contre le schéma, avec un bruit ou un arrondi éventuel, puis signée.
- **Démo** : le module honnête renvoie « 3 200 € ». Le module piégé tente d'encoder les diagnostics dans des décimales, ou d'ouvrir une socket : rejet par le schéma ou par la sandbox, et c'est visible à l'écran.
- **Pourquoi c'est neuf** : PySyft le fait avec un humain et sans agents ; Wassette ne contrôle pas la sortie.

### Idée 4 : « Compilateur d'intention » (de la phrase au mandat, vérifié par diff)
- **Trous visés** : n° 2 et 6, et la lacune « mission → autorisation » d'AIMS.
- **Principe** : l'utilisateur dit « partage avec l'assureur ce qu'il faut pour l'accident de mardi ». Un LLM **qui ne voit que le contexte de confiance** (comme Conseca) propose un mandat. Le système l'affiche comme un **diff lisible** (« + historique de soins depuis le 01/12, niveau "codes" » / « − banque, − e-mails »). L'utilisateur valide sur une surface non agentique (comme la Trusted Surface d'AP2). En cours de conversation, toute demande hors mandat déclenche un **consentement incrémental**, soit un nouvel état de tâche A2A.
- **Démo** : l'assureur demande le relevé de compte : le téléphone de l'utilisateur vibre, il voit « l'assureur demande : relevé bancaire, finalité : franchise », et il refuse.
- **Pourquoi c'est neuf** : c'est l'un des trous déclarés hors périmètre par l'IETF, et la proposition `USER_CONSENT_REQUIRED` n'a jamais été implémentée en A2A v1.

### Idée 5 : « Faits signés à la source » (la confiance dans l'autre sens)
- **Trou visé** : n° 8.
- **Principe** : l'agent utilisateur se comporte comme un **portefeuille**. Les faits viennent signés par leurs émetteurs : l'hôpital (SD-JWT « soins le 03/12, codes X ») et le constructeur ou la boîte noire du véhicule (« choc frontal à 42 km/h »). L'agent ne peut ni inventer ni modifier : il **présente** (de type OpenID4VP) avec divulgation sélective. L'assureur vérifie les signatures **sans faire confiance à l'agent**.
- **Démo** : on injecte un « jailbreak » qui pousse l'agent utilisateur à gonfler le préjudice : la signature casse, l'assureur rejette. Côté utilisateur, l'assureur ne voit que les champs divulgués.
- **Pourquoi c'est neuf** : les standards existent (RFC 9901, OpenID4VP 1.0), mais personne ne les a branchés dans un dialogue entre agents. **Argument commercial direct pour l'assureur : la réduction de la fraude.**

### Idée 6 : « Banc de crash-test » pour agents (le « Euro NCAP » de la confidentialité)
- **Trous visés** : n° 5 et 9.
- **Principe** : un harnais qui branche n'importe quel agent A2A face à un **assureur adversarial scripté**. Il rejoue ConVerse (Insurance), des injections inspirées d'AgentDojo et des tactiques de SovereignNegotiation-Bench. Il mesure la fuite **dans le canal inter-agents** (et pas seulement en sortie, comme le recommande AgentLeak), puis délivre une **note** et un badge signé dans l'Agent Card (extension A2A).
- **Démo** : trois agents passent le test en direct (LLM nu, LLM avec guardrail, notre passerelle) et le tableau des scores s'affiche.
- **Pourquoi c'est neuf** : les benchmarks existent, mais pas de **certification exploitable dans le protocole**. C'est aussi un produit B2B que SpotReality pourrait vendre aux assureurs pour qualifier les agents tiers.

---

## Annexe : à vérifier avant de citer dans le pitch

- Le montant du rachat de Protect AI par Palo Alto : **non trouvé**. Ne pas citer de chiffre.
- Le chiffre « 77 % » de CaMeL vient de l'abstract v2. Le chiffre de la v1 était différent : citer la v2.
- Gartner « securing AI » : la page primaire est inaccessible à l'outil (403). Les chiffres viennent de reprises concordantes ; les vérifier dans le navigateur.
- La date exacte de la GA d'Entra Agent ID et la date de lancement d'AgentCore Policy : non trouvées.
- Natoma → Snowflake : date issue de PitchBook via la presse, montant non trouvé.
- Cato Networks → Aim Security : non trouvé.
