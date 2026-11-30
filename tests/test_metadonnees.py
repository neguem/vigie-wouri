from fractions import Fraction

import pytest
from PIL import Image, PngImagePlugin

from cyber.retirer_metadonnees import retirer_metadonnees


def test_retrait_exif_gps_xmp_et_commentaires(tmp_path):
    source = tmp_path / "photo-originale.png"
    destination = tmp_path / "publication" / "photo-propre.png"

    image = Image.new("RGB", (24, 16), (40, 100, 180))
    exif = Image.Exif()
    exif[0x010F] = "Appareil de test"
    exif[0x8825] = {
        1: "N",
        2: (Fraction(4), Fraction(3), Fraction(0)),
        3: "E",
        4: (Fraction(9), Fraction(46), Fraction(4)),
    }
    informations = PngImagePlugin.PngInfo()
    informations.add_text("Comment", "commentaire privé")
    informations.add_itxt("XML:com.adobe.xmp", "<x:xmpmeta>privé</x:xmpmeta>")
    image.save(source, pnginfo=informations, exif=exif)
    with Image.open(source) as originale:
        assert originale.getexif().get_ifd(0x8825)[1] == "N"

    resultat = retirer_metadonnees(source, destination)

    assert resultat == destination
    assert source.exists()
    with Image.open(destination) as propre:
        assert propre.size == (24, 16)
        assert propre.getpixel((0, 0)) == (40, 100, 180)
        assert not propre.getexif()
        assert not {"exif", "xmp", "comment", "icc_profile"} & propre.info.keys()
        assert "Comment" not in propre.info
        assert "XML:com.adobe.xmp" not in propre.info


def test_retrait_exif_sur_sortie_jpeg(tmp_path):
    source = tmp_path / "photo-originale.jpg"
    destination = tmp_path / "photo-propre.jpg"
    exif = Image.Exif()
    exif[0x010F] = "Appareil de test"
    Image.new("RGB", (24, 16), (40, 100, 180)).save(source, exif=exif)

    retirer_metadonnees(source, destination)

    with Image.open(destination) as propre:
        assert propre.format == "JPEG"
        assert not propre.getexif()


def test_refuse_de_remplacer_l_original(tmp_path):
    source = tmp_path / "image.png"
    Image.new("RGB", (2, 2), "white").save(source)

    with pytest.raises(ValueError, match="différent de l'original"):
        retirer_metadonnees(source, source)


def test_refuse_extension_inconnue(tmp_path):
    source = tmp_path / "image.png"
    Image.new("RGB", (2, 2), "white").save(source)

    with pytest.raises(ValueError, match="Extension de sortie non prise en charge"):
        retirer_metadonnees(source, tmp_path / "image.xyz")
