# DESIGN.md — cedricnoel.fr

Référence de design du site auteur de Cédric Noël. Toute page générée ou retouchée
doit suivre ce fichier. Valeurs relevées dans le CSS réel du site le 26 décembre 2026
(`generer.py` / pages générées) — ne pas inventer d'autres valeurs sans accord de Cédric.

## Positionnement

- « Un auteur, plusieurs thèmes » : pédagogie, intelligence artificielle, bien-être, jeunesse.
- Ton visuel : chaleureux, humain, éditorial. Jamais d'esthétique « template IA » générique.
- Vraies couvertures de livres uniquement. **Aucun portrait de l'auteur. Aucun prix affiché.**

## Couleurs (variables CSS officielles)

| Variable   | Valeur    | Usage                                  |
|------------|-----------|----------------------------------------|
| `--ink`    | `#1c2430` | Texte principal, boutons primaires     |
| `--muted`  | `#5a6577` | Texte secondaire, pied de page         |
| `--accent` | `#b8860b` | Survols, éléments dorés mis en avant   |
| `--bg`     | `#faf8f3` | Fond de page (crème chaud)             |
| `--card`   | `#ffffff` | Fond des cartes                        |
| `--line`   | `#e6e0d2` | Bordures, séparateurs                  |

Étiquettes (tags) : fond `#f3ead2`, texte `#7a5c00`.

## Typographie

- Police unique : **Georgia, 'Times New Roman', serif** (titres et texte).
- Interligne : `1.65`.
- `h1` : `2.2rem`, interligne `1.2`. Accroche (`.lead`) : `1.15rem`, couleur `--muted`.

## Mise en page

- Largeur maximale du contenu : **1080px**, centrée, padding latéral `1rem`.
- En-tête fixe (`sticky`), fond `--bg` à 94 % d'opacité, bordure basse `--line`.
- Grille des livres : colonnes automatiques, minimum 220px, écart `1.2rem`.
- Page livre : couverture 280px + texte ; une seule colonne sous 700px.

## Composants

- **Carte livre** : fond blanc, bordure `--line`, rayon `14px`, padding `1rem`.
  Survol : translation de -5px et ombre douce `0 14px 30px rgba(28,36,48,.12)`.
  Couverture : rayon `8px`, pleine largeur de la carte.
- **Bouton primaire** (`.btn`) : fond `--ink`, texte blanc, pilule (rayon `999px`),
  padding `.6rem 1.1rem` ; survol : fond `--accent`.
- **Bouton secondaire** (`.btn.alt`) : fond blanc, texte et bordure `--ink`.
- **Tag** : pilule, fond `#f3ead2`, texte `#7a5c00`, `0.8rem`.
- **Accordéon** (`details`) : bordure `--line`, rayon `10px`, fond blanc, titre en gras.

## Mouvement

- Apparition douce au défilement (`.reveal`) : fondu + translation de 14px, `0.6s`.
- `prefers-reduced-motion: reduce` : toutes les transitions et animations coupées,
  éléments révélés visibles d'emblée. **Règle non négociable.**

## Interdits

- Aucune bibliothèque lourde (React, Three.js, GSAP) : le site reste statique,
  rapide et sans chaîne de build. CSS et JavaScript simples uniquement.
- Aucun prix, aucun portrait, aucune couverture générée ou de substitution.
- Aucune nouvelle couleur ou police sans mettre à jour ce fichier d'abord.

## Contrôle avant déploiement

- Audit SEO/GEO du skill maison `audit-seo-site-auteur` : objectif 100/100 maintenu.
- Fichiers à ne jamais supprimer : fichier de vérification Google, fichier IndexNow, `.htaccess`.
