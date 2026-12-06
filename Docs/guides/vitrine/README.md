# Guide du site et de l'espace adhérent

Guide d'utilisation pour les prospects et les adhérents : le site public (`erp-cga-vitrine`)
et l'espace client (routes `(adherent)` de `erp-cga-console` : « Ma création », « Mon espace », « Mon entreprise »).

| Fichier | Rôle |
|---|---|
| `Guide-utilisation-site-et-espace-adherent-CGA.pdf` | Le livrable (A4, 66 pages, version 1.6 du 6 décembre 2026) |
| `guide-vitrine.html` | La source du guide (texte, mise en page, charte) |
| `captures/*.png` | Les écrans réels, pris contre la pile de démonstration |
| `captures.py` | Prend les captures, puis construit le PDF |
| `polices/`, `cga-logo-*.{jpg,png}` | Poppins, Inter et le logo, copiés des dépôts |
| `../collection.css`, `../mise_en_page.py` | La charte commune aux trois guides et l'impression (césure, pied, signets, compression) |

## Régénérer

Depuis `erp-cga-plateforme`, avec la pile de démonstration lancée
(vitrine 3012, console 3011, API 8010 par défaut ; adresses modifiables par `GUIDE_VITRINE`,
`GUIDE_CONSOLE`, `GUIDE_API` ; la version 1.3 a été prise sur 3042, 3061 et 8040, les compléments de la 1.4 sur 3112, 3121 et 8110) :

```sh
python3 Docs/guides/vitrine/captures.py public adherent   # sans effet sur les données
python3 Docs/guides/vitrine/captures.py creation          # écrit dans la base (une fois par pile neuve)
python3 Docs/guides/vitrine/captures.py creation-suite    # idem, juste après « creation »
python3 Docs/guides/vitrine/captures.py souscription complements   # écrivent aussi dans la base
python3 Docs/guides/vitrine/captures.py numeros             # identifiants et justificatif de la DGI, après « creation-suite »
python3 Docs/guides/vitrine/captures.py pdf               # deux passes : sommaire numéroté
```

Préfixes des captures : `p` site public, `c` création (demande, proposition, suivi, compte),
`s` souscription, `a` espace adhérent (recadré sur sa colonne), `m` téléphone (390 points).

Le texte du PDF ne doit contenir aucun tiret cadratin.

## Attention

- **Limiteur : 30 connexions par 5 minutes pour toute la pile.** Chaque compte ouvre une
  seule session, gardée dans un fichier caché `.etat-*.json` à côté du script. Ces fichiers
  contiennent des témoins de session : ne les versionnez pas, supprimez-les après usage.
- `creation`, `creation-suite`, `souscription` et `complements` **écrivent dans la base** :
  demande fictive « EXEMPLE Awa » avec ses frais de dossier, proposition émise par la
  direction (b.mballa), première tranche de 70 %, compte client, pièce spécimen, prix de la
  formule « Impôt général synthétique (IGS) », souscription payée, demande de paie déléguée ;
  `numeros` saisit le RCCM et le NIU du dossier de la cliente et y joint une capture fictive
  du site de la DGI (chargée de clientèle et de formalités, p.moukouri). À lancer une
  seule fois, sur une pile neuve, dans cet ordre : `creation`, puis `creation-suite`.
- **Prérequis** (pile neuve) : la règle des versements doit être fixée (frais CREATION
  25 000 FCFA, seuil de démarrage 70 %), sinon le site ne demande aucun frais. Elle se fixe
  par le super administrateur (h.kamga), session renforcée par le second facteur
  (`PUT /souscription/versements/regle`), comme le scénario 00 de la recette du 10 novembre.
- Les paiements sont validés d'office (mode démonstration ou période d'essai) : aucun argent
  ne circule.
- `complements` rend aussi le courriel « dossier ouvert » par le gabarit du serveur
  (`erp-cga-backend/.venv`), et l'extrait de la proforma PDF. Depuis la 1.4, il rend de même
  le courriel « Reçu de votre versement » de la première tranche (`c15-courriel-recu-versement.png`,
  gabarit `versement.recu`, lu dans `GET /transverse/courriels?code=versement.recu`).
- Version 1.4 (17 novembre 2026) : seules `c08-regler-proposition.png` (phrase du seuil de
  démarrage, 70 % par défaut) et `c15-courriel-recu-versement.png` ont été refaites ; les
  autres captures sont celles du 12 novembre 2026.
- Version 1.5 (4 décembre 2026) : seules ces captures ont été refaites, sur une pile neuve
  (vitrine 3062, console 3061, API 8060, base `cga_guide`) : `p02-services`, `p07-formules`,
  `p08-estimation`, `m03-estimation`, `p15-fiche-service` (désormais la paie déléguée),
  `s02-souscrire-formulaire`, `s03-devis-en-ligne`, `s04-souscription-payee`, `a01-connexion`,
  `a17-entreprise`, `a23-attestation-pdf`, `c14-courriel-dossier-ouvert`,
  `c15-courriel-recu-versement`, et la nouvelle `c16-vos-numeros` (rubrique « Vos numéros » de
  « Ma création », avec le justificatif de la DGI). `GUIDE_SORTIE` écrit les captures dans un
  autre dossier, pour n'en reprendre que certaines ; le navigateur est Google Chrome
  (`GUIDE_CHROME`, par défaut `/usr/bin/google-chrome`).
- Captures **non refaites** le 12 novembre 2026 : `p15-ma-demande-en-cours.png` et
  `p16-ma-demande-livree.png` (page « Ma demande », inchangée depuis : il faudrait mener une
  prestation juridique jusqu'à la relecture). Aucune capture ne montre le préavis ni la
  suspension de l'espace : aucun adhérent de démonstration n'est dans ce cas.
- Fichiers cachés à supprimer après usage (témoins et liens personnels) : `.etat-*.json`,
  `.lien-proposition.txt`, `.courriel-dossier-ouvert.json`.
