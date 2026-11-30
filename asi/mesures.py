"""Volet ASI : mesures d'exploitation (responsable : Dorian).

Ce que demande le sujet :
- pour une exécution complète : nombre et taille des fichiers produits, durée de chaque étape ;
- lors d'une seconde exécution : nombre de réponses 304 et volume de données économisé.

Sources : table etapes (durées, écrite par la commande unique), table requetes (statuts, écrite par le
module de la mission 1), table photos (taille connue de chaque image), dossiers donnees/ et rapports/.
Volume économisé : pour chaque réponse 304, la taille de l'image qu'on n'a pas eu à retélécharger
(colonne photos.octets, ou à défaut la taille du fichier déjà présent sur le disque).

Usage :
    python -m asi.mesures                 # dernière exécution
    python -m asi.mesures --execution ID  # une exécution précise
    python -m asi.mesures --md            # écrit aussi rapports/mesures_<execution>.md
"""
import argparse
import datetime as dt
from pathlib import Path

from vigie.base import Base
from vigie.config import Config


def taille_lisible(octets):
    for unite in ("o", "Ko", "Mo", "Go"):
        if octets < 1024 or unite == "Go":
            return f"{octets:.0f} {unite}" if unite == "o" else f"{octets:.1f} {unite}"
        octets /= 1024


def fichiers_produits(cfg):
    """{catégorie: (nombre, octets)} pour les dossiers produits par la Vigie."""
    categories = {
        "Images téléchargées": cfg.dossier_images,
        "Captures": cfg.dossier_captures,
        "Rapports et miniatures": cfg.dossier_rapports,
        "Journaux": cfg.dossier_logs,
    }
    resultat = {}
    for nom, dossier in categories.items():
        fichiers = [f for f in Path(dossier).rglob("*") if f.is_file()] if Path(dossier).exists() else []
        resultat[nom] = (len(fichiers), sum(f.stat().st_size for f in fichiers))
    base = cfg.base_sqlite
    resultat["Base SQLite"] = (1, base.stat().st_size) if base.exists() else (0, 0)
    return resultat


def fenetre_execution(base: Base, execution=None):
    """(id, début, fin) d'une exécution d'après la table etapes."""
    if execution is None:
        lignes = base.lignes("SELECT execution FROM etapes ORDER BY rowid DESC LIMIT 1")
        if not lignes:
            return None
        execution = lignes[0]["execution"]
    etapes = base.lignes("SELECT debut, duree_s FROM etapes WHERE execution = ?", (execution,))
    debut = min(e["debut"] for e in etapes)
    fin = max(dt.datetime.fromisoformat(e["debut"]) + dt.timedelta(seconds=e["duree_s"] or 0) for e in etapes)
    return execution, debut, fin.strftime("%Y-%m-%dT%H:%M:%S")


def durees_etapes(base: Base, execution):
    return base.lignes("SELECT etape, statut, duree_s FROM etapes WHERE execution = ? ORDER BY rowid", (execution,))


def bilan_304(base: Base, debut, fin):
    """Nombre de 304 et volume économisé pendant la fenêtre [debut, fin]."""
    lignes = base.lignes("""
        SELECT r.url, MAX(COALESCE(p.octets, 0)) AS octets, MAX(p.fichier) AS fichier
        FROM requetes r LEFT JOIN photos p ON p.url = r.url
        WHERE r.statut = 304 AND r.date BETWEEN ? AND ?
        GROUP BY r.rowid""", (debut, fin))
    economise = 0
    for l in lignes:
        taille = l["octets"]
        if not taille and l["fichier"] and Path(l["fichier"]).exists():
            taille = Path(l["fichier"]).stat().st_size
        economise += taille or 0
    total = base.lignes("SELECT COUNT(*) n, COALESCE(SUM(octets), 0) o FROM requetes WHERE date BETWEEN ? AND ?",
                        (debut, fin))[0]
    return {"reponses_304": len(lignes), "octets_economises": economise,
            "requetes": total["n"], "octets_recus": total["o"]}


def rapport_markdown(cfg, base, execution=None):
    fen = fenetre_execution(base, execution)
    if fen is None:
        return "Aucune exécution enregistrée : lancer d'abord  python -m vigie"
    execution, debut, fin = fen
    lignes = [f"## Mesures de l'exécution {execution} ({debut} -> {fin})", "",
              "| Étape | Statut | Durée (s) |", "|---|---|---|"]
    total = 0
    for e in durees_etapes(base, execution):
        lignes.append(f"| {e['etape']} | {e['statut']} | {e['duree_s']} |")
        total += e["duree_s"] or 0
    lignes += [f"| **Total** | | **{total:.1f}** |", "", "| Fichiers produits | Nombre | Taille |", "|---|---|---|"]
    for nom, (n, o) in fichiers_produits(cfg).items():
        lignes.append(f"| {nom} | {n} | {taille_lisible(o)} |")
    b = bilan_304(base, debut, fin)
    lignes += ["", f"- Requêtes envoyées pendant l'exécution : {b['requetes']} ({taille_lisible(b['octets_recus'])} reçus)",
               f"- Réponses 304 (image inchangée, non retéléchargée) : {b['reponses_304']}",
               f"- Volume économisé grâce aux 304 : {taille_lisible(b['octets_economises'])}"]
    return "\n".join(lignes)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="asi.mesures")
    ap.add_argument("--execution", default=None)
    ap.add_argument("--md", action="store_true", help="écrire aussi rapports/mesures_<execution>.md")
    args = ap.parse_args(argv)
    cfg = Config().preparer()
    base = Base(cfg.base_sqlite)
    texte = rapport_markdown(cfg, base, args.execution)
    print(texte)
    if args.md and (fen := fenetre_execution(base, args.execution)):
        chemin = cfg.dossier_rapports / f"mesures_{fen[0]}.md"
        chemin.write_text(texte + "\n", encoding="utf-8")
        print(f"\nÉcrit : {chemin}")


if __name__ == "__main__":
    main()
