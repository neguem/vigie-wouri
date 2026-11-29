# Travailler à plusieurs avec Git

1. **Une seule fois** : accepter l'invitation GitHub, `git clone <adresse du dépôt>`, suivre l'installation du README.
   Vérifier son nom Git : `git config --global user.name "Prénom Nom"` et `git config --global user.email "..."`
   (l'adresse doit être celle de ton compte GitHub pour que tes commits te soient attribués).
2. **Chaque séance** :
   ```powershell
   git checkout main
   git pull
   git checkout -b <prenom>-<sujet>      # ex. daryl-telechargement ; plus tard : git checkout <ta-branche> puis git merge main
   ```
3. Coder **dans ses fichiers** (voir ROLES.md). Pour toucher la base commune
   (`vigie/collecte.py`, `config.py`, `base.py`, `modeles.py`, `__main__.py`), prévenir le chef.
4. Toujours passer par la mission 1 pour les requêtes : `async with ctx.collecteur() as c: await c.get("wouri", url)`.
5. Commits petits et fréquents, à ton nom :
   ```powershell
   git add vigie/telechargement.py tests/test_telechargement.py
   git commit -m "Téléchargeur : écriture par blocs et SHA-256"
   git push -u origin <ta-branche>
   ```
6. Sur GitHub : **Pull request** vers `main`. Le chef relit et fusionne au point de 22h.
7. Chaque soir, une ligne par personne dans `journal_de_bord.md` (date, qui, quoi).

## Interdits
- Jamais de `.env`, mot de passe ou clé dans Git ou dans le groupe WhatsApp.
- Jamais d'images ni de captures dans Git (déjà ignorées par .gitignore).
- Jamais lire ou importer les fichiers du site : HTTP ou navigateur piloté uniquement.
- Jamais de `git push --force` sur `main`.

## Tests
Chaque partie ajoute ses tests dans `tests/`, **sans le site** : enregistrer une page HTML ou une image
dans `tests/fixtures/` et tester dessus. `python -m pytest` doit passer avant chaque pull request.
