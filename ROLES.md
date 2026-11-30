# Répartition du travail

| Membre | Missions | Volets |
|---|---|---|
| **Chef** (TAMO FOTSO, IABD) | **M1** collecte responsable (fait en premier), **M2** Scrapy, **M6** commande unique, rapport, tests sans site, pas de doublons | **ASI** : timer systemd / cron, rotation des journaux, sauvegarde, alerte, purge |
| **Lux_ou** (IABD) | **M5** OCR Tesseract, vérifications, photos similaires | **IA** : 3 prétraitements, matrice de confusion, précision / rappel ; **partie optionnelle** vision locale |
| **Dorian** (Cyber) | **M3** Playwright, captures, espace partenaire + API interne | **Cyber** : robot du 14 novembre + script de détection ; **ASI** : mesures (fichiers, durées, 304), miniatures |
| **Daryl** (Cyber) | **M4** téléchargeur asyncio + httpx2, EXIF, Commons + crédits | **Cyber** : liste des photos GPS, script de retrait des métadonnées + test |
| **Tous** | `reference.csv` : au moins 30 prix relevés à la main (environ 8 chacun) | `resultats.md`, journal de bord |

Chacun commite **son** travail **sous son nom** (la répartition des commits est notée).
Chacun doit pouvoir expliquer **n'importe quelle partie** en soutenance : lisez le code des autres.
Le 30/11/2026, Dorian a repris l'implémentation M4 et le volet confidentialité initialement attribués à Daryl.

## Liste de contrôle

### Tronc commun
- [x] M1 User-Agent Wouri `VigieWouri/1.0 (+CODE_GROUPE; courriel)` et Commons conforme (contact réel)
- [x] M1 robots.txt lu avant la 1re requête, adresses interdites refusées, Crawl-delay
- [x] M1 concurrence bornée (Commons : 3 au plus), Retry-After / 5 s minimum sur 429-503
- [x] M1 identifiants dans .env, table `requetes(source, url, statut, octets, duree_ms, date)`
- [x] M1 tests : adresse interdite jamais demandée ; 429 retarde la requête suivante
- [x] M2 Scrapy : pagination, fiches, pages partenaires, Pydantic + rejets, pipelines SQLite + date
- [x] M2 table `photos(annonce, url, largeur)` (toutes les tailles du srcset), table `controles(chemin, jeton, jour, source)`
- [x] M3 fiches ouvertes comme un acheteur, défilement de la galerie, fenêtre et échelle fixes, capture du bloc
- [x] M3 table `captures(annonce, chemin, sha256, date, url, navigateur)`, photos complétées
- [x] M3 connexion espace partenaire + API interne rejouée avec un client HTTP, stats en base
- [x] M4 asyncio + httpx2 via M1 ; reprise ; If-None-Match ; contrôle type/taille ; écriture par blocs
- [x] M4 SHA-256 + empreinte perceptuelle ; EXIF (appareil, date, GPS) en base
- [x] M4 Commons : 3 catégories, continuation, miniatures <= 800 px, licences autorisées, crédit généré
- [ ] M5 Tesseract, table `verifications(annonce, prix_saisi, prix_lu, ecart, statut)`
- [ ] M5 suspects : prix différent ; photo presque identique (empreinte perceptuelle)
- [ ] M5 `reference.csv` (30 annonces au moins) + taux de prix correctement lus
- [x] M6 une seule commande, étape en échec journalisée sans bloquer
- [ ] M6 tests sans le site ; aucun doublon à la 2e exécution du jour
- [x] M6 rapport : nombres, annonces signalées avec capture, photos GPS, Commons + crédit, erreurs

### Volet IA
- [ ] 3 prétraitements au moins, tableau des taux, le meilleur utilisé par la Vigie
- [ ] Matrice de confusion suspecte / conforme, précision, rappel

### Volet cybersécurité
- [x] Liste des photos GPS (annonce, partenaire, latitude, longitude, appareil), générée depuis SQLite
- [x] Script de retrait des métadonnées + test « aucun EXIF après traitement » (repris par Dorian)
- [x] Robot du 14 novembre : IP, UA, nb de requêtes, débit max/min, part d'images, adresses interdites demandées
- [x] Script de détection : ce robot et aucun humain

### Volet ASI
- [ ] Nombre et taille des fichiers, durée de chaque étape
- [ ] 2e exécution : nombre de 304 et volume économisé
- [x] Miniatures pour le rapport (Dorian)
- [x] Script de purge (captures > 30 jours, annonces retirées)
- [x] Exécution planifiée, rotation des journaux, sauvegarde quotidienne, alerte en cas d'échec

### Partie optionnelle (vision locale)
- [ ] JSON imposé + Pydantic, comparaison modèle / OCR (taux, temps), modèle et machine
- [ ] Images piégées listées + test : le modèle seul ne change jamais un statut

### Livrables et soutenance
- [ ] README, requirements.txt, .env.example, tests ; .env, images, captures non versionnés
- [ ] Base SQLite d'une exécution complète ; dernier rapport avec miniatures
- [ ] `resultats.md`, `reference.csv`, journal de bord daté (qui a fait quoi)
- [ ] Répétition : nouveau code + nouveau secret, site relancé, Vigie sur base vide, jetons vérifiés
