#!/usr/bin/env python3
"""Captures du guide « Site et espace adhérent », prises contre la pile de démonstration.

    python3 Docs/guides/vitrine/captures.py public        # site public (sans compte)
    python3 Docs/guides/vitrine/captures.py adherent      # espace adhérent (1 connexion)
    python3 Docs/guides/vitrine/captures.py creation      # demande, proposition, compte, suivi
    python3 Docs/guides/vitrine/captures.py souscription  # devis en ligne

Adresses par défaut : vitrine http://localhost:3012, console http://localhost:3011
(surchargeables par GUIDE_VITRINE et GUIDE_CONSOLE).

⚠️ LIMITEUR : 30 connexions par 5 minutes pour toute la pile. La phase « adherent »
ouvre UNE session et la garde dans `.etat-adherent.json` (supprimez ce fichier pour
en forcer une nouvelle). La phase « creation » ouvre trois sessions (chargée de
clientèle, caisse, nouvelle cliente). Ne lancez pas les phases en boucle.

⚠️ La phase « creation » dépose une demande FICTIVE (EXEMPLE Awa) et la fait avancer
côté cabinet comme dans `outils/tournage/flux-4-compte-et-suivi.mjs`. Elle se lance
une fois par pile neuve : relancée, elle crée une seconde demande du même nom.
Aucun paiement mobile money n'est déclenché ; le règlement est constaté au guichet.
"""

from __future__ import annotations

import os
import re
import sys
import time
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

ICI = Path(__file__).resolve().parent
# 4 décembre 2026 : GUIDE_SORTIE écrit ailleurs, pour ne reprendre que les captures voulues.
SORTIE = Path(os.environ.get("GUIDE_SORTIE", ICI / "captures"))
ETAT_ADHERENT = ICI / ".etat-adherent.json"
VITRINE = os.environ.get("GUIDE_VITRINE", "http://localhost:3012")
CONSOLE = os.environ.get("GUIDE_CONSOLE", "http://localhost:3011")
API = os.environ.get("GUIDE_API", "http://localhost:8010")
SECRET_DEMO = "cabinet brcg douala 2026"
ADHERENT = "jp.nkoa@batimentplus.cm"
CLIENTELE = "p.moukouri@cga-brcg.cm"
CAISSE = "n.essama@cga-brcg.cm"
DIRECTION = "b.mballa@cga-brcg.cm"

BUREAU = {"width": 1440, "height": 900}
TELEPHONE = {"width": 390, "height": 844}

CLIENTE = {
    "nom": "EXEMPLE Awa",
    "telephone": "677000001",
    "courriel": "awa.exemple@exemple.cm",
    "mot_de_passe": "Exemple-Guide-Douala-2026",
}
PROJET = [
    ("consultation_prealable", "non"),
    ("denomination_souhaitee", "EXEMPLE BOUTIQUE SARL"),
    ("associes", "2"),
    ("capital_social", "1000000"),
    ("apports_en_nature", "non"),
    ("chiffre_affaires_prevu", "MOINS_10M"),
    ("salaries_prevus", "1"),
    ("siege", "Akwa, rue Joss"),
    ("activite", "Vente de vêtements"),
    ("statuts_apportes", "non"),
    ("loyer_mensuel", "150000"),
    ("nationalite_promoteur", "CAMEROUNAISE"),
    ("profession_reglementee", "AUCUNE"),
    ("activite_miniere", "non"),
    ("pour_le_compte_d_un_tiers", "non"),
]

journal: list[str] = []


def note(texte: str) -> None:
    print(texte)
    journal.append(texte)


def calme(page: Page, ms: int = 600) -> None:
    try:
        page.wait_for_load_state("networkidle", timeout=15_000)
    except Exception:  # noqa: BLE001
        pass
    page.wait_for_timeout(ms)


def fermer_bandeaux(page: Page) -> None:
    for sel in (".annonce__fermer", "button:has-text('Tout accepter')", "button:has-text('Accepter')"):
        try:
            loc = page.locator(sel).first
            if loc.is_visible(timeout=500):
                loc.click(timeout=1500)
        except Exception:  # noqa: BLE001
            pass


def aller(page: Page, url: str) -> None:
    page.goto(url, wait_until="domcontentloaded", timeout=30_000)
    calme(page, 900)
    fermer_bandeaux(page)


def photo(page: Page, nom: str, *, plein: bool = False) -> None:
    cible = SORTIE / f"{nom}.png"
    page.screenshot(path=str(cible), full_page=plein)
    note(f"  ✓ {nom}.png")


def recadrer(nom: str, cadre: tuple[int, int, int, int]) -> None:
    """Recadre une capture en points CSS (x0, y0, x1, y1), quelle que soit sa densité."""
    from PIL import Image

    chemin = SORTIE / f"{nom}.png"
    im = Image.open(chemin)
    echelle = im.width / 1440 if im.width >= 1440 else im.width / 390
    x0, y0, x1, y1 = (round(v * echelle) for v in cadre)
    im.crop((x0, y0, min(x1, im.width), min(y1, im.height))).save(chemin)


def photo_de(page: Page, selecteur: str, nom: str, *, marge_haut: int = 24, hauteur: int | None = None,
             marge_cote: int | None = None) -> None:
    """Photographie la page entière, puis la recadre sur l'élément.

    Prise depuis le haut de la page : l'en-tête fixe reste en haut et ne recouvre
    pas l'élément, comme il le ferait dans une capture de fenêtre défilée.
    """
    try:
        # La barre d'onglets fixe de l'espace adhérent se poserait au milieu du recadrage.
        page.add_style_tag(content=".adherent__onglets{visibility:hidden !important}")
        loc = page.locator(selecteur).first
        loc.scroll_into_view_if_needed(timeout=8000)
        page.wait_for_timeout(500)
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(500)
        boite = loc.bounding_box()
        page.screenshot(path=str(SORTIE / f"{nom}.png"), full_page=True)
        largeur = page.viewport_size["width"]
        y0 = max(0, boite["y"] - marge_haut)
        y1 = boite["y"] + (hauteur if hauteur else boite["height"] + 24)
        if marge_cote is None:
            x0, x1 = 0, largeur
        else:
            x0, x1 = max(0, boite["x"] - marge_cote), min(largeur, boite["x"] + boite["width"] + marge_cote)
        recadrer(nom, (int(x0), int(y0), int(x1), int(y1)))
        note(f"  ✓ {nom}.png")
    except Exception as e:  # noqa: BLE001
        note(f"  ✗ {nom} ({selecteur}) : {str(e)[:120]}")


def connecter(page: Page, courriel: str, secret: str = SECRET_DEMO) -> bool:
    aller(page, f"{CONSOLE}/fr/connexion")
    page.wait_for_timeout(1200)
    page.fill('input[name="courriel"]', courriel)
    page.fill('input[name="motDePasse"]', secret)
    page.click('button[type="submit"]')
    try:
        page.wait_for_url(lambda u: "connexion" not in u, timeout=25_000)
    except Exception:  # noqa: BLE001
        note(f"  ✗ connexion refusée pour {courriel} : {page.inner_text('body')[:300]!r}")
        return False
    calme(page)
    return True


# ── Phase 1 : le site public ─────────────────────────────────────────────────────
def phase_public(nav) -> None:
    ctx = nav.new_context(viewport=BUREAU, locale="fr-FR")
    p = ctx.new_page()
    aller(p, f"{VITRINE}/fr")
    photo(p, "p01-accueil")
    photo_de(p, "section.section:has-text('Nos services')", "p02-services")
    photo_de(p, "section:has-text('Trois étapes')", "p03-trois-etapes")
    aller(p, f"{VITRINE}/fr/creer-mon-entreprise")
    photo(p, "p04-creer-entete")
    photo_de(p, "section:has-text('Les pièces du dossier')", "p05-pieces-a-fournir")
    aller(p, f"{VITRINE}/fr/devenir-adherent")
    photo(p, "p06-adherent-entete")
    photo_de(p, "#formules", "p07-formules")
    aller(p, f"{VITRINE}/fr/estimation")
    photo_de(p, "section.section", "p08-estimation", hauteur=900)
    try:
        with p.expect_navigation(timeout=15_000):
            p.click("a:has-text('Télécharger le devis')")
        calme(p)
        photo(p, "p09-devis-estimatif")
    except Exception as e:  # noqa: BLE001
        note(f"  ✗ devis estimatif : {str(e)[:120]}")
    aller(p, f"{VITRINE}/fr/blog")
    photo(p, "p10-blog")
    try:
        p.locator("a[href*='/blog/']").first.click()
        calme(p, 1000)
        photo(p, "p11-article")
    except Exception as e:  # noqa: BLE001
        note(f"  ✗ article : {str(e)[:120]}")
    aller(p, f"{VITRINE}/fr/contact")
    photo(p, "p12-contact")
    photo_de(p, "section.section--teinte", "p13-contact-formulaire")
    aller(p, f"{VITRINE}/fr/formations")
    photo(p, "p14-formations")
    aller(p, f"{CONSOLE}/fr/connexion")
    photo(p, "a01-connexion")
    aller(p, f"{CONSOLE}/fr/mot-de-passe-oublie")
    photo(p, "a02-mot-de-passe-oublie")
    ctx.close()

    # Sur téléphone
    ctx = nav.new_context(viewport=TELEPHONE, locale="fr-FR", device_scale_factor=2, is_mobile=True, has_touch=True)
    p = ctx.new_page()
    aller(p, f"{VITRINE}/fr")
    photo(p, "m01-accueil")
    try:
        p.locator("button[aria-label*='enu'], .entete__burger, button.burger, button[aria-controls]").first.click(timeout=4000)
        p.wait_for_timeout(800)
        photo(p, "m02-menu")
        p.keyboard.press("Escape")
    except Exception as e:  # noqa: BLE001
        note(f"  ✗ menu mobile : {str(e)[:120]}")
    aller(p, f"{VITRINE}/fr/estimation")
    photo_de(p, "section.section", "m03-estimation", hauteur=800)
    aller(p, f"{VITRINE}/fr/creer-mon-entreprise?forme=SARL#demande")
    photo_de(p, "#demande", "m04-demande", hauteur=800)
    aller(p, f"{CONSOLE}/fr/connexion")
    photo(p, "m05-connexion")
    ctx.close()


# ── Phase 2 : l'espace adhérent ─────────────────────────────────────────────────
def contexte_adherent(nav, fenetre, **opts):
    if ETAT_ADHERENT.exists():
        ctx = nav.new_context(viewport=fenetre, locale="fr-FR", storage_state=str(ETAT_ADHERENT), **opts)
        p = ctx.new_page()
        aller(p, f"{CONSOLE}/fr/mon-espace")
        if "connexion" not in p.url:
            return ctx, p
        ctx.close()
    ctx = nav.new_context(viewport=fenetre, locale="fr-FR", **opts)
    p = ctx.new_page()
    if not connecter(p, ADHERENT):
        raise SystemExit("Connexion de l'adhérent refusée : voir le message ci-dessus.")
    ctx.storage_state(path=str(ETAT_ADHERENT))
    return ctx, p


def phase_adherent(nav) -> None:
    ctx, p = contexte_adherent(nav, BUREAU)
    aller(p, f"{CONSOLE}/fr/mon-espace")
    photo(p, "a03-accueil-espace")
    photo_de(p, "section:has-text('Ce qu’on attend de vous')", "a04-attendu", hauteur=760, marge_cote=24)
    photo_de(p, "section:has(h2:has-text('Envoyer un justificatif'))", "a05-envoyer-justificatif", hauteur=420, marge_cote=24)
    photo_de(p, "section:has-text('Mes derniers envois')", "a06-derniers-envois", hauteur=620, marge_cote=24)
    aller(p, f"{CONSOLE}/fr/mon-espace/justificatifs")
    photo(p, "a07-justificatifs")
    aller(p, f"{CONSOLE}/fr/mon-espace/echeances")
    photo(p, "a08-echeances")
    try:
        p.locator(".adherent__echeances li[data-etat='EN_RETARD'] a").first.click()
        calme(p, 900)
        photo(p, "a09-echeance-detail")
        photo_de(p, "section:has-text('Vous avez réglé')", "a10-envoyer-quittance", hauteur=520, marge_cote=24)
    except Exception as e:  # noqa: BLE001
        note(f"  ✗ fiche d'échéance : {str(e)[:120]}")
    aller(p, f"{CONSOLE}/fr/mon-espace/honoraires")
    photo(p, "a11-honoraires")
    try:
        p.locator("button.honoraires__payer").first.click()
        p.wait_for_timeout(700)
        p.locator(".honoraires__formulaire").first.scroll_into_view_if_needed()
        p.evaluate("window.scrollBy(0, -260)")
        p.wait_for_timeout(400)
        photo(p, "a12-payer-mobile-money")
    except Exception as e:  # noqa: BLE001
        note(f"  ✗ formulaire mobile money : {str(e)[:120]}")
    aller(p, f"{CONSOLE}/fr/mon-espace/honoraires")
    photo_de(p, "section:has(h2:has-text('Échéancier'))", "a13-echeancier-honoraires", hauteur=760, marge_cote=24)
    aller(p, f"{CONSOLE}/fr/mon-espace/documents")
    photo(p, "a14-documents")
    aller(p, f"{CONSOLE}/fr/mon-espace/dsf")
    photo(p, "a15-dsf")
    aller(p, f"{CONSOLE}/fr/mon-espace/paie")
    photo(p, "a16-paie")
    aller(p, f"{CONSOLE}/fr/mon-espace/entreprise")
    photo(p, "a17-entreprise")
    photo_de(p, "section:has-text('Signaler un changement')", "a18-signaler-changement", hauteur=640, marge_cote=24)
    photo_de(p, "section:has-text('Fiche de votre déclaration annuelle')", "a19-fiche-dsf", hauteur=820, marge_cote=24)
    photo_de(p, "#attestation-d-adhesion", "a21-attestation", marge_cote=24)
    photo_de(p, "#documents-a-echeance", "a22-documents-a-echeance", marge_cote=24)
    # L'attestation elle-même : le PDF téléchargé, sa première page en image.
    try:
        import subprocess
        reponse = p.request.get(CONSOLE + p.locator("#attestation-d-adhesion a").first.get_attribute("href"))
        pdf = ICI / ".attestation.pdf"
        pdf.write_bytes(reponse.body())
        subprocess.run(["pdftoppm", "-png", "-r", "110", "-f", "1", "-l", "1", "-singlefile", str(pdf),
                        str(SORTIE / "a23-attestation-pdf")], check=True)
        pdf.unlink()
        note("  ✓ a23-attestation-pdf.png")
    except Exception as e:  # noqa: BLE001
        note(f"  ✗ attestation PDF : {str(e)[:120]}")
    aller(p, f"{CONSOLE}/fr/mon-espace/reglages")
    photo(p, "a20-reglages")
    ctx.storage_state(path=str(ETAT_ADHERENT))
    ctx.close()
    # L'espace adhérent tient dans une colonne centrale : on retire les marges vides.
    from PIL import Image

    for chemin in sorted(SORTIE.glob("a*.png")):
        if chemin.name[:3] in ("a01", "a02", "a23") or Image.open(chemin).width != 1440:
            continue
        recadrer(chemin.stem, (352, 0, 1088, 100_000))

    ctx, p = contexte_adherent(nav, TELEPHONE, device_scale_factor=2, is_mobile=True, has_touch=True)
    aller(p, f"{CONSOLE}/fr/mon-espace")
    photo(p, "m06-espace")
    aller(p, f"{CONSOLE}/fr/mon-espace/honoraires")
    photo(p, "m07-honoraires")
    aller(p, f"{CONSOLE}/fr/mon-espace/echeances")
    photo(p, "m08-echeances")
    ctx.close()


# ── Phase 3 : la création, du côté du client ────────────────────────────────────
def contexte_compte(nav, courriel: str, secret: str, fichier: Path, fenetre=BUREAU, essai: str = "/fr", **opts):
    """Une session par compte, gardée sur disque : le limiteur est partagé par toute la pile."""
    if fichier.exists():
        ctx = nav.new_context(viewport=fenetre, locale="fr-FR", storage_state=str(fichier), **opts)
        p = ctx.new_page()
        aller(p, f"{CONSOLE}{essai}")
        if "connexion" not in p.url:
            return ctx, p
        ctx.close()
    ctx = nav.new_context(viewport=fenetre, locale="fr-FR", **opts)
    p = ctx.new_page()
    if not connecter(p, courriel, secret):
        ctx.close()
        return None, None
    ctx.storage_state(path=str(fichier))
    return ctx, p


def courriels_retenus(code: str) -> list[dict]:
    """La boîte de recette de l'API (mode démonstration), lue gabarit par gabarit.

    ⚠️ Sans filtre, la route rend 500 dès qu'un courriel « proforma.envoi.detaillee »
    est retenu (constaté le 19 octobre 2026) : on interroge donc code par code.
    """
    import json
    import urllib.request

    try:
        with urllib.request.urlopen(f"{API}/transverse/courriels?code={code}", timeout=10) as r:
            return json.loads(r.read())
    except Exception as e:  # noqa: BLE001
        note(f"  (boîte de recette, {code} : {e})")
        return []


def dossier_de_la_cliente(q: Page) -> bool:
    for _ in range(20):
        aller(q, f"{CONSOLE}/fr/acquisition")
        lien = q.locator(f"a[href*='/acquisition/dos-']:has-text('{CLIENTE['nom']}')")
        if lien.count():
            lien.first.click()
            calme(q, 1200)
            return True
        time.sleep(3)
    return False


def remplir_le_projet(p: Page) -> None:
    """Les réponses du projet, puis le siège en cascade (région, département, arrondissement, ville)."""
    for code, valeur, *genre in PROJET:
        champ = p.locator(f"#declaration-{code}")
        if not champ.count():
            note(f"  (question {code} absente)")
            continue
        try:
            if champ.evaluate("e => e.tagName") == "SELECT":
                champ.select_option(valeur)
            else:
                champ.fill(valeur)
        except Exception as e:  # noqa: BLE001
            note(f"  (champ {code} non rempli : {str(e)[:60]})")
    for ident, motif in (("region", "Littoral"), ("departement", "Wouri"), ("arrondissement", "Douala 1"), ("ville", "Douala")):
        champ = p.locator(f"#localisation-{ident}")
        if not champ.count():
            note(f"  (localisation {ident} absente)")
            continue
        try:
            p.wait_for_function(f"document.querySelector('#localisation-{ident}')?.options.length > 1", timeout=8000)
        except Exception:  # noqa: BLE001
            pass
        valeur = champ.evaluate(
            "(e, m) => ([...e.options].find(o => new RegExp(m, 'i').test(o.text)) || [...e.options].find(o => o.value && o.value !== '__autre__') || {}).value",
            motif)
        if valeur:
            champ.select_option(valeur)
            p.wait_for_timeout(700)
    quartier = p.locator("#localisation-quartier")
    if quartier.count():
        if quartier.evaluate("e => e.tagName") == "SELECT":
            valeur = quartier.evaluate("e => ([...e.options].find(o => /Akwa/i.test(o.text)) || [...e.options].find(o => o.value && o.value !== '__autre__') || {}).value")
            if valeur:
                quartier.select_option(valeur)
        else:
            quartier.fill("Akwa")


def phase_creation(nav) -> None:
    """Demande déposée sur le site, frais de dossier réglés, puis proposition émise côté cabinet."""
    ctx = nav.new_context(viewport=BUREAU, locale="fr-FR")
    p = ctx.new_page()
    aller(p, f"{VITRINE}/fr/creer-mon-entreprise?forme=SARL#demande")
    p.locator("#demande").scroll_into_view_if_needed()
    # Le choix du parcours, puis le rendez-vous (sans le réserver).
    photo_de(p, "fieldset.parcours", "c00-parcours", marge_cote=40)
    p.locator("label.parcours__choix").nth(1).click()
    p.wait_for_timeout(2500)
    photo_de(p, "fieldset.parcours", "c00b-rendez-vous", hauteur=900, marge_cote=40)
    p.locator("label.parcours__choix").nth(0).click()
    p.wait_for_timeout(800)
    p.fill("#demande-nom", CLIENTE["nom"])
    p.fill("#demande-tel", CLIENTE["telephone"])
    p.fill("#demande-courriel", CLIENTE["courriel"])
    photo_de(p, "#demande-sujet", "c01-demande-coordonnees", marge_haut=60, hauteur=560, marge_cote=40)
    remplir_le_projet(p)
    p.wait_for_timeout(800)
    photo_de(p, ".formulaire-service__projet", "c02-demande-projet", marge_cote=40)
    photo_de(p, ".formulaire-service__pleine-largeur", "c02b-localisation", marge_cote=40)
    p.locator('.formulaire-service__consentement input[type="checkbox"][required]').first.check()
    photo_de(p, 'label.formulaire-service__consentement:has(input[required])', "c03-demande-envoi", hauteur=170, marge_cote=40)
    p.click('.formulaire-service button[type="submit"]')
    try:
        p.get_by_text("Frais de traitement de dossier").first.wait_for(timeout=20_000)
    except Exception:  # noqa: BLE001
        note("  ✗ pas de frais de traitement affichés")
    calme(p, 1500)
    photo_de(p, ".formulaire-service__actions", "c04-demande-confirmee", marge_haut=20, hauteur=680, marge_cote=40)
    # Les frais de traitement, par mobile money (démonstration : validés d'office).
    frais = p.locator("section[aria-label='Frais de traitement de dossier']")
    if frais.count():
        frais.locator('button[type="submit"]').click()
        try:
            p.get_by_text("Vos frais de traitement sont reçus").first.wait_for(timeout=25_000)
        except Exception:  # noqa: BLE001
            note("  ✗ frais non constatés : " + frais.inner_text()[:200].replace("\n", " | "))
        calme(p, 800)
        photo_de(p, "section[aria-label='Frais de traitement de dossier']", "c04b-frais-payes", marge_cote=40)
    ctx.close()

    # Côté cabinet (hors champ du guide) : qualification, chiffrage, émission de la proposition.
    cab, q = contexte_compte(nav, DIRECTION, SECRET_DEMO, ICI / ".etat-direction.json")
    if not q or not dossier_de_la_cliente(q):
        note("  ✗ dossier de la cliente introuvable côté cabinet")
        return
    fiche = q.url
    joint = q.get_by_role("button", name="J’ai joint le client")
    if joint.count():
        forme = q.locator("form", has=joint)
        for zone in forme.locator("textarea").all():
            zone.fill("Cliente jointe : projet confirmé (démonstration du guide).")
        joint.click()
        calme(q, 1500)
    aller(q, fiche)
    for c in q.evaluate("() => [...document.querySelectorAll('[name^=\"q_\"]')].filter(e => !e.value).map(e => ({n: e.name, t: e.tagName, y: e.type}))"):
        champ = q.locator(f'[name="{c["n"]}"]').first
        try:
            if c["t"] == "SELECT":
                champ.select_option(index=1)
            else:
                champ.fill("2" if c["y"] == "number" else "Néant")
        except Exception:  # noqa: BLE001
            pass
    q.get_by_role("button", name="Enregistrer les réponses").click()
    calme(q, 2000)
    aller(q, fiche)
    q.get_by_role("button", name="Calculer l’intervalle").click()
    calme(q, 2000)
    aller(q, fiche)
    emission = q.locator("form", has=q.get_by_role("button", name="Émettre la proforma"))
    if emission.locator('[name="motif"]').count():
        emission.locator('[name="motif"]').first.fill("Tarif du modèle de proforma du cabinet, démonstration du guide.")
    if emission.locator('input[name="envoyer_par_courriel"]').count():
        emission.locator('input[name="envoyer_par_courriel"]').check()
    q.get_by_role("button", name="Émettre la proforma").click()
    calme(q, 3000)
    trouves = re.findall(r'https?://[^"\s<]*/proforma/[^"\s<]*', q.content())
    if trouves:
        (ICI / ".lien-proposition.txt").write_text(trouves[0].replace("&amp;", "&"))
        note("  proposition émise")
    else:
        note("  ✗ lien de la proposition introuvable sur la fiche")
    cab.storage_state(path=str(ICI / ".etat-direction.json"))
    cab.close()


def phase_creation_suite(nav) -> None:
    """Chez la cliente : proposition, accord, première tranche, compte, suivi, Ma création."""
    garde = ICI / ".lien-proposition.txt"
    if not garde.exists():
        for code in ("proforma.envoi.detaillee", "proforma.envoi"):
            for m in courriels_retenus(code):
                if m["destinataire"] == CLIENTE["courriel"]:
                    trouve = re.search(r'https?://[^"\s<\']*/proforma/[^"\s<\']*', str(m["contexte"]))
                    if trouve:
                        garde.write_text(trouve.group(0))
    if not garde.exists():
        note("  ✗ lancez d'abord la phase « creation »")
        return
    lien = garde.read_text().strip()
    lien = re.sub(r"^https?://[^/]+", VITRINE, lien)
    numero = re.search(r"/proforma/([^/?]+)", lien).group(1)
    note(f"  proposition {numero}")

    ctx = nav.new_context(viewport=BUREAU, locale="fr-FR")
    p = ctx.new_page()
    aller(p, lien)
    photo(p, "c05-proposition")
    photo_de(p, ".proforma__document", "c06-proposition-document", marge_haut=20, hauteur=90, marge_cote=200)
    photo_de(p, ".proforma__pied", "c06b-proposition-pied", marge_haut=20, marge_cote=40)
    if p.locator('input[name="identite_declaree"]').count():
        p.fill('input[name="identite_declaree"]', "EXEMPLE Awa, gérante")
        p.check('input[name="engagement"]')
        photo_de(p, 'input[name="identite_declaree"]', "c07-accord", marge_haut=60, hauteur=260, marge_cote=60)
        p.click("button.proforma__valider")
        calme(p, 2500)
    # 17 novembre 2026 : jusqu'au bouton de paiement, avec la phrase du seuil de démarrage.
    photo_de(p, "dl.proforma__versements", "c08-regler-proposition", marge_haut=80, hauteur=485, marge_cote=60)
    texte = " ".join(p.locator("main.proforma").inner_text().split())
    total = int(re.sub(r"\D", "", re.search(r"Total de la procédure ([\d\s  ]+) FCFA", texte).group(1)))
    reste = int(re.sub(r"\D", "", re.search(r"Reste à payer ([\d\s  ]+) FCFA", texte).group(1)))
    tranche = -(-total * 7 // 10) - (total - reste)
    note(f"  total {total}, reste {reste}, première tranche {tranche}")
    p.fill('#paiement input[name="telephone"]', CLIENTE["telephone"])
    p.fill('#paiement input[name="montant"]', str(tranche))
    p.click("#paiement button[type='submit']")
    calme(p, 8000)
    p.reload()
    calme(p, 1500)
    photo_de(p, "dl.proforma__versements", "c08b-proposition-reglee", marge_haut=80, hauteur=520, marge_cote=60)

    jeton, suivi, ouvert = None, None, None
    for _ in range(20):
        for m in courriels_retenus("creation.dossier_ouvert_avec_compte"):
            if m["destinataire"] == CLIENTE["courriel"]:
                ouvert = m
        if ouvert:
            break
        time.sleep(3)
    if ouvert:
        import json
        (ICI / ".courriel-dossier-ouvert.json").write_text(json.dumps(ouvert, ensure_ascii=False))
        ctxm = ouvert["contexte"]
        suivi = re.sub(r"^https?://[^/]+", VITRINE, ctxm.get("lien", "")) or None
        jeton = (re.search(r"jeton=([A-Za-z0-9_\-\.]+)", ctxm.get("lien_compte", "")) or [None, None])[1]
    note(f"  jeton : {'oui' if jeton else 'non'} · suivi : {'oui' if suivi else 'non'}")

    if suivi:
        aller(p, suivi)
        photo(p, "c09-suivi-sans-compte")
        photo(p, "c09b-suivi-plein", plein=True)
        photo_de(p, "h3:has-text('Pour l’immatriculation')", "c09c-pieces-immatriculation", marge_haut=20, hauteur=600, marge_cote=30)
        tel = nav.new_context(viewport=TELEPHONE, locale="fr-FR", device_scale_factor=2, is_mobile=True, has_touch=True)
        t = tel.new_page()
        aller(t, suivi)
        photo(t, "m09-suivi-telephone")
        tel.close()

    etat_cliente = ICI / ".etat-cliente.json"
    if jeton and not etat_cliente.exists():
        aller(p, f"{CONSOLE}/fr/activation?jeton={jeton}&parcours=creation")
        photo(p, "c10-choisir-mot-de-passe")
        p.fill('input[name="motDePasse"]', CLIENTE["mot_de_passe"])
        p.fill('input[name="confirmation"]', CLIENTE["mot_de_passe"])
        p.click('form button[type="submit"]')
        calme(p, 2500)
        note(f"  après activation : {p.url}")
    ctx.close()

    ctx, p = contexte_compte(nav, CLIENTE["courriel"], CLIENTE["mot_de_passe"], etat_cliente, essai="/fr/ma-creation")
    if not p:
        return
    aller(p, f"{CONSOLE}/fr/ma-creation")
    photo(p, "c11-ma-creation")
    photo(p, "c11b-ma-creation-plein", plein=True)
    photo_de(p, "h2:has-text('Vos versements'), h3:has-text('Vos versements')", "c11c-versements", marge_haut=16, hauteur=330, marge_cote=16)
    from PIL import Image, ImageDraw

    piece = ICI / ".specimen-piece.jpg"
    image = Image.new("RGB", (900, 600), "#F4F2F9")
    dessin = ImageDraw.Draw(image)
    dessin.rectangle((30, 30, 870, 570), outline="#2E1B4D", width=6)
    dessin.text((80, 260), "SPECIMEN : document fictif du guide d'utilisation", fill="#8C2D86")
    image.save(piece, quality=90)
    try:
        premier = p.locator(".creation__piece").first
        premier.locator('input[type="file"]').set_input_files(str(piece))
        p.wait_for_timeout(1500)
        boite = premier.bounding_box()
        p.screenshot(path=str(SORTIE / "c12-envoyer-piece.png"), clip={
            "x": boite["x"] - 20, "y": boite["y"] - 20, "width": boite["width"] + 40, "height": min(boite["height"] + 40, 440)})
        premier.locator("button.creation__envoyer").click()
        calme(p, 2500)
        p.reload()
        calme(p, 1200)
        photo_de(p, ".creation__progression", "c13-piece-recue", hauteur=640, marge_cote=40)
    except Exception as e:  # noqa: BLE001
        note(f"  ✗ dépôt de pièce : {str(e)[:120]}")
    finally:
        piece.unlink(missing_ok=True)
    ctx.storage_state(path=str(etat_cliente))
    ctx.close()


def phase_confirmation(nav) -> None:
    """Une seconde demande, minimale, pour photographier le message de confirmation."""
    ctx = nav.new_context(viewport=BUREAU, locale="fr-FR")
    p = ctx.new_page()
    aller(p, f"{VITRINE}/fr/creer-mon-entreprise?forme=SARL#demande")
    p.fill("#demande-nom", "EXEMPLE Paul")
    p.fill("#demande-tel", "677000003")
    p.locator('.formulaire-service__consentement input[type="checkbox"]').first.check()
    p.click('.formulaire-service button[type="submit"]')
    calme(p, 3000)
    statut = p.locator(".formulaire-service [role='status'], .formulaire-service [role='alert']")
    note("  message : " + (statut.first.inner_text() if statut.count() else p.locator(".formulaire-service").inner_text()[-400:]).replace("\n", " | "))
    photo_de(p, ".formulaire-service button[type='submit']", "c04-demande-confirmee", marge_haut=30, hauteur=150)
    ctx.close()


# ── Phase 4 : souscrire en ligne ─────────────────────────────────────────────────
def phase_souscription(nav) -> None:
    # Hors champ : la direction fixe le prix de la formule (sans prix, rien ne se paie en ligne).
    dir_ctx, d = contexte_compte(nav, DIRECTION, SECRET_DEMO, ICI / ".etat-direction.json")
    if d:
        aller(d, f"{CONSOLE}/fr/tarifs")
        ligne = d.locator('[role="row"]', has_text="Impôt général synthétique").first
        if ligne.get_by_role("button", name="Fixer ce prix").count():
            ligne.get_by_role("button", name="Fixer ce prix").click()
            d.wait_for_timeout(500)
            ff = d.locator("form", has=d.get_by_role("button", name="Fixer le prix")).first
            ff.locator('[name="motif"]').fill("Prix de démonstration du guide d'utilisation du 12 novembre 2026.")
            ff.locator('[name="confirmation"]').check()
            ff.get_by_role("button", name="Fixer le prix").click()
            calme(d, 2500)
            note("  prix « Impôt général synthétique (IGS) » fixé")
        dir_ctx.storage_state(path=str(ICI / ".etat-direction.json"))
        dir_ctx.close()

    ctx = nav.new_context(viewport=BUREAU, locale="fr-FR")
    p = ctx.new_page()
    aller(p, f"{VITRINE}/fr/souscrire?service=ADHESION")
    photo(p, "s01-souscrire")
    try:
        p.select_option('select[name="formule"]', "LIBERATOIRE")
    except Exception as e:  # noqa: BLE001
        note(f"  (formule : {str(e)[:80]})")
    champs = {
        "prenom": "Awa", "nom": "EXEMPLE", "courriel": "souscription.exemple@exemple.cm",
        "telephone": "677000002", "denomination": "EXEMPLE SERVICES SARL",
        "chiffre_affaires": "30000000", "niu": "M000000000001X",
    }
    for nom, valeur in champs.items():
        loc = p.locator(f"form:has(input[name='prenom']) input[name='{nom}']")
        if loc.count():
            loc.first.fill(valeur)
    photo_de(p, "form:has(input[name='prenom'])", "s02-souscrire-formulaire", marge_cote=40)
    p.locator("form:has(input[name='prenom']) button[type='submit']").dispatch_event('click')
    try:
        p.wait_for_url(re.compile(r"/souscrire/devis/"), timeout=20_000)
    except Exception:  # noqa: BLE001
        note("  ✗ pas de devis : " + p.inner_text("main")[:400].replace("\n", " | "))
    calme(p, 1200)
    photo(p, "s03-devis-en-ligne")
    recadrer("s03-devis-en-ligne", (410, 150, 1030, 735))
    note("  devis : " + p.inner_text("main")[:600].replace("\n", " | "))
    case = p.locator('main input[type="checkbox"]')
    if case.count() and p.get_by_role("button", name="Payer et souscrire").count():
        case.first.check()
        p.get_by_role("button", name="Payer et souscrire").click()
        calme(p, 12_000)
        photo(p, "s04-souscription-payee", plein=True)
        recadrer("s04-souscription-payee", (410, 150, 1030, 735))
        note("  après paiement : " + p.url + " :: " + p.inner_text("main")[:700].replace("\n", " | "))
    ctx.close()



# ── Phase 4 bis : compléments (demande de service, application, proforma PDF, courriel) ──
def phase_complements(nav) -> None:
    import json
    import subprocess

    ctx = nav.new_context(viewport=BUREAU, locale="fr-FR")
    p = ctx.new_page()
    aller(p, f"{VITRINE}/fr/application")
    photo(p, "p30-application")
    # 4 décembre 2026 : la domiciliation n'est plus proposée ; la fiche de la paie déléguée la remplace.
    aller(p, f"{VITRINE}/fr/services/paie#demande")
    photo(p, "p15-fiche-service")
    p.fill("#demande-nom", "EXEMPLE Paul")
    p.fill("#demande-tel", "677000003")
    p.locator('.formulaire-service__consentement input[type="checkbox"][required]').first.check()
    p.click('.formulaire-service button[type="submit"]')
    p.get_by_text("Joindre un document, si vous le souhaitez").first.wait_for(timeout=20_000)
    calme(p, 1500)
    photo_de(p, ".formulaire-service__actions", "p14-joindre-un-document", marge_haut=20, hauteur=380, marge_cote=40)
    # La proforma en PDF : le bas de la première page (reste à régler, validité en rouge).
    garde = ICI / ".lien-proposition.txt"
    if garde.exists():
        lien = re.sub(r"^https?://[^/]+", VITRINE, garde.read_text().strip())
        numero, requete = re.search(r"/proforma/([^/?]+)\?(.*)", lien).groups()
        reponse = p.request.get(f"{VITRINE}/fr/proforma/{numero}/document?{requete}&telecharger=1")
        pdf = ICI / ".proforma.pdf"
        pdf.write_bytes(reponse.body())
        subprocess.run(["pdftoppm", "-png", "-r", "110", "-f", "1", "-l", "1", "-singlefile", str(pdf),
                        str(ICI / ".proforma")], check=True)
        from PIL import Image
        Image.open(ICI / ".proforma.png").crop((70, 855, 840, 1110)).save(SORTIE / "c06c-proforma-pdf.png")
        for f in (pdf, ICI / ".proforma.png"):
            f.unlink(missing_ok=True)
        note("  ✓ c06c-proforma-pdf.png")
    ctx.close()
    # Le courriel « dossier ouvert », rendu par le gabarit du serveur (logo par fichier).
    courriel = ICI / ".courriel-dossier-ouvert.json"
    serveur = ICI.parents[3] / "erp-cga-backend"
    if courriel.exists() and (serveur / ".venv/bin/python").exists():
        html = ICI / ".courriel.html"
        code = ("import json,sys; sys.path.insert(0,'.');"
                "from app.contextes.transverse.adaptateurs.sortant.gabarits_courriel import gabarit, rendre;"
                f"m=json.load(open({str(courriel)!r})); r=rendre(gabarit(m['code']), m['contexte']);"
                f"open({str(html)!r},'w').write(r.html.replace('cid:logo-cga', {(ICI / 'cga-logo-couleur.jpg').as_uri()!r}))")
        subprocess.run([str(serveur / ".venv/bin/python"), "-c", code], cwd=serveur, check=True)
        q = nav.new_page(viewport={"width": 720, "height": 900})
        q.goto(html.as_uri())
        q.wait_for_timeout(800)
        q.screenshot(path=str(SORTIE / "c14-courriel-dossier-ouvert.png"), full_page=True)
        q.close()
        html.unlink()
        note("  ✓ c14-courriel-dossier-ouvert.png")
    # 17 novembre 2026 : le courriel « Reçu de votre versement », celui de la première tranche.
    recus = [m for m in courriels_retenus("versement.recu")
             if m["destinataire"] == CLIENTE["courriel"] and "proforma" in m["contexte"].get("objet_du_versement", "")]
    if recus and (serveur / ".venv/bin/python").exists():
        recu = ICI / ".courriel-recu.json"
        contexte = {k: v for k, v in recus[-1]["contexte"].items() if k != "pieces_jointes"}
        recu.write_text(json.dumps({"code": "versement.recu", "contexte": contexte}, ensure_ascii=False))
        html = ICI / ".courriel.html"
        code = ("import json,sys; sys.path.insert(0,'.');"
                "from app.contextes.transverse.adaptateurs.sortant.gabarits_courriel import gabarit, rendre;"
                f"m=json.load(open({str(recu)!r})); r=rendre(gabarit(m['code']), m['contexte']);"
                f"open({str(html)!r},'w').write(r.html.replace('cid:logo-cga', {(ICI / 'cga-logo-couleur.jpg').as_uri()!r}))")
        subprocess.run([str(serveur / ".venv/bin/python"), "-c", code], cwd=serveur, check=True)
        q = nav.new_page(viewport={"width": 720, "height": 900})
        q.goto(html.as_uri())
        q.wait_for_timeout(800)
        hauteur = q.evaluate("() => Math.ceil(document.body.scrollHeight)")
        q.screenshot(path=str(SORTIE / "c15-courriel-recu-versement.png"),
                     clip={"x": 0, "y": 0, "width": 720, "height": min(hauteur, 824)})
        q.close()
        for f in (html, recu):
            f.unlink(missing_ok=True)
        note("  ✓ c15-courriel-recu-versement.png")


# ── Phase 5 : le PDF ─────────────────────────────────────────────────────────────
PDF = ICI / "Guide-utilisation-site-et-espace-adherent-CGA.pdf"


def phase_pdf(_nav=None) -> None:
    """Deux passes : la première situe chaque chapitre, la seconde numérote le sommaire.
    Puis pied de page de la collection, signets et compression (../mise_en_page.py)."""
    import html as h
    import subprocess

    sys.dont_write_bytecode = True
    sys.path.insert(0, str(ICI.parent))
    from mise_en_page import Imprimante, finir

    source = ICI / "guide-vitrine.html"
    texte = source.read_text(encoding="utf-8")
    brouillon = ICI / ".brouillon.pdf"
    temporaire = ICI / ".guide-numerote.html"
    final = ICI / ".final.pdf"
    with Imprimante() as imprimante:
        imprimante.imprimer(source, brouillon, budget_ms=8000)
        pages = int(re.search(r"Pages:\s+(\d+)", subprocess.run(
            ["pdfinfo", str(brouillon)], capture_output=True, text=True).stdout).group(1))
        contenus = [subprocess.run(["pdftotext", "-layout", "-f", str(i), "-l", str(i), str(brouillon), "-"],
                                   capture_output=True, text=True).stdout for i in range(1, pages + 1)]
        numeros = {}
        titres = {}
        for cible, titre in re.findall(r'<a href="#([^"]+)">([^<]+)</a>', texte):
            titre = " ".join(h.unescape(titre).split())
            titres[cible] = titre
            for i, contenu in enumerate(contenus[2:], start=3):  # après la couverture et le sommaire
                if titre[:38] in " ".join(contenu.split()):
                    numeros[cible] = i
                    break
        manquants = [c for c in re.findall(r'data-cible="([^"]+)"', texte) if c not in numeros]
        if manquants:
            note(f"  ⚠️ chapitres non situés : {manquants}")
        numerote = re.sub(r'data-cible="([^"]+)"></span>',
                          lambda m: f'data-cible="{m.group(1)}">{numeros.get(m.group(1), "")}</span>', texte)
        temporaire.write_text(numerote, encoding="utf-8")
        imprimante.imprimer(temporaire, final, budget_ms=8000)
    # Signets : les parties du sommaire, et leurs chapitres en dessous.
    signets = []
    bloc = texte[texte.index('<section class="sommaire'):texte.index("</section>", texte.index('<section class="sommaire'))]
    for ligne in re.findall(r"<li[^>]*>.*?</li>", bloc):
        partie = re.match(r'<li class="partie">(.*?)</li>', ligne)
        if partie:
            signets.append([1, h.unescape(partie[1]), None])
            continue
        m = re.search(r'<span class="num">([^<]*)</span>.*?href="#([^"]+)"', ligne)
        if m and m[2] in numeros:
            libelle = f"{m[1]}. {titres[m[2]]}" if m[1] else titres[m[2]]
            dans_partie = any(s[0] == 1 for s in signets)
            signets.append([2 if dans_partie else 1, libelle, numeros[m[2]]])
    for k, s in enumerate(signets):  # une partie pointe sur son premier chapitre, moins sa page d'ouverture
        if s[2] is None:
            suivant = next((t[2] for t in signets[k + 1:] if t[2]), pages)
            s[2] = max(suivant - 1, 1) if s[1].startswith("Partie") else suivant
    pages = finir(final, PDF, pied="CGA Broad Range Consulting Group · Guide du site et de l'espace adhérent · v1.5",
                  polices=ICI / "polices", signets=[tuple(s) for s in signets],
                  metadonnees={"/Title": "Guide du site et de l'espace adhérent",
                               "/Author": "CGA Broad Range Consulting Group",
                               "/Subject": "Version 1.5, 4 décembre 2026"})
    for f in (temporaire, brouillon, final):
        f.unlink(missing_ok=True)
    note(f"  ✓ {PDF.name} : {pages} pages")


def phase_numeros(nav) -> None:
    """4 décembre 2026 : le RCCM, le NIU et le justificatif de la DGI, vus par la cliente.

    Côté cabinet (hors champ), la chargée de formalités saisit les identifiants du dossier de
    EXEMPLE Awa et joint une capture FICTIVE du site de la DGI ; puis la cliente ouvre
    « Ma création », rubrique « Vos numéros ». Écrit dans la base : une fois par pile neuve.
    """
    from PIL import Image, ImageDraw

    cab, q = contexte_compte(nav, CLIENTELE, SECRET_DEMO, ICI / ".etat-clientele.json")
    if not q:
        return
    aller(q, f"{CONSOLE}/fr/creation-entreprise")
    lien = q.locator("a[href*='/creation-entreprise/']", has_text="EXEMPLE BOUTIQUE").first
    if not lien.count():
        note("  ✗ dossier de création de la cliente introuvable")
        cab.close()
        return
    lien.click()
    calme(q, 1200)
    forme = q.locator("form", has=q.get_by_role("button", name="Enregistrer les identifiants")).first
    if not q.get_by_text("Justificatif de la DGI", exact=True).count():
        forme.locator('[name="rccm"]').fill("RC/DLA/2026/B/9002")
        forme.locator('[name="rccm_obtenu_le"]').fill("2026-11-30")
        forme.locator('[name="niu"]').fill("M112600090018S")
        forme.locator('[name="niu_obtenu_le"]').fill("2026-12-02")
        forme.get_by_role("button", name="Enregistrer les identifiants").click()
        calme(q, 2500)
        q.reload()
        calme(q, 1200)
    piece = ICI / ".specimen-dgi.png"
    image = Image.new("RGB", (1200, 700), "#F7F7F9")
    dessin = ImageDraw.Draw(image)
    dessin.rectangle((30, 30, 1170, 670), outline="#2E1B4D", width=6)
    dessin.text((80, 120), "SPECIMEN : capture fictive du guide d'utilisation (EXEMPLE BOUTIQUE SARL)", fill="#8C2D86")
    image.save(piece)
    depot = q.locator("form", has=q.locator('input[name="code"][value="CAPTURE_DGI"]')).first
    if depot.count():
        depot.locator('input[type="file"]').set_input_files(str(piece))
        q.wait_for_timeout(800)
        depot.get_by_role("button", name=re.compile("Joindre|Remplacer")).click()
        calme(q, 2500)
        note("  justificatif de la DGI joint")
    else:
        note("  ✗ bloc « Justificatif de la DGI » absent")
    piece.unlink(missing_ok=True)
    cab.storage_state(path=str(ICI / ".etat-clientele.json"))
    cab.close()
    ctx, p = contexte_compte(nav, CLIENTE["courriel"], CLIENTE["mot_de_passe"], ICI / ".etat-cliente.json",
                             essai="/fr/ma-creation")
    if not p:
        return
    aller(p, f"{CONSOLE}/fr/ma-creation")
    photo_de(p, "h2:has-text('Vos numéros')", "c16-vos-numeros", marge_haut=24, hauteur=260, marge_cote=40)
    ctx.storage_state(path=str(ICI / ".etat-cliente.json"))
    ctx.close()


PHASES = {"numeros": phase_numeros, "public": phase_public, "adherent": phase_adherent, "creation": phase_creation, "creation-suite": phase_creation_suite,
          "confirmation": phase_confirmation, "pdf": phase_pdf,
          "souscription": phase_souscription, "complements": phase_complements}

if __name__ == "__main__":
    demandees = sys.argv[1:] or ["public", "adherent"]
    SORTIE.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pilote:
        # 4 décembre 2026 : le Chromium de Playwright n'est plus en cache ; Google Chrome le remplace.
        nav = pilote.chromium.launch(executable_path=os.environ.get("GUIDE_CHROME", "/usr/bin/google-chrome"))
        for nom in demandees:
            note(f"── {nom}")
            PHASES[nom](nav)
        nav.close()
