# Guide d'utilisation de la console du cabinet

**Livrable : `Guide-utilisation-console-CGA.pdf`** (A4, 100 pages, version 1.6 du 6 décembre 2026).

| Fichier | Rôle |
|---|---|
| `guide-console.html` | la source du guide (texte, styles d'impression) |
| `captures/*.png` | les écrans, photographiés sur la pile réelle, 1440 x 900, échelle 1,5 |
| `captures.py` | le script qui refait les captures (une session par profil) |
| `sessions.py` | ouverture et réutilisation des sessions, code du second facteur |
| `construire.py` | le rendu PDF : sommaire paginé, pieds de page, signets |
| `../collection.css`, `../mise_en_page.py` | la charte commune aux trois guides et l'impression (césure, pied, signets, compression) |
| `polices/` | Poppins et Inter (licence OFL), `cga-logo-blanc.png` pour la couverture |

## Régénérer

1. Une pile de démonstration doit tourner (par défaut console 3011, vitrine 3012, API 8010 ;
   sinon `CGA_CONSOLE`, `CGA_VITRINE` et `CGA_API`). La version 1.3 a été photographiée sur une
   pile neuve réservée au guide (console 3071, vitrine 3052, API 8050). En version 1.4, seules les
   captures 26 (association par code QR), 47 (pipeline et panneau « En attente du seuil de
   démarrage ») et 57 (réglages de l'acquisition, dont la nouvelle 57a) ont été refaites, sur la
   pile console 3121, vitrine 3112, API 8110, avec une création acceptée réglée à 40 %.
   En version 1.5 (4 décembre 2026, retours de la cliente : IGS au lieu de l'impôt libératoire,
   CFLP au lieu de CDI, domiciliation retirée, justificatif de la DGI, formats NIU et RCCM,
   explications repliables), seules ces captures ont été refaites, sur une pile neuve
   (console 3061, vitrine 3062, API 8060, base `cga_guide`) : 01, 06, 27, 40, 40b, 46, 48c, 50,
   55, 57a, 60, 60b, et les nouvelles 12c (« À quoi sert la saisie ? »), 34c (« À quoi sert le
   chiffrage ? ») et 48e (bloc « Justificatif de la DGI », avec une capture fictive passée par
   `CGA_GUIDE_SPECIMEN_DGI`). `CGA_GUIDE_SORTIE` écrit les captures dans un autre dossier, pour
   n'en reprendre que certaines.
   La clé et le code QR du second facteur sont floutés sur les captures (`masquer_cle`).
2. Refaire les captures :

       CGA_GUIDE_SESSIONS=/un/dossier/hors/du/depot python3 Docs/guides/console/captures.py
       python3 Docs/guides/console/captures.py 12 34     # seulement les captures 12* et 34*

   Le dossier des sessions garde les témoins de connexion et les secrets du second
   facteur : il ne se versionne jamais (par défaut `.sessions/` à côté du script).
   Le limiteur de la pile retient 30 connexions par cinq minutes : le script ouvre une
   session par profil et la réutilise, ne le lancez pas en boucle.
   Au premier passage sur une pile neuve, il pose les réglages de l'acquisition, dépose sur
   le site une demande de création (frais réglés), la qualifie, émet la proforma, la fait
   accepter et régler à 70 % (paiements d'essai), prend un rendez-vous en ligne, fixe un prix
   et fait souscrire une adhésion en ligne, ouvre une prestation ponctuelle, saisit une
   immobilisation, rédige une offre de poste en brouillon et enrôle le second facteur de la
   réviseure, de l'administrateur et du super administrateur (par le lien que la pile retient).
   Il ne prépare aucune DSF, ne consigne aucun dépôt et n'encaisse aucun honoraire : faites-le
   tourner sur une pile qui lui est réservée.
   Il utilise Google Chrome (`CGA_NAVIGATEUR=chrome`) pour que les champs natifs (date,
   fichier) parlent français.
3. Rendre le PDF :

       python3 Docs/guides/console/construire.py

   Chrome sans en-tête ni pied, texte justifié avec césure française (le dictionnaire
   `hyph-fr.hyb` est repris du profil Chrome ou de Playwright) ; les captures entrent au
   PDF en JPEG (1600 px), Ghostscript compresse (images à 200 ppp), puis pypdf et
   reportlab ajoutent le pied de page, les signets et les métadonnées (environ 10 Mo).

## Règles de rédaction

Français, vouvoiement, aucun tiret cadratin (la CI de la plateforme le refuse).
Ne décrire que ce qui fonctionne dans la console ; ce qui est partiel va dans un encadré
« Fonction partielle » et dans l'annexe du chapitre 21.
