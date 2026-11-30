# Déclaration d'utilisation de l'IA — Dorian

- Le patch M3 et le patch Cyber/ASI ont été fournis par le chef ; leurs LISEZ-MOI indiquent qu'ils ont été préparés avec Claude. Ils ont été appliqués et vérifiés dans la branche `dorian-espace`.
- Copilot dans VS Code a aidé à examiner les patches, corriger la capture Playwright pour ne pas enregistrer l'attribut chiffré `data-v` comme jeton, exécuter les tests et analyser les résultats locaux.
- Vérifications effectuées : 40 tests passent ; l'API partenaire G11 a renvoyé les statistiques de 159 annonces ; le journal du 14 novembre a été téléchargé via le collecteur M1 et le détecteur ne signale que le robot (1 adresse sur 73), sans signaler l'humain à haut débit ni bingbot.
- Les tests ASI utilisent des données simulées. La dernière mesure réelle concernait une exécution ciblée M3, pas une exécution complète ; les mesures de 304 restent à faire après l'implémentation du téléchargeur M4.
- Les prix de `reference.csv` restent à relever manuellement par Dorian ; aucune valeur n'a été générée par l'OCR ou l'IA.
