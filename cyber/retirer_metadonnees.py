"""Réencode une image fixe sans conserver ses métadonnées."""
import argparse
import os
import tempfile
from pathlib import Path

from PIL import Image, ImageOps

FORMATS = {
    ".bmp": "BMP",
    ".jpg": "JPEG",
    ".jpeg": "JPEG",
    ".png": "PNG",
    ".tif": "TIFF",
    ".tiff": "TIFF",
    ".webp": "WEBP",
}


def _image_sans_metadonnees(image: Image.Image, format_cible: str) -> Image.Image:
    if getattr(image, "n_frames", 1) != 1:
        raise ValueError("Les images animées ne sont pas prises en charge.")

    image.seek(0)
    image.load()
    image = ImageOps.exif_transpose(image)

    transparence = "A" in image.getbands() or "transparency" in image.info
    if format_cible in ("BMP", "JPEG"):
        if transparence:
            fond = Image.new("RGBA", image.size, (255, 255, 255, 255))
            fond.alpha_composite(image.convert("RGBA"))
            image = fond
        mode = "RGB"
    else:
        mode = "RGBA" if transparence else "RGB"

    pixels = image.convert(mode)
    copie = Image.new(mode, pixels.size)
    copie.paste(pixels)
    return copie


def retirer_metadonnees(source: Path, destination: Path) -> Path:
    """Écrit une copie réencodée sans métadonnées et préserve l'original."""
    source, destination = Path(source), Path(destination)
    if not source.is_file():
        raise FileNotFoundError(source)
    if source.resolve() == destination.resolve():
        raise ValueError("Le fichier de sortie doit être différent de l'original.")

    format_cible = FORMATS.get(destination.suffix.lower())
    if format_cible is None:
        raise ValueError(f"Extension de sortie non prise en charge : {destination.suffix}")

    destination.parent.mkdir(parents=True, exist_ok=True)
    temporaire = None
    try:
        with Image.open(source) as image:
            nettoyee = _image_sans_metadonnees(image, format_cible)
            with tempfile.NamedTemporaryFile(
                dir=destination.parent,
                prefix=f".{destination.stem}.",
                suffix=destination.suffix,
                delete=False,
            ) as fichier_temporaire:
                temporaire = Path(fichier_temporaire.name)

            options = {}
            if format_cible == "JPEG":
                options.update(quality=95, optimize=True)
            elif format_cible == "PNG":
                options.update(optimize=True)
            elif format_cible == "WEBP":
                options.update(quality=95, method=6)
            nettoyee.save(temporaire, format=format_cible, **options)

        with Image.open(temporaire) as resultat:
            if resultat.getexif():
                raise RuntimeError("Les métadonnées EXIF subsistent après réencodage.")
        os.replace(temporaire, destination)
        temporaire = None
        return destination
    finally:
        if temporaire is not None:
            temporaire.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="cyber.retirer_metadonnees")
    parser.add_argument("entree", type=Path)
    parser.add_argument("sortie", type=Path)
    args = parser.parse_args(argv)
    resultat = retirer_metadonnees(args.entree, args.sortie)
    print(f"Image nettoyée enregistrée : {resultat}")


if __name__ == "__main__":
    main()
