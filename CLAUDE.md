# Conventions du projet

## Contexte
Site personnel de Nicolas Pruneau, étudiant en première année de master
d'ingénieur civil en informatique à l'ULB, basé à Bruxelles.
Cible : indépendants, commerces, PME, ASBL et jeunes entreprises qui ont un
problème concret à confier (outil interne, prototype, parfois un site).

## Concept
Une machine classe des documents à la place du visiteur. La feuille bleue sort
de la règle et lui revient. Le bleu est réservé à ce qui appartient à une
personne : manivelle, feuille mise de côté, liens, boutons.
La main entraîne la ligne ; une feuille lâchée tombe seule, jusqu'au bout.
La page va du jour (accueil) au soir (contact). Voir `render/README.md`.

## Contraintes techniques
- Sortie statique Astro, servie par un Worker Cloudflare qui traite aussi
  `POST /api/contact`
- Pas de framework JS lourd, pas de dépendance non justifiée
- La 3D est rendue à l'avance : aucun WebGL chez le visiteur
- Polices auto-hébergées (RGPD), aucun service tiers côté client
- Mobile d'abord
- Cible Lighthouse ≥ 95 sur les 4 axes

## Contraintes de contenu
- Textes dans `src/data/copy.js`, typographie française appliquée à la compilation
- Français de Belgique, vouvoiement, première personne ; « nous » pour l'équipe,
  « je » pour la contribution de Nicolas
- Aucun client, résultat, diplôme ou témoignage inventé
- Les démonstrations n'ont pas de mention sous l'image : leurs contenus doivent donc se
  lire d'eux-mêmes comme génériques (« Nom A », « Source 1 »), jamais comme un vrai résultat
- Le projet de recherche automatisée reste abstrait : ni secteur, ni commanditaire,
  ni nature des données, ni sources

## Fichiers non versionnés
`plan.md`, `design-bref.md`, `PRODUCT.md` et `content/` sont d'anciens documents
de travail locaux : ils ne décrivent plus le site et ne sont jamais commités.

## Développement

```
npm run dev
npm run build
npm run preview
```
