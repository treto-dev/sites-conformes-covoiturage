# sc_graphiques

Un site [Sites Conformes](https://github.com/numerique-gouv/sites-conformes),
utilisé comme paquet Python, avec **un bloc en plus** : un graphique en ligne
[DSFR Chart](https://github.com/GouvernementFR/dsfr-chart) construit à partir
d’un fichier CSV déposé dans le back-office.

Le but est de montrer le minimum de code nécessaire pour ajouter un bloc à
Sites Conformes sans le forker : environ 50 lignes écrites à la main, le reste
est généré.

## Lancer le site

Prérequis : Python 3.12 ou plus et [`uv`](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/treto-dev/sites-conformes-covoiturage.git
cd sites-conformes-covoiturage
# Le fichier .env n’est pas versionné : on le crée avec une clé secrète locale
printf 'DEBUG=True\nSECRET_KEY=%s\n' "$(python3 -c 'import secrets; print(secrets.token_urlsafe(50))')" > .env
uv run python manage.py migrate
uv run python manage.py collectstatic --noinput
uv run python manage.py create_starter_pages
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

Puis, dans le back-office (<http://localhost:8000/cms-admin/>) :

1. **Documents → Ajouter un document** : déposez `data/flux.csv`.
2. **Pages** : sous la page d’accueil, ajoutez une page de contenu.
3. Dans le corps de la page, ajoutez le bloc **Graphique depuis un CSV** :
   - Titre : `Trajets par mois`
   - Fichier CSV : le document déposé
   - Colonnes des abscisses : `year,month`
   - Colonne des ordonnées : `journeys`
4. Publiez : le graphique affiche les 24 mois, du plus ancien au plus récent.

Les tests :

```sh
uv run python manage.py test pages
```

## Comment ce dépôt a été créé

### 1. Générer le projet

```sh
uvx bouture start sc_graphiques --no-input
cd sc_graphiques
uv run python manage.py startapp pages
```

[`bouture`](https://github.com/treto-dev/bouture) génère un projet Django
minimal qui dépend du paquet `sites-conformes` : réglages, URL, `manage.py`.
Le code de Sites Conformes n’est pas copié dans le dépôt, il est installé par
`uv`.

`--no-input` choisit les options les plus simples : SQLite, fichiers locaux.

Dans `pages/`, `admin.py` et `views.py` ont été supprimés : ils ne servent pas.

### 2. Écrire le bloc : `pages/blocks.py`

`CsvChartBlock` est un `StructBlock` Wagtail avec quatre champs : un titre, le
document CSV, les colonnes des abscisses et la colonne des ordonnées.

- `series()` lit le CSV avec le module `csv` de Python. Les colonnes des
  abscisses sont jointes par un tiret, et les nombres sont complétés à deux
  chiffres (`2026,1` devient `2026-01`) pour que le tri alphabétique soit
  aussi chronologique.
- `clean()` relit le fichier à l’enregistrement de la page : une colonne absente
  ou une valeur non numérique affiche une erreur dans le formulaire, au lieu de
  casser la page publiée.
- `get_context()` passe les séries au gabarit au format attendu par DSFR Chart :
  des listes de listes en JSON.

### 3. Écrire le gabarit : `pages/templates/pages/blocks/csv_chart.html`

Il charge le composant `LineChart` de DSFR Chart depuis jsDelivr (version
figée, 2.1.1) et affiche la balise `<line-chart>`. Les données passent par les
attributs `x`, `y` et `name`. Django échappe leur contenu, ce qui protège
contre un CSV qui contiendrait du HTML.

### 4. Ajouter le bloc aux pages : `pages/models.py`

La liste des blocs des pages de contenu est définie dans le paquet. Pour en
ajouter un sans forker, on **remplace le modèle de page de contenu** par le
nôtre, hérité d’`AbstractContentPage`, dont le champ `body` reprend les blocs
du paquet et ajoute le nôtre :

```python
body = StreamField(STREAMFIELD_COMMON_BLOCKS + [("csv_chart", CsvChartBlock())], ...)
```

Le champ `tags` et son modèle `TagContentPage` sont obligatoires, le paquet
s’en sert pour ses pages d’étiquettes.

### 5. Déclarer l’application : `config/settings.py`

Deux lignes :

```python
INSTALLED_APPS = [..., "pages", ...]
SF_CONTENTPAGE_MODEL = "pages.ContentPage"
```

Le réglage `SF_CONTENTPAGE_MODEL` doit être défini **avant la première
migration** : ensuite, déplacer les pages existantes demande l’outil
[`bern`](https://github.com/treto-dev/bernard).

### 6. Migrer

```sh
uv run python manage.py makemigrations pages
uv run python manage.py migrate
```

### 7. Le test : `pages/tests.py`

Un seul test, sur `series()` : l’ordre chronologique et le format des étiquettes.

## Limites connues

- **Graphique en ligne uniquement**, une seule série. Les autres types de DSFR
  Chart (`bar-chart`, `pie-chart`…) s’ajoutent par un champ de choix sur le bloc.
- **CSV à virgules, en UTF-8**. Les CSV exportés par un tableur français
  utilisent souvent le point-virgule : il faudrait passer le séparateur à
  `csv.DictReader`.
- **Le CSV est relu à chaque affichage de la page.** Sans importance pour
  quelques centaines de lignes ; au-delà, mettre le résultat en cache.
- **DSFR Chart est chargé depuis jsDelivr**, un service tiers. Pour s’en passer,
  copier `LineChart.js` et `LineChart.css` dans `pages/static/` et changer les
  deux URL du gabarit.
