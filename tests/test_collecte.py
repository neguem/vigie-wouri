"""Tests exigés par la mission 1, sans le site : un faux serveur (MockTransport) et une fausse horloge.

- une adresse interdite par le robots.txt n'est jamais demandée ;
- une réponse 429 retarde la requête suivante du délai indiqué (ou d'au moins 5 s sans Retry-After).
"""
import asyncio

import httpx2
import pytest

from vigie.base import Base
from vigie.collecte import AccesInterdit, Collecteur, Source, lire_retry_after

ROBOTS = "User-agent: *\nDisallow: /prive/\nCrawl-delay: 2\n"


class FausseHorloge:
    """Le temps n'avance que lorsque la Vigie « dort » : les tests sont instantanés et exacts."""
    def __init__(self):
        self.t = 0.0
        self.sommeils = []

    def __call__(self):
        return self.t

    async def dormir(self, s):
        self.sommeils.append(s)
        self.t += s
        await asyncio.sleep(0)


def faux_site(reponses=None):
    """Renvoie (transport, journal) ; journal = liste de (instant, chemin) des requêtes reçues."""
    reponses = dict(reponses or {})
    journal = []

    def gerer(horloge):
        def handler(request):
            journal.append((horloge(), request.url.path, request.headers.get("User-Agent")))
            if request.url.path == "/robots.txt":
                return httpx2.Response(200, text=ROBOTS)
            file = reponses.get(request.url.path)
            if file:
                statut, entetes = file.pop(0)
                return httpx2.Response(statut, headers=entetes, text="")
            return httpx2.Response(200, text="<html>ok</html>")
        return handler
    return gerer, journal


def collecteur(horloge, handler, base=None, **kw):
    src = Source("wouri", "VigieWouri/1.0 (+G00; test@exemple.cm)", max_simultanees=2, delai_min=0.5)
    return Collecteur([src], base=base, transport=httpx2.MockTransport(handler),
                      sommeil=horloge.dormir, horloge=horloge, **kw)


def test_adresse_interdite_jamais_demandee():
    h = FausseHorloge()
    gerer, journal = faux_site()

    async def scenario():
        async with collecteur(h, gerer(h)) as c:
            with pytest.raises(AccesInterdit):
                await c.get("wouri", "http://wouri.test/prive/stats")
            await c.get("wouri", "http://wouri.test/annonces?page=1")
    asyncio.run(scenario())

    chemins = [j[1] for j in journal]
    assert chemins[0] == "/robots.txt"            # robots.txt lu avant la première requête
    assert "/prive/stats" not in chemins          # jamais demandée
    assert "/annonces" in chemins


def test_crawl_delay_applique():
    h = FausseHorloge()
    gerer, journal = faux_site()

    async def scenario():
        async with collecteur(h, gerer(h)) as c:
            for i in range(3):
                await c.get("wouri", f"http://wouri.test/annonce/{i}")
    asyncio.run(scenario())

    instants = [j[0] for j in journal if j[1].startswith("/annonce/")]
    assert all(b - a >= 2 for a, b in zip(instants, instants[1:]))   # Crawl-delay: 2


def test_429_retarde_la_requete_suivante_du_retry_after():
    h = FausseHorloge()
    gerer, journal = faux_site({"/annonce/1": [(429, {"Retry-After": "7"})]})

    async def scenario():
        async with collecteur(h, gerer(h)) as c:
            r = await c.get("wouri", "http://wouri.test/annonce/1")
            assert r.status_code == 200                 # reprise après l'attente
    asyncio.run(scenario())

    t = [j[0] for j in journal if j[1] == "/annonce/1"]
    assert len(t) == 2 and t[1] - t[0] >= 7


def test_429_sans_retry_after_attend_au_moins_5_s():
    h = FausseHorloge()
    gerer, journal = faux_site({"/annonce/1": [(503, {})]})

    async def scenario():
        async with collecteur(h, gerer(h)) as c:
            await c.get("wouri", "http://wouri.test/annonce/1")
            await c.get("wouri", "http://wouri.test/annonce/2")
    asyncio.run(scenario())

    t = {p: [j[0] for j in journal if j[1] == p] for p in ("/annonce/1", "/annonce/2")}
    assert t["/annonce/1"][1] - t["/annonce/1"][0] >= 5


def test_lire_retry_after():
    assert lire_retry_after("12") == 12
    assert lire_retry_after(None, essai=0) == 5
    assert lire_retry_after(None, essai=2) == 20       # attente croissante


def test_user_agent_et_table_requetes(tmp_path):
    h = FausseHorloge()
    gerer, journal = faux_site()
    base = Base(tmp_path / "vigie.db")

    async def scenario():
        async with collecteur(h, gerer(h), base=base) as c:
            await c.get("wouri", "http://wouri.test/annonce/1")
    asyncio.run(scenario())

    assert all(ua == "VigieWouri/1.0 (+G00; test@exemple.cm)" for _, _, ua in journal)
    lignes = base.lignes("SELECT * FROM requetes")
    assert [l["url"] for l in lignes] == ["http://wouri.test/robots.txt", "http://wouri.test/annonce/1"]
    assert set(lignes[0]) == {"source", "url", "statut", "octets", "duree_ms", "date"}


def test_au_plus_3_requetes_simultanees_vers_commons():
    en_cours = {"n": 0, "max": 0}

    async def handler(request):
        en_cours["n"] += 1
        en_cours["max"] = max(en_cours["max"], en_cours["n"])
        await asyncio.sleep(0.02)
        en_cours["n"] -= 1
        return httpx2.Response(200, json={})

    src = Source("commons", "VigieWouri/1.0 (test; test@exemple.cm)", max_simultanees=3,
                 delai_min=0, respecter_robots=False)

    async def scenario():
        async with Collecteur([src], transport=httpx2.MockTransport(handler)) as c:
            await asyncio.gather(*(c.get("commons", f"https://commons.test/w/api.php?i={i}") for i in range(10)))
    asyncio.run(scenario())
    assert en_cours["max"] <= 3
