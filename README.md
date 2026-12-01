# Agent Marché NC

Collecte automatique des informations publiques en ligne sur le marché de la **Nouvelle-Calédonie** : statistiques (ISEE), monnaie et crédit (IEOM), open data (data.gouv.nc, data.gouv.fr), Journal officiel (Juridoc), marchés publics, institutions (gouvernement, Haut-commissariat, Congrès, provinces, Nouméa), douanes, organisations économiques (CCI, CMA, MEDEF, CPME), presse.

Chaque jour, une GitHub Action relance la collecte et met à jour `data/`.

## Résultats
| Fichier | Contenu |
| --- | --- |
| `data/latest.csv` | Tous les éléments (ouvrable dans Excel / Sheets) |
| `data/latest.json` | Idem + rapport par source |
| `data/nouveautes.md` | Ce qui est apparu depuis la collecte précédente |

Colonnes : `new`, `category`, `source`, `title`, `url`, `date`, `summary`, `publisher`.

## Utiliser
```bash
git clone https://github.com/adrienbock-sys/agent-march--NC && cd agent-march--NC
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m collector.main               # toutes les sources
.venv/bin/python -m collector.main --only isee gouv-nc
```
Ou : forkez le dépôt, l'Action tourne seule chez vous (onglet *Actions* → activer).

## Ajouter une source
Une entrée dans `sources.yaml` :
```yaml
- {id: mon-id, name: "Nom", category: institutions, type: page, url: "https://…", keywords: [appel, offre]}
```
Types : `rss` (flux), `opendatasoft` (portails type data.gouv.nc, `query` optionnelle), `datagouvfr` (`query`), `page` (liens d'une page, filtrés par `keywords` si donnés).

## Limites connues
- Juridoc (JONC), DFPC et ADECAL rendent leur contenu en JavaScript ou cadres : 0 lien extrait pour l'instant. Contributions bienvenues (lecteur dédié ou flux).
- DAE, CPS, tribunal administratif, chambre territoriale des comptes : injoignables lors du dernier test, non incluses.
- Le type `page` capte les liens d'une page d'accueil, pas le contenu des documents.

## Règles
Uniquement des sources publiques. Une requête par seconde, User-Agent identifié. Respectez les conditions d'utilisation de chaque site ; les contenus restent la propriété de leurs auteurs.

Licence : MIT.
