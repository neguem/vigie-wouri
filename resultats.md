# Résultats : mesures et tableaux demandés

Chaque responsable complète sa section avec les chiffres de la dernière exécution complète.

## Mission 1 : collecte responsable (Chef)
- Requêtes par source, réponses 429 / 503, durée moyenne (table `requetes`) :

## Mission 2 : Scrapy (Chef)
- Essai du 29/11/2026, mode entraînement G00 (à refaire avec le code du groupe) : 146 annonces, 0 rejet,
  9 partenaires, 492 photos (400, 800 et 1200 px), 169 jetons ; 170 requêtes en 169 s (Crawl-delay 1 s) ;
  seconde exécution le même jour : aucun doublon.

## Mission 3 : captures (Dorian)
- Captures réalisées, fenêtre et facteur d'échelle, statistiques de l'espace partenaire :

## Mission 4 : téléchargements et Commons (Daryl)
- Images téléchargées / refusées / inchangées (304), images Commons retenues par licence :

## Mission 5 : lecture des captures (Lux_ou)
- Annonces suspectes (prix, photo), taux de prix correctement lus sur `reference.csv` :

## Volet IA (Lux_ou)
| Prétraitement | Prix correctement lus | Taux |
|---|---|---|
| Aucun | | |
| Recadrage sur le bandeau | | |
| Agrandissement | | |
| Binarisation | | |

Matrice de confusion (suspecte / conforme), précision, rappel :

## Volet cybersécurité
### Photos avec position GPS (Daryl)
| Annonce | Partenaire | Latitude | Longitude | Appareil |
|---|---|---|---|---|

### Robot du 14 novembre (Dorian)
| Adresse IP | User-Agent | Requêtes | Débit max / min | Part d'images | Adresses interdites demandées |
|---|---|---|---|---|---|

Résultat du script de détection (robot signalé, humains signalés) :

## Volet ASI
### Exécution complète (Dorian)
| Étape | Durée (s) | Fichiers produits | Taille |
|---|---|---|---|

### Seconde exécution (Dorian)
- Réponses 304 : ; volume économisé :

### Exploitation (Chef)
- Fichiers prêts (asi/INSTALLATION.md) : timers systemd vigie / sauvegarde / purge, alerte OnFailure,
  logrotate, cron en alternative. Testés sous Windows : purge (simulation), message d'alerte, rapport.
  À faire sous WSL : installation, restauration testée le ..., alerte testée le ...

## Partie optionnelle : modèle de vision local (Lux_ou)
| Méthode | Prix correctement lus | Temps moyen / capture |
|---|---|---|
| OCR (meilleur prétraitement) | | |
| Modèle (nom, taille, version) | | |

Machine utilisée ; annonces avec texte piégé :
