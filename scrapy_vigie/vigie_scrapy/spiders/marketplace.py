"""Mission 2 : parcours de la place de marché Wouri.

Pagination des annonces -> fiches d'annonces -> pages partenaires.
Produit des éléments (dict) typés par la clé "_type" : annonce, partenaire, photo, controle.
Les extractions dépendent de la structure actuelle du site (question utile pour le rapport) :
classes .carte, .pagination a[rel=next], article.annonce, bloc JSON-LD, srcset, meta wouri-controle.
"""
import json
import re
import time
from urllib.parse import urlparse

import scrapy

RE_PRIX = re.compile(r"(\d[\d\s  ]*)\s*FCFA")
RE_LARGEUR = re.compile(r"(\d+)w$")


def entier_prix(texte):
    m = RE_PRIX.search(texte or "")
    return int(re.sub(r"\D", "", m.group(1))) if m else None


def photos_srcset(selecteur_img, base_url):
    """Toutes les tailles proposées : srcset (avec largeur) + src."""
    vues = {}
    for img in selecteur_img:
        for morceau in (img.attrib.get("srcset") or "").split(","):
            morceau = morceau.strip()
            if not morceau:
                continue
            parties = morceau.split()
            url = parties[0]
            largeur = None
            if len(parties) > 1 and RE_LARGEUR.match(parties[1]):
                largeur = int(RE_LARGEUR.match(parties[1]).group(1))
            vues[url] = largeur or vues.get(url)
        src = img.attrib.get("src")
        if src and src not in vues:
            m = re.search(r"-(\d+)\.\w+$", src)       # convention de nommage observée : ...-800.jpg
            vues[src] = int(m.group(1)) if m else None
    return [(base_url(u), l) for u, l in vues.items()]


class MarketplaceSpider(scrapy.Spider):
    name = "marketplace"

    async def start(self):
        base = self.settings.get("VIGIE_URL") or __import__("vigie.config", fromlist=["Config"]).Config().url_wouri
        self.base_url = base
        yield scrapy.Request(base + "/annonces/", callback=self.parse_liste)
        yield scrapy.Request(base + "/partenaires/", callback=self.parse_liste_partenaires)

    # ------------------------------------------------------------------ outils communs
    def jour(self):
        return time.strftime("%Y-%m-%d")

    def controle(self, response):
        jeton = response.css('meta[name="wouri-controle"]::attr(content)').get()
        if jeton:
            u = urlparse(response.url)
            chemin = (u.path or "/") + (f"?{u.query}" if u.query else "")   # chaque page de la pagination a son jeton
            yield {"_type": "controle", "chemin": chemin,
                   "jeton": jeton, "source": "html"}

    # ------------------------------------------------------------------ pagination
    def parse_liste(self, response):
        yield from self.controle(response)
        for lien in response.css("li.carte h2 a::attr(href)").getall():
            yield response.follow(lien, callback=self.parse_annonce)
        suivante = response.css('.pagination a[rel="next"]::attr(href)').get()
        if suivante:
            yield response.follow(suivante, callback=self.parse_liste)

    # ------------------------------------------------------------------ fiche d'annonce
    def parse_annonce(self, response):
        yield from self.controle(response)
        art = response.css("article.annonce")
        brut = response.css('script[type="application/ld+json"]::text').get()
        jsonld = {}
        if brut:
            try:
                jsonld = json.loads(brut)
            except json.JSONDecodeError:
                self.logger.warning("JSON-LD illisible sur %s", response.url)
        offre = jsonld.get("offers") or {}
        details = {th.strip(): td.strip() for th, td in zip(
            art.css("table.details th::text").getall(), art.css("table.details td::text").getall())}
        annonce = art.attrib.get("data-id") or jsonld.get("sku") or details.get("Référence")
        etat = (art.css("p.etat::text").get() or "").split(":", 1)[-1].strip() or offre.get("itemCondition")

        yield {
            "_type": "annonce",
            "annonce": annonce,
            "titre": (art.css("h1::text").get() or jsonld.get("name") or "").strip(),
            "isbn": details.get("ISBN") or jsonld.get("isbn") or "",
            "partenaire": (art.css("p.vendeur a::text").get()
                           or (offre.get("seller") or {}).get("name") or "").strip(),
            # prix SAISI : celui des données de la page (JSON-LD, sinon texte), jamais celui de l'image
            "prix": offre.get("price") if offre.get("price") is not None else entier_prix(art.css("p.prix::text").get()),
            "etat": etat,
            "description": (art.css("p.description::text").get() or "").strip() or None,
            "url": response.url,
            "jsonld": brut,
            "collecte_le": self.jour(),
        }

        for url, largeur in photos_srcset(art.css(".visuel img"), response.urljoin):
            yield {"_type": "photo", "annonce": annonce, "url": url, "largeur": largeur}
        if jsonld.get("image"):
            url = response.urljoin(jsonld["image"])
            m = re.search(r"-(\d+)\.\w+$", url)
            yield {"_type": "photo", "annonce": annonce, "url": url, "largeur": int(m.group(1)) if m else None}
        # Les photos suivantes de la galerie sont chargées par JavaScript au défilement :
        # elles sont découvertes par Playwright en mission 3.

        lien = art.css("p.vendeur a::attr(href)").get()
        if lien:
            yield response.follow(lien, callback=self.parse_partenaire)   # doublons filtrés par Scrapy

    # ------------------------------------------------------------------ partenaires
    def parse_liste_partenaires(self, response):
        yield from self.controle(response)
        for lien in response.css("ul.partenaires a::attr(href)").getall():
            yield response.follow(lien, callback=self.parse_partenaire)

    def parse_partenaire(self, response):
        yield from self.controle(response)
        sec = response.css("section.partenaire")
        pid = sec.attrib.get("data-id")
        adresse = (sec.css("p.adresse::text").get() or "").strip()
        yield {
            "_type": "partenaire",
            "partenaire": pid,
            "nom": (sec.css("h1::text").get() or "").strip(),
            "ville": adresse.rsplit(",", 1)[-1].strip() if adresse else None,
            "url": response.url,
            "collecte_le": self.jour(),
        }
        # photos de ville et de boutique : rattachées au partenaire (colonne annonce = identifiant partenaire)
        for url, largeur in photos_srcset(sec.css("img"), response.urljoin):
            yield {"_type": "photo", "annonce": pid, "url": url, "largeur": largeur, "origine": "partenaire"}
