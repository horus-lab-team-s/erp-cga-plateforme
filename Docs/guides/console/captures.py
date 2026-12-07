#!/usr/bin/env python3
"""Photographie la console du cabinet pour le guide d'utilisation.

    python3 Docs/guides/console/captures.py            # tout
    python3 Docs/guides/console/captures.py 08 31      # seulement les captures dont le nom commence ainsi

Contre la pile qui tourne (console CGA_CONSOLE, par défaut http://localhost:3011 ;
API CGA_API, par défaut http://127.0.0.1:8010 ; site CGA_VITRINE, par défaut http://localhost:3012), en 1440 x 900, une session par profil
(voir sessions.py : le limiteur retient 30 connexions par cinq minutes pour toute la pile).

Préparation idempotente, faite au premier passage seulement (pile réservée au guide) :
  - les réglages de l'acquisition du super administrateur (frais de 25 000 FCFA pour une
    création, seuil de 70 %, pénalités, délais 10 / 15 / 30 jours) ;
  - une demande de création déposée sur le site (NGO Mireille), frais réglés par paiement
    d'essai, qualifiée et chiffrée par la direction ; la proforma est émise, acceptée et
    réglée à 70 % par le chemin de la cliente, ce qui ouvre le dossier de création ;
  - un rendez-vous en ligne pris sur le site (EKANI Joseph) ;
  - un prix fixé (formule IGS), une souscription en ligne payée, l'accès ouvert par
    l'administrateur : l'entreprise attend son inscription au portefeuille ;
  - le second facteur de la réviseure, de l'administrateur et du super administrateur,
    enrôlé par le lien que la pile de démonstration retient (/transverse/courriels) ; le
    secret est gardé dans le dossier des sessions, jamais dans le guide ;
  - une immobilisation au registre de SARL BATIMENT PLUS, une prestation ponctuelle ouverte
    par la chargée de formalités, une offre de poste en BROUILLON.
Aucune DSF n'est préparée, aucune déclaration n'est consignée, aucun honoraire n'est encaissé.
CGA_GUIDE_RETIRER=1 avec le filtre 51 retire en plus le second facteur de la réviseure,
pour rephotographier l'association (26).

Les repères numérotés posés sur les captures sont dessinés dans la page (CSSOM, la
console sert une politique de contenu stricte) juste avant la prise.
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.request
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

ICI = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ICI))
from sessions import CONSOLE, DOSSIER, PROFILS, code_totp, contexte, garder_secret, secret_totp  # noqa: E402

API = os.environ.get("CGA_API", "http://127.0.0.1:8010")
VITRINE = os.environ.get("CGA_VITRINE", "http://localhost:3012")
# 4 décembre 2026 : CGA_GUIDE_SORTIE écrit ailleurs, pour ne reprendre que les captures voulues.
SORTIE = Path(os.environ.get("CGA_GUIDE_SORTIE", ICI / "captures"))
PIECES = ICI.parents[2] / "outils" / "tournage" / "pieces"
FILTRE = sys.argv[1:]
JOURNAL: list[str] = []

BATIMENT, AGRO, NGUEMA = "M081234567890P", "M065544332211L", "P027788990011M"
#: 4 décembre 2026 : une capture FICTIVE du site de la DGI, pour le bloc « Justificatif de la DGI ».
SPECIMEN_DGI = Path(os.environ.get("CGA_GUIDE_SPECIMEN_DGI", ICI / ".specimen-capture-dgi.png"))


# ── outils de prise ───────────────────────────────────────────────────────────

def aller(page: Page, chemin: str, dossier: str | None = None) -> None:
    if dossier:
        page.context.add_cookies([{"name": "cga_entreprise", "value": dossier, "url": CONSOLE}])
    if dossier and "dossier=" not in chemin:
        chemin += ("&" if "?" in chemin else "?") + f"dossier={dossier}"
    page.goto(f"{CONSOLE}/fr{chemin}", wait_until="networkidle", timeout=45_000)
    page.wait_for_timeout(500)


def marquer(page: Page, reperes: list) -> None:
    """Pose un cadre et une pastille numérotée sur chaque repère (locator, numéro)."""
    boites = []
    for lieu, numero in reperes:
        try:
            b = lieu.first.bounding_box(timeout=3000)
        except Exception:  # noqa: BLE001
            b = None
        if b:
            boites.append({**b, "n": numero})
        else:
            JOURNAL.append(f"repère {numero} introuvable")
    page.evaluate(
        """(boites) => {
          for (const b of boites) {
            const c = document.createElement('div');
            Object.assign(c.style, {position:'fixed', left:(b.x-4)+'px', top:(b.y-4)+'px',
              width:(b.width+8)+'px', height:(b.height+8)+'px', border:'3px solid #8C2D86',
              borderRadius:'8px', zIndex:2147483646, pointerEvents:'none',
              boxShadow:'0 0 0 4px rgba(140,45,134,.18)'});
            const p = document.createElement('div');
            p.textContent = b.n;
            const gauche = b.x - 16 < 2 ? b.x + b.width - 14 : b.x - 16;
            Object.assign(p.style, {position:'fixed', left:gauche+'px', top:Math.max(2, b.y-16)+'px',
              width:'28px', height:'28px', borderRadius:'50%', background:'#8C2D86', color:'#fff',
              font:'700 15px/28px Inter, sans-serif', textAlign:'center', zIndex:2147483647,
              pointerEvents:'none', boxShadow:'0 2px 6px rgba(0,0,0,.3)'});
            c.className = p.className = 'cga-repere';
            document.body.append(c, p);
          }
        }""",
        boites,
    )


def effacer(page: Page) -> None:
    page.evaluate("() => document.querySelectorAll('.cga-repere').forEach(n => n.remove())")


def voir(page: Page, lieu) -> None:
    """Amène un élément en haut de la fenêtre, sous l'en-tête."""
    try:
        # 9 novembre 2026 : la zone de travail défile seule, sous l'en-tête fixe.
        lieu.first.evaluate("""n => { n.scrollIntoView({block:'start'});
            let p = n.parentElement;
            while (p && !(p.scrollHeight > p.clientHeight && /auto|scroll/.test(getComputedStyle(p).overflowY))) p = p.parentElement;
            if (p) p.scrollBy(0, -20); else window.scrollBy(0, -96); }""")
    except Exception:  # noqa: BLE001
        JOURNAL.append("défilement impossible")
    page.wait_for_timeout(350)


def titre(page: Page, texte: str):
    return page.locator("h1, h2, h3", has_text=texte)


def prendre(page: Page, nom: str, reperes: list | None = None, plein: bool = False, element=None) -> None:
    if reperes:
        marquer(page, reperes)
    cible = SORTIE / f"{nom}.png"
    page.mouse.move(1435, 895)  # aucune infobulle de survol sur la capture
    if element is not None:
        element.first.screenshot(path=str(cible))
    else:
        page.screenshot(path=str(cible), full_page=plein)
    effacer(page)
    print(f"  ✓ {nom}")


def voulu(nom: str) -> bool:
    return not FILTRE or any(nom.startswith(f) for f in FILTRE)


def masquer_cle(page: Page) -> None:
    """La clé du second facteur et son code QR ne figurent jamais lisibles sur une capture :
    ils sont floutés (17 novembre 2026 : la page montre désormais un code QR)."""
    page.evaluate("""() => {
        for (const n of document.querySelectorAll('p')) {
          if (/^([A-Z2-7]{4} ){3,}[A-Z2-7]{1,4}$/.test(n.textContent.trim())) {
            n.style.filter = 'blur(6px)'; n.classList.add('cga-cle'); } }
        for (const i of document.querySelectorAll('img[alt^="Code QR"]')) i.style.filter = 'blur(6px)'; }""")


def lien_d_enrolement(courriel: str) -> str | None:
    with urllib.request.urlopen(f"{API}/transverse/courriels?code=compte.second_facteur_confirmation") as r:
        messages = json.load(r)
    liens = [m["contexte"]["lien"] for m in messages if m["destinataire"] == courriel]
    return liens[0] if liens else None


def renforcer(page: Page, profil: str) -> bool:
    """Saisit le code du moment si l'écran le demande. Vrai si la session est renforcée."""
    secret = secret_totp(profil)
    champ = page.locator('input[name="code"]:not([type=hidden])')
    if not secret or not champ.count():
        return False
    champ.first.fill(code_totp(secret))
    page.get_by_role("button", name="Renforcer la session").first.click()
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1200)
    return True


# ── préparation (idempotente) ─────────────────────────────────────────────────

class Bloc:
    """Un groupe de captures : son échec est noté au journal, il n'arrête pas le profil."""

    def __init__(self, nom: str):
        self.nom = nom

    def __enter__(self):
        return self

    def __exit__(self, genre, souci, trace):
        if souci is not None:
            ligne = str(souci).splitlines()[0][:160] if str(souci) else genre.__name__
            JOURNAL.append(f"{self.nom} : {ligne}")
            print(f"  ✗ {self.nom} : {ligne}")
        return True


def panneau(page: Page, texte: str):
    return page.locator(".panneau", has_text=texte).first


def courriels(code: str | None = None) -> list[dict]:
    adresse = f"{API}/transverse/courriels" + (f"?code={code}" if code else "")
    with urllib.request.urlopen(adresse) as r:
        return json.load(r)


def lien_dans(message: dict, motif: str) -> str | None:
    for valeur in (message.get("contexte") or {}).values():
        if isinstance(valeur, str) and motif in valeur:
            return valeur
    return None


def enroler(navigateur, profil: str, chemin: str, prefixe: str | None) -> None:
    """Associe l'application d'authentification, comme un utilisateur, par le lien reçu."""
    if secret_totp(profil):
        return
    ctx = contexte(navigateur, profil)
    page = ctx.new_page()
    aller(page, chemin)
    bouton = page.get_by_role("button", name=re.compile("Associer une application"))
    if not bouton.count():
        JOURNAL.append(f"{profil} : déjà enrôlé, secret inconnu ; réinitialiser depuis Comptes")
        ctx.close()
        return
    voir(page, bouton)
    if prefixe and voulu(prefixe):
        prendre(page, f"{prefixe}a-associer", [(bouton, 1)])
    bouton.first.click()
    page.wait_for_timeout(2500)
    if prefixe and voulu(prefixe):
        prendre(page, f"{prefixe}b-lien-envoye", [(page.get_by_text("Un lien vient d", exact=False), 1)])
    lien = lien_d_enrolement(PROFILS[profil])
    page.goto(f"{CONSOLE}/fr{lien}" if lien.startswith("/") else lien, wait_until="domcontentloaded", timeout=60_000)
    page.wait_for_timeout(2500)
    if prefixe and voulu(prefixe):
        prendre(page, f"{prefixe}c-afficher-la-cle", [(page.get_by_role("button", name="Afficher ma clé"), 1)])
    page.get_by_role("button", name="Afficher ma clé").click()
    page.wait_for_timeout(2500)
    texte = page.inner_text("body")
    secret = re.search(r"((?:[A-Z2-7]{4} ){3,}[A-Z2-7]{1,4})", texte).group(1).replace(" ", "")
    garder_secret(profil, secret)
    masquer_cle(page)
    page.locator('input[name="code"]').fill(code_totp(secret))
    if prefixe and voulu(prefixe):
        prendre(page, f"{prefixe}d-cle-et-code", [
            (page.locator('img[alt^="Code QR"]'), 1), (page.locator(".cga-cle"), 2),
            (page.locator('input[name="code"]'), 3), (page.get_by_role("button", name="Activer"), 4)], plein=True)
    page.get_by_role("button", name="Activer").click()
    page.wait_for_timeout(2500)
    print(f"  · second facteur enrôlé : {profil}")
    ctx.close()


def renforcer_ici(page: Page, profil: str) -> None:
    """Renforce la session si la page présente la porte du second facteur, puis recharge."""
    if renforcer(page, profil):
        page.wait_for_timeout(1500)
        page.reload(wait_until="networkidle")
        page.wait_for_timeout(600)


def deposer_demande(navigateur) -> None:
    """Une demande de création, déposée sur le site comme un visiteur, frais de traitement réglés."""
    ctx = contexte(navigateur, None)
    page = ctx.new_page()
    page.goto(f"{VITRINE}/fr/creer-mon-entreprise?forme=SARL#demande", wait_until="networkidle")
    page.fill("#demande-nom", "NGO Mireille")
    page.fill("#demande-tel", "699554433")
    page.fill("#demande-courriel", "mireille.ngo@exemple.cm")
    reponses = {
        "consultation_prealable": "non", "denomination_souhaitee": "NGO TRAITEUR SARL", "associes": "2",
        "capital_social": "1000000", "apports_en_nature": "non", "chiffre_affaires_prevu": "MOINS_10M",
        "salaries_prevus": "4", "quartier_siege": "Bonapriso", "siege": "Bonapriso, rue Joffre, Douala",
        "activite": "Restauration et service traiteur", "statuts_apportes": "non",
        "pieces_deja_reunies": "CNI des deux associées", "loyer_mensuel": "120000",
        "nationalite_promoteur": "CAMEROUNAISE", "profession_reglementee": "AUCUNE",
        "activite_miniere": "non", "pour_le_compte_d_un_tiers": "non",
    }
    for code, valeur in reponses.items():
        champ = page.locator(f"#declaration-{code}")
        if not champ.count():
            continue
        if champ.evaluate("e => e.tagName") == "SELECT":
            try:
                champ.select_option(valeur)
            except Exception:  # noqa: BLE001
                pass
        else:
            champ.fill(valeur)
    for ident, motif in [("region", "Littoral"), ("departement", "Wouri"), ("arrondissement", "Douala 1"), ("ville", "Douala"), ("quartier", "Bonapriso")]:
        champ = page.locator(f"#localisation-{ident}")
        if not champ.count():
            continue
        if champ.evaluate("e => e.tagName") != "SELECT":
            champ.fill(motif)
            continue
        try:
            page.wait_for_function("s => document.querySelector(s)?.options.length > 1", arg=f"#localisation-{ident}", timeout=8000)
        except Exception:  # noqa: BLE001
            pass
        valeur = champ.evaluate("""(e, m) => ([...e.options].find(o => new RegExp(m, 'i').test(o.text))
                                    || [...e.options].find(o => o.value && o.value !== '__autre__') || {}).value""", motif)
        if valeur:
            champ.select_option(valeur)
    page.locator('.formulaire-service input[type="checkbox"][required]').first.check()
    page.click('.formulaire-service button[type="submit"]')
    page.wait_for_timeout(5000)
    tel = page.locator('input[name="telephone"]').first
    if tel.count():
        tel.fill("699554433")
    payer = page.get_by_role("button", name=re.compile("Payer|Régler")).first
    if payer.count():
        payer.click()
        page.wait_for_timeout(12_000)
    ctx.close()
    print("  · demande déposée sur le site, frais réglés (paiement d'essai)")


def prendre_rendez_vous(navigateur) -> None:
    """Un visiteur préfère un rendez-vous en ligne au formulaire (créneau proposé par le site)."""
    ctx = contexte(navigateur, None)
    page = ctx.new_page()
    page.goto(f"{VITRINE}/fr/creer-mon-entreprise?forme=SARL#demande", wait_until="networkidle")
    page.get_by_text("Je préfère un rendez-vous").click()
    page.wait_for_timeout(1500)
    page.fill("#demande-nom", "EKANI Joseph")
    page.fill("#demande-tel", "677001122")
    page.fill("#demande-courriel", "joseph.ekani@exemple.cm")
    page.locator('input[name="rdv-mode"]').nth(1).check()
    page.wait_for_timeout(800)
    page.locator(".formulaire-service button[type=button]", has_text="10 h 00").nth(1).click()
    for case in page.locator('.formulaire-service input[type="checkbox"][required]').all():
        case.check()
    page.click('.formulaire-service button[type="submit"]')
    page.wait_for_timeout(5000)
    tel = page.locator('input[name="telephone"]').first
    if tel.count():
        tel.fill("677001122")
    payer = page.get_by_role("button", name=re.compile("Payer|Régler")).first
    if payer.count():
        payer.click()
        page.wait_for_timeout(12_000)
    ctx.close()
    print("  · rendez-vous en ligne pris sur le site")


def accepter_et_payer(navigateur, lien: str) -> None:
    """La cliente accepte la proforma et règle la tranche de démarrage (paiement d'essai)."""
    ctx = contexte(navigateur, None)
    page = ctx.new_page()
    page.goto(lien, wait_until="networkidle")
    if page.locator('[name="identite_declaree"]').count():
        page.fill('[name="identite_declaree"]', "NGO Mireille, associée fondatrice")
        page.check('[name="engagement"]')
        page.get_by_role("button", name=re.compile("accepte la proposition")).click()
        page.wait_for_timeout(4000)
    texte = re.sub(r"\s+", " ", page.inner_text("body"))
    total = re.search(r"Total de la procédure ([\d  ]+) FCFA", texte)
    reste = re.search(r"Reste à payer ([\d  ]+) FCFA", texte)
    if total and reste and page.locator('[name="montant"]').count():
        t = int(re.sub(r"\D", "", total[1]))
        r = int(re.sub(r"\D", "", reste[1]))
        tranche = -(-t * 70 // 100) - (t - r)
        if tranche > 0:
            page.fill('[name="telephone"]', "699554433")
            page.fill('[name="montant"]', str(tranche))
            page.get_by_role("button", name=re.compile("Payer par mobile money")).click()
            page.wait_for_timeout(12_000)
            print(f"  · tranche de démarrage réglée : {tranche} FCFA")
    ctx.close()


def souscrire_en_ligne(navigateur) -> None:
    """Une entreprise existante souscrit l'adhésion sur le site et la paie (paiement d'essai)."""
    ctx = contexte(navigateur, None)
    page = ctx.new_page()
    page.goto(f"{VITRINE}/fr/souscrire?service=ADHESION", wait_until="networkidle")
    page.select_option('select[name="formule"]', "LIBERATOIRE")
    for k, v in {"prenom": "Paul", "nom": "ETOA", "courriel": "paul.etoa@exemple.cm", "telephone": "677889911",
                 "denomination": "QUINCAILLERIE DU WOURI SARL", "niu": "M092500077123K", "chiffre_affaires": "42000000"}.items():
        page.fill(f'[name="{k}"]', v)
    page.get_by_role("button", name="Établir mon devis").click()
    page.wait_for_timeout(4000)
    page.locator('main input[type="checkbox"]').first.check()
    page.get_by_role("button", name="Payer et souscrire").click()
    page.wait_for_timeout(15_000)
    ctx.close()
    print("  · souscription en ligne payée")


# ── les écrans ────────────────────────────────────────────────────────────────

def anonyme(nav) -> None:
    ctx = contexte(nav, None)
    page = ctx.new_page()
    if voulu("01"):
        aller(page, "/connexion")
        prendre(page, "01-connexion", [
            (page.locator('input[name="courriel"]'), 1), (page.locator('input[name="motDePasse"]'), 2),
            (page.locator('button[type="submit"]'), 3), (page.get_by_role("link", name=re.compile("oubli", re.I)), 4)])
    if voulu("02"):
        aller(page, "/mot-de-passe-oublie")
        prendre(page, "02-mot-de-passe-oublie")
    ctx.close()


def superadmin_reglages(nav) -> None:
    """Les réglages de l'acquisition : faits avant toute demande (frais et seuil s'y appliquent)."""
    enroler(nav, "superadmin", "/roles", None)
    ctx = contexte(nav, "superadmin")
    page = ctx.new_page()
    aller(page, "/acquisition")
    with Bloc("57 porte"):
        # 17 novembre 2026 : l'écran avant le renforcement, avec la porte du second facteur
        # en haut et les deux notes (règle en vigueur ou par défaut, « Comment cela fonctionne »).
        code = page.locator('input[name="code"]:not([type=hidden])')
        if voulu("57") and code.count():
            notes = panneau(page, "Frais de traitement et seuil").locator(".versements__note")
            prendre(page, "57-reglages-de-l-acquisition", [(code, 1), (notes.nth(0), 2), (notes.nth(1), 3)])
    aller(page, "/comptes")
    renforcer_ici(page, "superadmin")
    aller(page, "/acquisition")
    with Bloc("57 réglages"):
        frais = panneau(page, "Frais de traitement et seuil")
        # 4 décembre 2026 : l'écran dit « Aucune règle enregistrée » (« fixée » auparavant).
        if frais.get_by_text(re.compile("Aucune règle (fixée|enregistrée)")).count():
            frais.locator('[name="frais_CREATION"]').fill("25000")
            frais.locator('[name="seuil_demarrage_pourcent"]').fill("70")
            frais.locator('[name="penalite_rendez_vous"]').fill("5000")
            for nom, valeur in [("penalite_RETARD_RETRAIT_ORIGINAUX", "10000"), ("penalite_PROFORMA_EXPIREE", "15000")]:
                if frais.locator(f'[name="{nom}"]').count():
                    frais.locator(f'[name="{nom}"]').fill(valeur)
            frais.locator('[name="motif"]').fill("Frais et seuil arrêtés par la direction le 12/11/2026.")
            if voulu("57"):
                voir(page, frais)
                prendre(page, "57a-frais-et-seuil", [
                    (frais.locator('[name="frais_CREATION"]'), 1), (frais.locator('[name="seuil_demarrage_pourcent"]'), 2),
                    (frais.locator('[name="penalite_rendez_vous"]'), 3)])
            frais.get_by_role("button", name="Enregistrer la règle").click()
            page.wait_for_timeout(2500)
            aller(page, "/acquisition")
        delais = panneau(page, "Délais de la création")
        if delais.get_by_text("Aucun délai fixé").count():
            delais.locator('[name="delai_redaction_statuts_jours"]').fill("10")
            delais.locator('[name="delai_validation_statuts_jours"]').fill("15")
            delais.locator('[name="delai_retrait_originaux_jours"]').fill("30")
            delais.locator('[name="motif"]').fill("Délais annoncés aux clients, arrêtés le 12/11/2026.")
            if voulu("57"):
                voir(page, delais)
                prendre(page, "57b-delais-de-la-creation", [(delais.get_by_role("button", name="Enregistrer les délais"), 1)])
            delais.get_by_role("button", name="Enregistrer les délais").click()
            page.wait_for_timeout(2500)
        if voulu("57") and not (SORTIE / "57a-frais-et-seuil.png").exists():
            aller(page, "/acquisition")
            frais = panneau(page, "Frais de traitement et seuil")
            voir(page, frais.locator('[name="frais_CREATION"]').locator(".."))
            prendre(page, "57a-frais-et-seuil", [
                (frais.locator('[name="frais_CREATION"]'), 1), (frais.locator('[name="seuil_demarrage_pourcent"]'), 2),
                (frais.locator('[name="penalite_rendez_vous"]'), 3)])
    ctx.close()


def comptable(nav) -> None:
    ctx = contexte(nav, "comptable")
    page = ctx.new_page()
    with Bloc("03-04"):
        if voulu("03"):
            aller(page, "/tableau-de-bord")
            prendre(page, "03-tableau-de-bord", [
                (page.locator(".selecteur__declencheur"), 1), (page.get_by_role("link", name="Retards").first, 2),
                (page.get_by_placeholder("Recherche globale"), 3), (page.locator('a[href*="notifications"]'), 4),
                (page.get_by_text("Dossiers suivis", exact=False).first.locator(".."), 5)])
        if voulu("04"):
            aller(page, "/tableau-de-bord")
            page.locator(".selecteur__declencheur").click()
            page.wait_for_timeout(500)
            prendre(page, "04-selecteur-de-dossier")
    with Bloc("05-06"):
        if voulu("05"):
            aller(page, "/plan-de-travail")
            prendre(page, "05-plan-de-travail")
        if voulu("06"):
            aller(page, "/portefeuille")
            prendre(page, "06-portefeuille-comptable", [(page.locator(".situations").first, 1)])
    with Bloc("07-11"):
        if voulu("07"):
            aller(page, "/pieces")
            prendre(page, "07-boite-de-reception", [
                (page.get_by_role("link", name="Importer des pièces").or_(page.get_by_role("button", name="Importer des pièces")), 1),
                (page.get_by_text("Bloquant", exact=True).first.locator(".."), 2),
                (page.get_by_text("Entreprise : tous").first, 3)])
        if voulu("08"):
            aller(page, "/pieces/F-2026-0424")
            prendre(page, "08-rapport-de-conformite", [
                (page.get_by_text("Anomalie bloquante", exact=False).first, 1),
                (page.get_by_text("Données extraites").first, 2), (page.get_by_text("MAJEUR").first, 3)])
            voir(page, page.get_by_text("Trace du contrôle"))
            prendre(page, "08b-trace-du-controle", [(page.get_by_text("Trace du contrôle").first, 1)])
        if voulu("09"):
            aller(page, "/pieces/attendues")
            prendre(page, "09-pieces-attendues", [(page.get_by_text("Rattacher la pièce reçue").first, 1)])
        if voulu("10"):
            aller(page, "/pieces/relancer")
            prendre(page, "10-relancer-un-adherent")
            voir(page, page.get_by_text("Envoyer", exact=True).first)
            prendre(page, "10b-message-de-relance", [(page.get_by_text("Application", exact=True).first.locator(".."), 1),
                                                     (page.get_by_role("button", name="Envoyer maintenant"), 2)])
        if voulu("11"):
            aller(page, "/conformite/file")
            prendre(page, "11-file-d-anomalies")
    with Bloc("12"):
        if voulu("12"):
            aller(page, "/comptabilite/saisie", AGRO)
            # 4 décembre 2026 : l'explication repliée « À quoi sert la saisie ? », dépliée.
            apropos = page.locator("details", has=page.locator("summary", has_text="À quoi sert la saisie")).first
            if apropos.count():
                apropos.locator("summary").click()
                page.wait_for_timeout(400)
                voir(page, page.get_by_text("Nouvelle écriture").first)
                prendre(page, "12c-a-quoi-sert-la-saisie", [(apropos.locator("summary"), 1)])
                apropos.locator("summary").click()
                page.wait_for_timeout(300)
            page.select_option('select[name="journal"]', "AC")
            page.fill('input[name="date_operation"]', "2026-09-12")
            page.fill('input[name="libelle"]', "IMPRIMERIE DU LITTORAL, facture du 12/09/2026")
            comptes = page.locator('[name^="compte-"]')
            libelles = page.locator('[name^="libelle-"]')
            sens = page.locator('[name^="sens-"]')
            montants = page.locator('[name^="montant-"]')
            for i, (c, l, s, m) in enumerate([("605", "Ramettes et cartouches", "D", "100000"),
                                              ("4451", "TVA récupérable", "D", "19250"),
                                              ("401", "IMPRIMERIE DU LITTORAL", "C", "119250")]):
                comptes.nth(i).fill(c)
                libelles.nth(i).fill(l)
                try:
                    if sens.nth(i).evaluate("e => e.tagName") == "SELECT":
                        options = sens.nth(i).evaluate("e => [...e.options].map(o => o.value)")
                        choix = [o for o in options if o.upper().startswith(s)]
                        sens.nth(i).select_option(choix[0] if choix else options[0])
                except Exception:  # noqa: BLE001
                    JOURNAL.append("12 : sens non réglé")
                montants.nth(i).fill(m)
            page.keyboard.press("Tab")
            page.wait_for_timeout(400)
            voir(page, page.get_by_text("Nouvelle écriture"))
            prendre(page, "12-saisie-d-ecriture", [
                (page.locator('select[name="journal"]'), 1), (comptes.nth(0), 2),
                (page.get_by_text("équilibrée", exact=True).first, 3),
                (page.get_by_role("button", name="Enregistrer en brouillon"), 4)])
            voir(page, page.get_by_text("Dernières écritures"))
            prendre(page, "12b-dernieres-ecritures", [(page.get_by_role("button", name="Contre-passer").first, 1)])
    with Bloc("13"):
        if voulu("13"):
            aller(page, "/comptabilite", AGRO)
            livres = panneau(page, "Livres et exports")
            if livres.evaluate("n => n.tagName") == "DETAILS" and not livres.evaluate("n => n.open"):
                livres.locator("summary").first.click()
                page.wait_for_timeout(500)
            voir(page, livres)
            prendre(page, "13-balance-et-livres", [
                (page.get_by_text("Livre-journal (PDF)").first, 1), (page.get_by_text("Balance auxiliaire clients", exact=False).first, 2),
                (page.get_by_text("Achats par fournisseur", exact=False).first, 3)])
            aller(page, "/comptabilite", AGRO)
            voir(page, panneau(page, "Calculée sur les écritures validées"))
            prendre(page, "13b-balance-generale")
    with Bloc("14"):
        if voulu("14"):
            aller(page, "/comptabilite/immobilisations", BATIMENT)
            if page.get_by_text("Aucun bien au registre", exact=False).count():
                page.get_by_role("button", name="Saisir une immobilisation").first.click()
                page.wait_for_timeout(500)
                f = page.locator("form", has=page.locator('[name="valeur_origine"]')).first
                f.locator('[name="code"]').fill("INFO-01")
                f.locator('[name="libelle"]').fill("Ordinateurs portables du bureau d'études (3 postes)")
                f.locator('[name="categorie"]').select_option("24")
                f.locator('[name="valeur_origine"]').fill("2400000")
                f.locator('[name="mise_en_service"]').fill("2026-03-01")
                f.locator('[name="duree_annees"]').fill("3")
                f.locator('[name="fournisseur"]').fill("ETS INFOTECH DOUALA")
                voir(page, f)
                prendre(page, "14b-saisir-une-immobilisation", [(f.locator('[name="valeur_origine"]'), 1),
                                                                 (f.get_by_role("button", name="Enregistrer au registre"), 2)])
                f.get_by_role("button", name="Enregistrer au registre").click()
                page.wait_for_timeout(2500)
                aller(page, "/comptabilite/immobilisations", BATIMENT)
            prendre(page, "14-immobilisations", [(page.get_by_role("button", name=re.compile("Ajouter un bien")).first, 1),
                                                 (page.get_by_role("button", name=re.compile("Passer la dotation")).first, 2)])
    with Bloc("15-17"):
        if voulu("15"):
            aller(page, "/comptabilite/rapprochement", AGRO)
            prendre(page, "15-rapprochement-bancaire")
        if voulu("16"):
            aller(page, "/comptabilite/cloture", AGRO)
            prendre(page, "16-cloture-mensuelle")
            voir(page, page.get_by_text("Transmission au réviseur"))
            prendre(page, "16b-transmission", [(page.get_by_role("button", name="Transmettre au réviseur"), 1)])
        if voulu("17"):
            aller(page, "/comptabilite/echange", AGRO)
            prendre(page, "17-echange-logiciel")
    with Bloc("18-19"):
        if voulu("18"):
            aller(page, "/social", AGRO)
            prendre(page, "18-paie-du-mois", [(page.get_by_text("Enregistrer le groupe").first, 1),
                                              (page.locator("a, button", has_text="Embaucher un salarié").first, 2)])
            voir(page, titre(page, "Fichier du personnel"))
            prendre(page, "18b-fichier-du-personnel", [(page.get_by_role("link", name="Bulletin").first, 1),
                                                        (page.get_by_role("button", name="Nouveau contrat").first, 2)])
        if voulu("19"):
            aller(page, f"/social?dossier={AGRO}&annee=2026&mois=9&bulletin=SAL-0002", AGRO)
            bulletin = titre(page, "Bulletin de ")
            if bulletin.count():
                voir(page, bulletin)
            prendre(page, "19-bulletin-de-paie")
    with Bloc("20-25"):
        if voulu("20"):
            aller(page, "/obligations", AGRO)
            prendre(page, "20-echeancier")
        if voulu("21"):
            aller(page, "/obligations/declarations", AGRO)
            prendre(page, "21-declaration-de-tva", [(page.get_by_text("Étape 4").first.locator(".."), 1),
                                                    (page.get_by_text("n’est pas en état d’être déposé", exact=False).first, 2)])
        if voulu("22"):
            aller(page, "/cloture", AGRO)
            prendre(page, "22-liasse-fiscale", [(page.get_by_text("Les trois contrôles", exact=False).first, 1),
                                                (page.get_by_text("Du résultat comptable au résultat fiscal").first, 2)])
            voir(page, titre(page, "Déclaration statistique et fiscale"))
            prendre(page, "22b-dsf", [(page.get_by_role("button", name="Préparer la DSF"), 1),
                                      (page.get_by_text("Télécharger la DSF au format DGI", exact=False).first, 2),
                                      (page.get_by_text("Pièces à joindre", exact=False).first, 3)])
        if voulu("23"):
            aller(page, "/referentiel")
            prendre(page, "23-referentiel")
        if voulu("24"):
            aller(page, "/obligations/veille-des-seuils")
            prendre(page, "24-veille-des-seuils")
        if voulu("25"):
            aller(page, "/notifications")
            prendre(page, "25-notifications")
        if voulu("45"):
            aller(page, "/pilotage")
            prendre(page, "45-acces-reserve")
    ctx.close()


def reviseur(nav) -> None:
    enroler(nav, "reviseur", "/obligations", "26")
    ctx = contexte(nav, "reviseur")
    page = ctx.new_page()
    with Bloc("27"):
        if voulu("27"):
            aller(page, f"/portefeuille/{BATIMENT}")
            prendre(page, "27-fiche-du-dossier", [(page.get_by_text("Attestation d’adhésion (PDF)").first, 1)])
            voir(page, titre(page, "Fiche signalétique de la DSF"))
            prendre(page, "27b-fiche-signaletique")
            voir(page, titre(page, "Honoraires"))
            prendre(page, "27c-honoraires-et-acces")
            voir(page, titre(page, "Documents à échéance"))
            prendre(page, "27d-documents-a-echeance")
    with Bloc("28"):
        if voulu("28"):
            aller(page, f"/obligations?dossier={BATIMENT}", BATIMENT)
            voir(page, titre(page, "Payées par le cabinet"))
            prendre(page, "28-fonds-confies", [(page.get_by_role("button", name="Arrêter le montant").first, 1)])
            voir(page, titre(page, "Constater un dépôt"))
            prendre(page, "28b-code-du-second-facteur", [(page.locator('input[name="code"]'), 1),
                                                          (page.get_by_role("button", name="Renforcer la session"), 2)])
            if renforcer(page, "reviseur"):
                voir(page, titre(page, "Constater un dépôt"))
                prendre(page, "28c-constater-un-depot")
    with Bloc("29"):
        if voulu("29"):
            aller(page, f"/cloture?dossier={NGUEMA}&exercice=2025", NGUEMA)
            voir(page, titre(page, "Déclaration statistique et fiscale"))
            prendre(page, "29-dsf-a-preparer")
            smt = page.get_by_text("Format DGI", exact=False).first
            if smt.count():
                voir(page, smt)
                prendre(page, "29b-dsf-smt-format-dgi", [(page.get_by_text("Télécharger la DSF", exact=False).first, 1)])
    with Bloc("30-31"):
        if voulu("30"):
            aller(page, "/comptabilite/revues")
            prendre(page, "30-revue-des-dossiers")
        if voulu("31"):
            aller(page, "/conformite/qualite")
            prendre(page, "31-qualite-des-regles")
    ctx.close()


def direction(nav) -> None:
    ctx = contexte(nav, "direction")
    page = ctx.new_page()
    aller(page, "/acquisition")
    fiche = page.locator('a[href*="/acquisition/"]', has_text="NGO Mireille")
    if not fiche.count():
        deposer_demande(nav)
        aller(page, "/acquisition")
    with Bloc("32-34 demande"):
        if voulu("32"):
            prendre(page, "32-demandes-entrantes", [(fiche, 1)])
        fiche.first.click()
        page.wait_for_url(re.compile(r"/acquisition/.+"))
        page.wait_for_load_state("networkidle")
        adresse = page.url
        if voulu("33"):
            prendre(page, "33-demande-et-premier-echange", [(page.get_by_text("Ce que le visiteur a écrit").first, 1)])
        joint = page.get_by_role("button", name=re.compile("joint le client"))
        if joint.count():
            f = page.locator("form", has=joint)
            for t in f.locator("textarea").all():
                t.fill("Appel du 12/11 : projet confirmé, deux associées, statuts à rédiger par le cabinet.")
            if voulu("33"):
                voir(page, panneau(page, "Premier échange"))
                prendre(page, "33c-premier-echange", [(joint, 1)])
            joint.click()
            page.wait_for_timeout(2000)
            page.goto(adresse, wait_until="networkidle")
        qualif = panneau(page, "Qualification")
        if voulu("33"):
            voir(page, qualif)
            prendre(page, "33b-qualification-preremplie", [(page.get_by_text("dit par le client sur le site").first, 1)])
        if page.get_by_role("button", name="Enregistrer les réponses").count():
            vides = page.evaluate("""() => [...document.querySelectorAll('[name^="q_"]')].filter(e => !e.value)
                                     .map(e => ({name: e.name, tag: e.tagName, type: e.type}))""")
            valeurs = {"q_arrondissement_siege": "Douala 1er", "q_ville_siege": "Douala", "q_quartier_siege": "Bonapriso",
                       "q_pages_statuts": "7"}
            for c in vides:
                champ = page.locator(f'[name="{c["name"]}"]').first
                try:
                    if c["tag"] == "SELECT":
                        champ.select_option(index=1)
                    else:
                        champ.fill(valeurs.get(c["name"], "2" if c["type"] == "number" else "Néant"))
                except Exception:  # noqa: BLE001
                    pass
            page.get_by_role("button", name="Enregistrer les réponses").click()
            page.wait_for_timeout(2500)
            page.goto(adresse, wait_until="networkidle")
        calculer = page.get_by_role("button", name=re.compile("Calculer l.intervalle"))
        if calculer.count() and not page.get_by_role("button", name="Émettre la proforma").count():
            calculer.click()
            page.wait_for_timeout(2500)
            page.goto(adresse, wait_until="networkidle")
        apropos = page.locator("details", has=page.locator("summary", has_text="À quoi sert le chiffrage")).first
        if voulu("34") and apropos.count():
            # 4 décembre 2026 : l'explication repliée du panneau Chiffrage, dépliée.
            apropos.locator("summary").click()
            page.wait_for_timeout(400)
            voir(page, panneau(page, "Chiffrage"))
            prendre(page, "34c-a-quoi-sert-le-chiffrage", [(apropos.locator("summary"), 1)])
            apropos.locator("summary").click()
            page.wait_for_timeout(300)
        emettre = page.get_by_role("button", name="Émettre la proforma")
        if emettre.count():
            fp = page.locator("form", has=emettre)
            if voulu("34"):
                voir(page, page.get_by_text("Score de charge").first)
                prendre(page, "34-proforma-apercu", [(calculer, 1), (page.get_by_text("Aperçu avant émission").first, 2)])
                voir(page, emettre)
                page.wait_for_timeout(200)
                prendre(page, "34b-proforma-emission", [(page.get_by_text("TOTAL GENERAL").first.locator(".."), 1),
                                                        (emettre, 2)])
            motif = fp.locator('[name="motif"]').first
            if motif.count():
                motif.fill("Tarif du modèle de proforma du cabinet (SARL avec suivi de douze mois).")
            envoi = fp.locator('input[name="envoyer_par_courriel"]')
            if envoi.count():
                envoi.check()
            emettre.click()
            page.wait_for_timeout(4000)
            page.goto(adresse, wait_until="networkidle")
        # La cliente accepte et paie la tranche de démarrage.
        if not page.get_by_text("Seuil de démarrage atteint", exact=False).count():
            envois = [m for m in courriels() if m["destinataire"] == "mireille.ngo@exemple.cm"]
            liens = [lien_dans(m, "/proforma/") for m in envois]
            liens = [l for l in liens if l]
            if liens:
                accepter_et_payer(nav, liens[-1])
                page.goto(adresse, wait_until="networkidle")
        if voulu("58"):
            vers = panneau(page, "Versements")
            voir(page, vers)
            prendre(page, "58-versements")
            pen = panneau(page, "Pénalités de retard")
            voir(page, pen)
            prendre(page, "58b-penalites", [(pen.get_by_role("button", name="Appliquer la pénalité"), 1)])
    with Bloc("62-63 rendez-vous"):
        if voulu("62"):
            aller(page, "/acquisition/rendez-vous")
            if page.get_by_text("Aucun rendez-vous prévu").count():
                prendre_rendez_vous(nav)
                aller(page, "/acquisition/rendez-vous")
            prendre(page, "62-rendez-vous", [(page.get_by_role("button", name="Poser le lien").first, 1),
                                             (page.locator('select[name="issue"]').first, 2)])
            voir(page, titre(page, "Agenda"))
            prendre(page, "62b-agenda", [(page.get_by_role("button", name="Enregistrer l'agenda"), 1)])
        if voulu("63"):
            aller(page, "/acquisition/nouvelle")
            prendre(page, "63-nouvelle-demande-au-cabinet", [(page.locator('select').first, 1),
                                                             (page.get_by_role("button", name="Enregistrer la demande"), 2)])
    with Bloc("35-39 pilotage"):
        if voulu("35"):
            aller(page, "/tableau-de-bord")
            prendre(page, "35-tableau-de-bord-direction")
        if voulu("36"):
            aller(page, "/pilotage")
            voir(page, titre(page, "Dossiers par risque"))
            prendre(page, "36-pilotage-dossiers-a-risque")
        if voulu("64"):
            aller(page, "/pilotage")
            prendre(page, "64-conformite-du-centre", [(page.get_by_text("Liste des adhérents (Excel)").first, 1)])
        if voulu("37"):
            aller(page, f"/pilotage/{BATIMENT}")
            prendre(page, "37-pilotage-detail")
        if voulu("38"):
            aller(page, "/pilotage/charge")
            prendre(page, "38-charge-et-production")
        if voulu("39"):
            aller(page, "/pilotage/rapports")
            prendre(page, "39-rapport-mensuel")
        if voulu("61"):
            aller(page, "/retards")
            prendre(page, "61-retards")
    with Bloc("40-46"):
        if voulu("40"):
            aller(page, "/tarifs")
            prendre(page, "40-tarifs", [(page.get_by_text("Fixer ce prix").first, 1)])
        if voulu("41"):
            aller(page, "/offres-de-poste")
            if not page.get_by_text("Comptable confirmé").count():
                page.get_by_role("button", name="Rédiger une offre").click()
                f = page.locator("form.offres__formulaire")
                f.locator("input[name=intitule]").fill("Comptable confirmé")
                f.locator("input[name=lieu]").fill("Douala, Akwa")
                f.locator("textarea[name=description]").click()
                page.keyboard.type("Rejoindre l'équipe de tenue comptable et fiscale.")
                f.locator("textarea").nth(1).click()
                page.keyboard.type("Trois ans d'expérience en cabinet, maîtrise du SYSCOHADA révisé.")
                page.wait_for_timeout(400)
                voir(page, f)
                prendre(page, "41-rediger-une-offre", [(f.locator("input[name=intitule]"), 1),
                                                       (f.get_by_role("button", name="Aperçu").last, 2),
                                                       (f.get_by_role("button", name="Rédiger en brouillon"), 3)])
                f.get_by_role("button", name="Rédiger en brouillon").click()
                page.wait_for_load_state("networkidle")
                page.wait_for_timeout(1000)
            aller(page, "/offres-de-poste")
            prendre(page, "41b-offres-du-cabinet", [(page.get_by_role("button", name="Publier sur le site").first, 1)])
        if voulu("42"):
            aller(page, "/caisse")
            prendre(page, "42-caisse-direction")
        if voulu("44"):
            aller(page, "/conformite")
            prendre(page, "44-journal-des-derogations")
        if voulu("46"):
            aller(page, "/portefeuille")
            prendre(page, "46-portefeuille-direction", [(page.get_by_text("Résilier").first, 1)])
    ctx.close()


def souscription(nav) -> None:
    """Souscription en ligne : prix fixé, paiement sur le site, accès ouvert, file « à inscrire »."""
    if not any(voulu(n) for n in ("43", "60")):
        return
    d = contexte(nav, "direction").new_page()
    aller(d, "/portefeuille")
    if d.get_by_text("QUINCAILLERIE DU WOURI", exact=False).count():
        pass
    else:
        aller(d, "/tarifs")
        ligne = d.locator('[role="row"]', has_text="Impôt général synthétique").first
        if ligne.get_by_role("button", name="Fixer ce prix").count():
            ligne.get_by_role("button", name="Fixer ce prix").click()
            d.wait_for_timeout(500)
            ff = d.locator("form", has=d.get_by_role("button", name="Fixer le prix")).first
            ff.locator('[name="motif"]').fill("Prix de la formule IGS arrêté par la direction le 04/12/2026.")
            ff.locator('[name="confirmation"]').check()
            if voulu("40"):
                voir(d, ff)
                prendre(d, "40b-fixer-le-prix", [(ff.get_by_role("button", name="Fixer le prix"), 1)])
            ff.get_by_role("button", name="Fixer le prix").click()
            d.wait_for_timeout(2500)
        aller(d, "/souscriptions")
        if not d.get_by_text("QUINCAILLERIE DU WOURI", exact=False).count():
            souscrire_en_ligne(nav)
            aller(d, "/souscriptions")
        if voulu("43"):
            prendre(d, "43-souscriptions")
        enroler(nav, "administrateur", "/comptes", None)
        a = contexte(nav, "administrateur").new_page()
        aller(a, "/souscriptions")
        renforcer_ici(a, "administrateur")
        ouvrir = a.get_by_text("Vérifier et ouvrir l’accès").first
        if ouvrir.count():
            ouvrir.click()
            a.wait_for_timeout(500)
            fo = a.locator("form", has=a.get_by_role("button", name="Ouvrir l’accès")).first
            fo.locator('[name="verification"]').fill("RCCM et CNI du gérant vérifiés sur pièces au cabinet le 12/11/2026.")
            fo.locator('[name="confirmation"]').check()
            if voulu("43"):
                voir(a, fo)
                prendre(a, "43b-verifier-et-ouvrir", [(fo.get_by_role("button", name="Ouvrir l’accès"), 1)])
            fo.get_by_role("button", name="Ouvrir l’accès").click()
            a.wait_for_timeout(3000)
        a.context.close()
    aller(d, "/portefeuille")
    if voulu("60"):
        file = panneau(d, "à inscrire")
        if file.count():
            voir(d, file)
            prendre(d, "60-entreprises-a-inscrire", [(file.get_by_role("button", name="Inscrire au portefeuille").first, 1)])
            file.get_by_role("button", name="Inscrire au portefeuille").first.click()
            d.wait_for_timeout(600)
            voir(d, file.locator("form").first)
            prendre(d, "60b-inscription-preremplie", [(file.locator('[name="niu"]').first, 1)])
    d.context.close()


def clientele(nav) -> None:
    ctx = contexte(nav, "clientele")
    page = ctx.new_page()
    with Bloc("47-48 création"):
        if voulu("47"):
            aller(page, "/creation-entreprise")
            # 17 novembre 2026 : le panneau « En attente du seuil de démarrage » (repère 2) ne
            # paraît qu'avec une création acceptée sous son seuil, ou sans règle enregistrée.
            prendre(page, "47-pipeline-de-creation", [
                (page.get_by_text("Ouvrir un dossier de création").first, 1),
                (panneau(page, "En attente du seuil de démarrage").locator("a, strong").first, 2)])
        if voulu("48"):
            aller(page, "/creation-entreprise")
            page.locator('a[href*="/creation-entreprise/"]', has_text="TECHNO SERVICES").first.click()
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(600)
            prendre(page, "48-dossier-de-creation", [(page.get_by_text("Ce qui bloque").first, 1),
                                                     (page.get_by_role("button", name=re.compile("^Passer à")).first, 2),
                                                     (page.get_by_text("Copier le lien").first, 3)])
            voir(page, titre(page, "Pièces de constitution"))
            prendre(page, "48b-pieces-de-constitution", [(page.get_by_role("button", name="Marquer reçue").first, 1),
                                                         (page.get_by_text("Choisir un fichier").first, 2)])
            delais = page.get_by_text("Statuts transmis", exact=False).first
            if delais.count():
                voir(page, delais)
                prendre(page, "48d-delais-et-jalons", [(delais, 1)])
            voir(page, titre(page, "Identifiants délivrés"))
            prendre(page, "48c-identifiants-et-jalons")
            # 4 décembre 2026 : le RCCM et le NIU saisis au format, puis le justificatif de la DGI.
            ident = page.locator("form", has=page.get_by_role("button", name="Enregistrer les identifiants")).first
            if ident.count() and not page.get_by_text("Justificatif de la DGI", exact=True).count():
                ident.locator('[name="rccm"]').fill("RC/DLA/2026/B/9001")
                ident.locator('[name="rccm_obtenu_le"]').fill("2026-11-30")
                ident.locator('[name="niu"]').fill("M112600090017R")
                ident.locator('[name="niu_obtenu_le"]').fill("2026-12-02")
                ident.get_by_role("button", name="Enregistrer les identifiants").click()
                page.wait_for_timeout(2500)
                page.reload(wait_until="networkidle")
                page.wait_for_timeout(800)
            bloc = page.get_by_text("Justificatif de la DGI", exact=True).first
            if bloc.count():
                forme = page.locator("form", has=page.locator('input[name="code"][value="CAPTURE_DGI"]')).first
                fichier = forme.locator('input[type="file"]')
                if fichier.count() and SPECIMEN_DGI.exists():
                    fichier.set_input_files(str(SPECIMEN_DGI))
                    page.wait_for_timeout(800)
                voir(page, titre(page, "Identifiants délivrés"))
                prendre(page, "48e-justificatif-de-la-dgi", [
                    (forme.get_by_role("button", name=re.compile("Joindre|Marquer|Remplacer")), 1)])
            else:
                JOURNAL.append("48e : bloc « Justificatif de la DGI » absent")
    with Bloc("49 missions"):
        if voulu("49"):
            aller(page, "/missions")
            if not page.locator('a[href*="/missions/"]').count():
                page.fill('input[name="objet"]', "Bail du dépôt de Bonabéri, avant signature")
                page.fill('input[name="client"]', "SARL BATIMENT PLUS")
                page.fill('input[name="client_courriel"]', "jp.nkoa@batimentplus.cm")
                page.locator('input[name="fichier"]').set_input_files(str(PIECES / "contrat-bail-specimen.pdf"))
                prendre(page, "49-ouvrir-une-mission", [(page.locator('select[name="prestation"], select').first, 1),
                                                        (page.locator('input[name="objet"]'), 2),
                                                        (page.get_by_role("button", name="Ouvrir la mission"), 3)])
                page.get_by_role("button", name="Ouvrir la mission").click()
                page.wait_for_load_state("networkidle")
                page.wait_for_timeout(1500)
            aller(page, "/missions")
            mission = page.locator('a[href*="/missions/"]').first
            if mission.count():
                mission.click()
                page.wait_for_load_state("networkidle")
                page.wait_for_timeout(800)
                prendre(page, "49b-mission-ouverte")
                ajout = page.get_by_role("button", name="+ Ajouter un point à la main")
                if ajout.count():
                    voir(page, ajout)
                    prendre(page, "49c-points-d-analyse", [(ajout, 1)])
    ctx.close()


def caisse(nav) -> None:
    ctx = contexte(nav, "caisse")
    page = ctx.new_page()
    with Bloc("50 caisse"):
        if voulu("50"):
            aller(page, "/caisse")
            prendre(page, "50-caisse")
            voir(page, titre(page, "À encaisser").last)
            prendre(page, "50c-a-encaisser", [(page.get_by_role("button", name="Encaisser").first, 1)])
            voir(page, titre(page, "Honoraires des adhérents"))
            prendre(page, "50b-encaisser-des-honoraires", [
                (page.get_by_text("Référence du reçu").last, 1), (page.get_by_role("button", name="Encaisser").last, 2)])
    ctx.close()


def administrateur(nav) -> None:
    enroler(nav, "administrateur", "/comptes", None)
    ctx = contexte(nav, "administrateur")
    page = ctx.new_page()
    with Bloc("51 comptes"):
        if voulu("51"):
            aller(page, "/comptes")
            renforcer_ici(page, "administrateur")
            prendre(page, "51-comptes-et-habilitations", [(page.get_by_role("button", name=re.compile("Inviter un collaborateur")).first, 1)])
            voir(page, titre(page, "Comptes").last)
            prendre(page, "51b-liste-des-comptes", [(page.get_by_role("button", name="Suspendre").first, 1)])
            voir(page, titre(page, "Habilitations du jour"))
            prendre(page, "51c-habilitations", [(page.get_by_text("Confier un dossier").first, 1),
                                                 (page.get_by_text("Fermer ce rôle").first, 2)])
            aller(page, "/comptes")
            page.get_by_role("button", name=re.compile("Inviter un collaborateur")).first.click()
            page.wait_for_timeout(600)
            voir(page, page.locator("form", has=page.get_by_role("button", name="Envoyer l’invitation").or_(
                page.get_by_role("button", name="Envoyer l'invitation"))).first)
            prendre(page, "51d-inviter")
            aller(page, "/comptes")
            ligne = page.locator("[role=row]", has_text=PROFILS["reviseur"]).first
            bouton = ligne.get_by_role("button", name="Réinitialiser")
            if bouton.count():
                bouton.click()
                ligne.locator('textarea[name="motif"]').fill("Téléphone perdu signalé le 10/11/2026, vérifié par appel à la titulaire.")
                voir(page, ligne)
                prendre(page, "51e-reinitialiser-second-facteur", [(ligne.locator('textarea[name="motif"]'), 1),
                                                                    (ligne.get_by_role("button", name="Retirer le second facteur"), 2)])
                if os.environ.get("CGA_GUIDE_RETIRER") == "1":
                    # Pour rephotographier l'association (26) : le second facteur de la réviseure est retiré.
                    ligne.locator('input[name="confirmation"]').check()
                    ligne.get_by_role("button", name="Retirer le second facteur").click()
                    page.wait_for_timeout(2500)
                    fichier = DOSSIER / "totp.json"
                    donnees = json.loads(fichier.read_text())
                    donnees.pop("reviseur", None)
                    fichier.write_text(json.dumps(donnees))
                    (DOSSIER / "reviseur.json").unlink(missing_ok=True)
                    print("  · second facteur de la réviseure retiré")
    with Bloc("52-53"):
        if voulu("52"):
            aller(page, "/roles")
            prendre(page, "52-matrice-lecture")
        if voulu("53"):
            aller(page, "/exploitation")
            prendre(page, "53-exploitation")
    ctx.close()


def superadmin(nav) -> None:
    ctx = contexte(nav, "superadmin")
    page = ctx.new_page()
    with Bloc("54 rôles"):
        if voulu("54"):
            aller(page, "/roles")
            prendre(page, "54-matrice-des-roles", [(page.locator('input[name="code"]:not([type=hidden])'), 1)])
            renforcer_ici(page, "superadmin")
            bouton = page.get_by_role("button", name="+ Créer un rôle du cabinet")
            if bouton.count():
                bouton.click()
                page.wait_for_timeout(500)
                libelle = page.locator('input[name="libelle"]').first
                libelle.fill("Ressources humaines")
                for droit in ["Éditer le site et les offres de poste", "Traiter les candidatures (CV, réponses)"]:
                    try:
                        page.get_by_label(droit).last.check()
                    except Exception:  # noqa: BLE001
                        JOURNAL.append(f"54 : droit introuvable {droit}")
                voir(page, libelle)
                prendre(page, "54b-creer-un-role", [(libelle, 1), (page.get_by_role("button", name="Créer le rôle"), 2)])
    with Bloc("55 règlement"):
        if voulu("55"):
            aller(page, "/portefeuille")
            renforcer_ici(page, "superadmin")
            regle = page.locator("details", has_text="règle de dépassement").first
            if regle.count():
                regle.locator("summary").click()
                page.wait_for_timeout(300)
                voir(page, page.locator(".situations").first)
                prendre(page, "55-regle-de-depassement", [(regle.locator('input[name="delai_jours"]'), 1),
                                                          (regle.locator('input[name="acces_client_mois"]'), 2),
                                                          (regle.locator('input[name="preavis_acces_jours"]'), 3)])
            aller(page, f"/portefeuille/{BATIMENT}")
            renforcer_ici(page, "superadmin")
            grace = page.locator("details", has_text="Accorder une grâce").first
            if grace.count():
                grace.locator("summary").click()
                page.wait_for_timeout(300)
                grace.locator('input[name="motif"]').fill("Client fidèle depuis 2022 : règlement promis au guichet avant la fin du mois.")
                voir(page, panneau(page, "Faveurs"))
                prendre(page, "55b-accorder-une-grace", [(grace.locator('input[name="jusqu_au"]'), 1),
                                                         (grace.locator('input[name="motif"]'), 2)])
    ctx.close()


def fiscaliste(nav) -> None:
    ctx = contexte(nav, "fiscaliste")
    page = ctx.new_page()
    with Bloc("56 référentiel"):
        if voulu("56"):
            aller(page, "/referentiel")
            valider = page.get_by_role("button", name="Valider cette version").first
            voir(page, valider)
            prendre(page, "56-valider-une-valeur", [(valider, 1)])
            construire = titre(page, "Règles construites par le cabinet")
            voir(page, construire)
            prendre(page, "56c-construire-une-regle", [(page.get_by_text("Éprouver sur les factures").first, 1)])
    ctx.close()


def principal() -> int:
    SORTIE.mkdir(exist_ok=True)
    DOSSIER.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        nav = p.chromium.launch(channel=os.environ.get("CGA_NAVIGATEUR", "chrome"), args=["--lang=fr-FR"],
                                env={**os.environ, "LANGUAGE": "fr_FR", "LANG": "fr_FR.UTF-8"})
        for etape in (anonyme, superadmin_reglages, comptable, reviseur, direction, souscription, clientele, caisse,
                      administrateur, superadmin, fiscaliste):
            try:
                etape(nav)
            except Exception as souci:  # noqa: BLE001
                JOURNAL.append(f"{etape.__name__} : {str(souci).splitlines()[0][:160]}")
                print(f"  ✗ {etape.__name__} : {str(souci).splitlines()[0][:160]}")
        nav.close()
    if JOURNAL:
        print("\nÀ revoir :\n  " + "\n  ".join(JOURNAL))
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
