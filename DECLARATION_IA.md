# Déclaration d'utilisation de l'IA — Dorian

- Le patch M3 et le patch Cyber/ASI ont été fournis par le chef ; leurs LISEZ-MOI indiquent qu'ils ont été préparés avec Claude. Ils ont été appliqués et vérifiés dans la branche `dorian-espace`.
- Copilot dans VS Code a aidé à examiner les patches, corriger la capture Playwright pour ne pas enregistrer l'attribut chiffré `data-v` comme jeton, exécuter les tests et analyser les résultats locaux.
- Vérifications effectuées : 40 tests passent ; l'API partenaire G11 a renvoyé les statistiques de 159 annonces ; le journal du 14 novembre a été téléchargé via le collecteur M1 et le détecteur ne signale que le robot (1 adresse sur 73), sans signaler l'humain à haut débit ni bingbot.
- Les tests ASI utilisent des données simulées. La dernière mesure réelle concernait une exécution ciblée M3, pas une exécution complète ; les mesures de 304 restent à faire après l'implémentation du téléchargeur M4.
- Les prix de `reference.csv` restent à relever manuellement par Dorian ; aucune valeur n'a été générée par l'OCR ou l'IA.
# Déclaration d'utilisation de l'IA — Lux_ou

- Le code de ma partie (M5, volet IA, partie optionnelle) a été fourni en patch par le chef ; son LISEZ-MOI indique qu'il a été préparé avec Claude. Je l'ai appliqué dans la branche `lux-m5-ia`.
- Un assistant IA (Claude) m'a guidé pour l'installation (Tesseract, environnement Python, Git), le lancement du site et de la Vigie, et la lecture des résultats.
- Vérifications effectuées : 15 tests passent ; sur G011, l'OCR a lu 151 captures (9 suspectes, 24 bandeaux, 0 illisible) ; en G00, j'ai ouvert les captures de A0028 et A0051 et confirmé que l'OCR avait bien lu le prix du bandeau.
- Pas encore vérifié : les annonces lues avec un grand écart en G00 (A0023, A0060, A0086) ; les photos presque identiques (M4 absent de main) ; le taux de lecture, qui dépend de reference.csv.
- Les prix de reference.csv sont relevés à la main par chaque membre ; aucune valeur n'a été générée par l'OCR ou l'IA.