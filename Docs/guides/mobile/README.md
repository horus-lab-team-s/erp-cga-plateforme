# Guide d'utilisation de l'application mobile adhérent

- `guide-mobile.html` : la source du guide (A4, polices et logo lus dans `../../../../erp-cga-mobile/assets`).
- `Guide-utilisation-application-mobile-CGA.pdf` : le PDF livré (A4, 28 pages, version 1.4 du 4 décembre 2026, application 1.0.2).
- `../collection.css`, `../mise_en_page.py` : la charte commune aux trois guides et l'impression (césure, pied, signets, compression).
- `captures/` : les écrans (barre d'état du téléphone retirée).
- `facture-fictive.jpg` : la facture inventée qui sert aux aperçus de dépôt.
- `fabriquer.py` : refait le PDF.

## Refaire le PDF

```bash
python3 fabriquer.py
```

Deux passes de `google-chrome --headless=new --no-pdf-header-footer` : la première lit
(avec `pdftotext`) la page de chaque chapitre, la seconde l'écrit dans le sommaire. Ghostscript compresse, puis pypdf et reportlab
ajoutent le pied de page, les signets et les métadonnées.

## Refaire les captures

Toutes les captures de l'application viennent du banc, sans téléphone, sauf deux :
`vitrine.png` (téléphone : sur le banc, le bouton « Se connecter », sans police déclarée,
se dessine en rectangles) et `installer-depuis-le-site.png` (capture du site, rognée au-dessus
des empreintes SHA-256, qui changent à chaque version).

Depuis `erp-cga-mobile` :

```bash
# Le reçu de dépôt fictif, servi en image (le lecteur de PDF ne tourne pas sous Linux) :
(cd ../erp-cga-backend && .venv/bin/python -c "
from datetime import datetime; from decimal import Decimal
from app.contextes.obligations.adaptateurs.sortant.document_recu_de_depot import rendre_le_recu_de_depot as r
open('/tmp/recu.pdf','wb').write(r(denomination='SARL BATIMENT PLUS', niu='M081234567890P',
  titre='Cotisations sociales CNPS', periode='septembre 2026', guichet='CNPS',
  numero='CNPS-2026-09-118941', depose_le=datetime(2026,10,13,9,0),
  montant=Decimal('412500'), verifiable=True))") && pdftoppm -r 110 -png -singlefile /tmp/recu.pdf /tmp/recu
FACTURE=$PWD/../erp-cga-plateforme/Docs/guides/mobile/facture-fictive.jpg
APERCUS=/tmp/apercus FACTURE=$FACTURE RECU=/tmp/recu.png flutter test test/apercus/guide_complet_test.dart
APERCUS=/tmp/apercus FACTURE=$FACTURE flutter test test/apercus/guide_test.dart
APERCUS=/tmp/sombre SOMBRE=1 FACTURE=$FACTURE RECU=/tmp/recu.png flutter test test/apercus/guide_complet_test.dart
```

- `guide_complet_test.dart` pose la vraie coquille sur un dossier fictif et rend tous les
  écrans du guide sous leur nom définitif (sauf `vitrine`, à ne pas copier), dont
  `honoraires-preavis` et `honoraires-suspendu`.
- `guide_test.dart` rend `apercu-photo`, `apercu-scan` et `apercu-formulaire` (ce dernier
  rogné au formulaire, y de 1085 à 2730).
- Thème sombre : `accueil-haut` et `plus` du dossier `/tmp/sombre`, copiés en
  `accueil-sombre` et `plus-sombre`.

## Version 1.4 (4 décembre 2026)

Seules trois captures ont été refaites : `mon-compte` (version « 1.0.2 (3) », le texte annonce la 1.0.2 (4)),
`entreprise-interlocuteur` (« Centre de fiscalité locale et des particuliers ») et la nouvelle
`espace-suspendu` (un écran de l'espace quand le serveur répond 423 : « Votre espace est
suspendu », renvoi vers Honoraires). Elles viennent d'une copie temporaire de
`guide_complet_test.dart`, non versionnée et supprimée après usage : version passée à
`'1.0.2 (3)'` (le banc porte encore `'1.0.1 (2)'`), et un cas de plus où `espaceSuspendu` vaut
vrai et la lecture de Ma DSF échoue (`serveurEnPanne`), photographié sous Ma déclaration annuelle.

