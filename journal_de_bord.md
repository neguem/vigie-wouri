# Journal de bord (qui a fait quoi)

Une ligne par personne et par séance. Noter aussi les erreurs rencontrées et leur correction.

| Date | Membre | Travail réalisé | Problèmes / corrections |
|---|---|---|---|
| 29/11/2026 | Chef | Lecture du sujet, répartition, base du dépôt : module de collecte M1 + tests, schéma SQLite, commande unique, squelettes | |
| 29/11/2026 | Chef | M2 : projet Scrapy (spider, middleware de politesse branché sur M1, pipelines Pydantic + SQLite), tests sur pages enregistrées | Clé de créneau Scrapy = nom d'hôte sans port ; jetons des pages de pagination fusionnés (chemin sans ?page=) : corrigé |
| 29/11/2026 | Chef | M6 : rapport HTML (chiffres, annonces signalées avec capture, photos GPS, Commons + crédit, erreurs) ; ASI : purge, alerte, sauvegarde vérifiée, timers systemd, procédure d'installation ; tests | Miniatures branchées sur l'interface asi/miniatures.py (Dorian) avec repli sur l'image d'origine |
| 30/11/2026 | Dorian | M3 espace partenaire G11 ; Cyber : téléchargement M1 et analyse du journal du 14 novembre ; ASI : mesures et miniatures | Patch fourni par le chef et indiqué comme préparé avec Claude ; aide IA à l'intégration et à la correction de `data-v`. 40 tests passés ; API G11 : 159 annonces ; détection : robot seul sur 73, humain à 106 requêtes/min non signalé. Exécution ASI complète et mesure des 304 en attente de M4. |
| 30/11/2026 | Dorian | Reprise de M4 et du volet confidentialité : téléchargeur Wouri, Commons, inventaire GPS, retrait des métadonnées et tests automatisés | 58 tests passés, 6 ignorés ; exécution M4 sur la base G011 en cours pour obtenir les mesures réelles. |
| 30/11/2026 | Lux_ou | M5 et volet IA : patch du chef appliqué, 15 tests passés ; OCR lancé sur G00 (entraînement) puis sur G011 : 151 captures lues, 142 conformes, 9 suspectes, 24 bandeaux, 0 illisible ; vérification à l'œil de A0028 et A0051 en G00 (bandeau bien lu) ; échantillon reference.csv généré (40 annonces, 23 avec bandeau) | Python 3.14 : lxml installé en version précompilée ; Tesseract absent du PATH ; M4 absent de main donc 0 photo comparée ; taux de lecture à calculer après le relevé manuel |