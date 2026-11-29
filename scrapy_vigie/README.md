# Projet Scrapy (Mission 2) : responsable Chef

À créer ici : `scrapy startproject vigie_scrapy .` puis un spider `marketplace` qui :
- suit la pagination de la place de marché, puis les fiches d'annonces et les pages partenaires ;
- lit le titre, l'ISBN, le partenaire, le prix, l'état, la description et le bloc JSON-LD ;
- relève toutes les photos dans toutes les tailles du `srcset` (table `photos`) ;
- relève chaque jeton de contrôle (table `controles`, source = `html`).

Pipelines : validation `vigie.modeles.Annonce` (rejets -> table `rejets`), puis enregistrement SQLite
(`vigie.base.Base`), sans doublon (clé annonce + date).

Middleware : réutiliser `vigie.collecte.Politique` pour le robots.txt, le Crawl-delay, le Retry-After
(5 s au moins sans en-tête) et l'enregistrement de chaque requête dans la table `requetes` ;
`USER_AGENT` = `Config().ua_wouri` ; `CONCURRENT_REQUESTS_PER_DOMAIN` = `Config().simultanees_wouri`.
