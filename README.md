# World Data Explorer

Ce projet charge un sous-ensemble des World Development Indicators de la Banque mondiale dans MongoDB Atlas. Le notebook analyse la mortalité des moins de cinq ans, la fracture numérique, la relation entre PIB et espérance de vie, et l'évolution de la part d'électricité renouvelable.

## Prérequis

- Python 3.10 ou plus récent ;
- un compte MongoDB Atlas ;
- `curl` et `unzip`, ou un outil équivalent pour récupérer les données.

Les MongoDB Database Tools sont requis uniquement pour les opérations de sauvegarde et de restauration décrites plus bas.

## Installation

Depuis la racine du dépôt :

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Sous Windows PowerShell, utilisez `.venv\Scripts\Activate.ps1` pour activer l'environnement.

## Configuration MongoDB Atlas

### Créer le cluster

1. Connectez-vous à [MongoDB Atlas](https://cloud.mongodb.com/) et créez un projet, ou ouvrez un projet existant.
2. Dans la section **Database**, lancez la création d'un cluster.
3. Choisissez l'offre gratuite, sélectionnez un fournisseur cloud et une région proche de votre machine, puis donnez un nom au cluster.
4. Validez la création et attendez que le cluster soit disponible.

### Créer l'utilisateur de la base

1. Ouvrez **Security**, puis **Database Access**.
2. Ajoutez un utilisateur avec l'authentification par mot de passe.
3. Choisissez un nom d'utilisateur et générez un mot de passe. Conservez-les dans un gestionnaire de mots de passe.
4. Attribuez à cet utilisateur le rôle **Read and write to any database**, puis validez.

Cet utilisateur sert uniquement à la connexion à MongoDB. Ce n'est pas le compte utilisé pour se connecter au site Atlas.

### Autoriser la connexion réseau

1. Ouvrez **Security**, puis **Network Access**.
2. Ajoutez l'adresse IP actuelle de votre machine.
3. Attendez que la règle d'accès devienne active.

N'utilisez pas `0.0.0.0/0` sauf pour un test temporaire. Cette règle autorise les connexions depuis n'importe quelle adresse IP.

### Récupérer l'URI Atlas

1. Revenez dans **Database**, ouvrez le menu de connexion du cluster, puis choisissez **Drivers**.
2. Sélectionnez Python comme pilote et copiez la chaîne qui commence par `mongodb+srv://`.
3. Remplacez `<username>` et `<password>` par les identifiants de l'utilisateur créé plus haut. Si le mot de passe contient un caractère réservé comme `@`, `:`, `/`, `?` ou `#`, encodez-le pour une URI ou générez un mot de passe qui n'en contient pas.

L'URI obtenue ressemble à ceci :

```text
mongodb+srv://world-data-user:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority
```

Copiez ensuite le fichier d'exemple, puis ouvrez `.env` :

```bash
cp .env.example .env
```

```dotenv
MONGODB_URI="mongodb+srv://world-data-user:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority"
MONGODB_DATABASE=world-data
```

Remplacez `<password>` et `<cluster>` par les valeurs fournies par Atlas. `MONGODB_URI` reste uniquement dans `.env`. Ne placez jamais l'URI réelle, le nom d'utilisateur ou le mot de passe dans le notebook, le README ou un fichier suivi par Git. Le notebook utilise `world-data` si `MONGODB_DATABASE` est absente.

## Télécharger les données

```bash
curl -L "https://datacatalogfiles.worldbank.org/ddh-published/0037712/DR0095335/WDI_CSV_2026_07_15.zip" \
  -o data/WDI_CSV_2026_07_15.zip
unzip -o data/WDI_CSV_2026_07_15.zip -d data
```

Le notebook attend `data/WDICSV.csv`, `data/WDICountry.csv` et `data/WDISeries.csv`. Les CSV et l'archive ZIP restent locaux et sont ignorés par Git.

## Charger les données et lancer les analyses

```bash
source .venv/bin/activate
jupyter lab notebook.ipynb
```

Exécutez les cellules dans l'ordre. Les trois premières étapes chargent `.env` et testent la connexion, transforment les CSV en mémoire, puis importent `countries`, `indicators` et `observations` avec des upserts par `_id`. Les cellules suivantes créent les index, mesurent les plans d'exécution, lancent les quatre agrégations et produisent les graphiques.

L'import est relançable pour les mêmes `_id`, mais il ne supprime pas les documents disparus du fichier source. Pour reproduire exactement un chargement, partez d'une base vide ou contrôlez les collections existantes avant l'import.

## Structure du dépôt

```text
.
├── data/                  fichiers WDI locaux, ignorés par Git
├── docs/
│   ├── agregation.md      pipelines et interprétation des analyses
│   ├── index.md           index et mesures avec explain
│   └── modelisation.md    fiche de modélisation détaillée
├── scripts/               sauvegarde et restauration MongoDB
├── crud/                  configuration et opérations CRUD
├── web/
│   ├── backend/           API FastAPI et recherche sémantique
│   └── frontend/          interface React, Vite et Tailwind
├── .env.example           variables attendues, sans secret
├── docker-compose.yml     lancement de l'interface et de l'API
├── crud_demo.py            démonstration create, read, update, delete
├── notebook.ipynb         import, index, analyses et graphiques
├── requirements.txt       dépendances Python
└── README.md
```

## Documentation du projet

- [Agrégations MongoDB](docs/agregation.md)
- [Fiche de modélisation](docs/modelisation.md)
- [Index MongoDB](docs/index.md)

## Schéma et fiche de modélisation

La base ne charge que les six indicateurs nécessaires aux quatre analyses : `SH.DYN.MORT`, `IT.NET.USER.ZS`, `SP.POP.TOTL`, `NY.GDP.PCAP.CD`, `SP.DYN.LE00.IN` et `EG.ELC.RNEW.ZS`. Les agrégats de la Banque mondiale sans région (par exemple `WLD`) sont exclus.

```mermaid
erDiagram
    COUNTRIES ||--o{ OBSERVATIONS : "countryCode -> _id"
    INDICATORS ||--o{ OBSERVATIONS : "indicatorCode -> _id"

    COUNTRIES {
      string _id PK "code pays, ex. FRA"
      string code
      string name
      string region
      string incomeGroup
    }
    INDICATORS {
      string _id PK "code indicateur"
      string code
      string name
      string unit
      string aggregationMethod
    }
    OBSERVATIONS {
      string _id PK "pays-indicateur"
      string countryCode FK
      string indicatorCode FK
      array values "{year, value}"
    }
```

| Relation | Cardinalité | Décision | Question qui a tranché | Coût / limite |
|---|---|---|---|---|
| `countries` → `observations` | Un pays possède 0 à N observations. Une observation référence exactement un pays. | Référencer le pays par `observations.countryCode = countries._id`. Conserver son nom, sa région et son groupe de revenu dans `countries`. | Un pays apparaît-il dans plusieurs séries, et ses métadonnées doivent-elles pouvoir être corrigées à un seul endroit ? Oui. | Les analyses qui affichent les métadonnées du pays paient un `$lookup`. MongoDB n'impose aucune clé étrangère, donc la transformation rejette les codes pays inconnus avant l'import. |
| `indicators` → `observations` | Un indicateur possède 0 à N observations. Une observation référence exactement un indicateur. | Référencer l'indicateur par `observations.indicatorCode = indicators._id`. Centraliser son nom, son unité et sa méthode d'agrégation dans `indicators`. | La même définition d'indicateur est-elle partagée par de nombreux pays ? Oui. | L'affichage des métadonnées de l'indicateur demande un `$lookup`. Le chargement doit vérifier lui-même que le code fait partie des six indicateurs autorisés. |
| `observations` → `values` | Une observation embarque 1 à N valeurs. Une valeur annuelle appartient à une seule observation. | Embarquer les couples `{year, value}` dans la série et les trier par année croissante. | Les analyses lisent-elles plusieurs années d'une même série ensemble ? Oui, elles comparent deux ou quatre années. | Filtrer une année demande généralement `$unwind`, et modifier une mesure réécrit le document. En contrepartie, une série se lit en un document. Avec quelques dizaines d'années, sa taille reste très inférieure à la limite MongoDB de 16 Mo. |
| Couple pays–indicateur | Un couple correspond à exactement un document `observations`. | Construire `_id` sous la forme `countryCode-indicatorCode` et ajouter l'index unique `{ indicatorCode: 1, countryCode: 1 }`. | Plusieurs séries distinctes peuvent-elles exister pour le même pays et le même indicateur ? Non. | L'index prend de l'espace et ajoute du travail à chaque écriture. Il empêche toutefois les doublons qui fausseraient les agrégations. |

Ce modèle suit les accès du notebook. Chaque pipeline filtre d'abord un indicateur, déplie les années utiles, puis joint les métadonnées pays. Embarquer toutes les séries dans un document pays créerait des documents larges et difficiles à mettre à jour. Créer un document par valeur annuelle multiplierait les documents et les regroupements nécessaires pour comparer les années.

La fiche détaillée (règles de transformation, validateurs, exemples de documents et index) est disponible dans [docs/modelisation.md](docs/modelisation.md).

## Sauvegarde et restauration MongoDB

Le notebook et les scripts utilisent `MONGODB_URI` et `MONGODB_DATABASE` dans `.env`. Les scripts chargent ce fichier depuis la racine du projet, même s'ils sont lancés depuis un autre répertoire. La variable `ENV_FILE` permet d'utiliser un autre fichier. Bash source ce fichier, qui doit contenir uniquement des affectations shell simples.

Installez les [MongoDB Database Tools](https://www.mongodb.com/docs/database-tools/installation/installation/) et autorisez l'adresse IP de la machine dans Atlas. Sur macOS avec Homebrew :

```bash
brew tap mongodb/brew
brew install mongodb-database-tools
mongodump --version
mongorestore --version
```

Créez une archive gzip datée dans `backups/` :

```bash
./scripts/backup.sh
```

Un chemin passé en argument remplace le chemin généré. Le script refuse d'écraser une archive existante.

Restaurez ensuite l'archive dans une base de contrôle distincte :

```bash
./scripts/restore.sh backups/world-data-YYYYMMDD_HHMMSS.archive.gz world-data-restore
```

Sans nom de destination, le script en génère un avec la date. Un nom fourni ne peut pas dépasser 38 caractères, limite appliquée par Atlas. `mongorestore` restaure les collections et leurs index avec `--drop`. Les collections déjà présentes dans la base cible sont donc remplacées. Le script refuse de cibler la base source. Pour demander explicitement cet écrasement :

```bash
./scripts/restore.sh /tmp/world-data.archive.gz world-data --allow-source-overwrite
```

Cette dernière commande détruit les collections existantes de `world-data` avant de les restaurer.

Pour la vidéo, montrez la création de l'archive, la restauration dans `world-data-restore`, puis contrôlez les données dans Atlas. Les comptes attendus sont 217 documents dans `countries`, 6 dans `indicators` et 1 266 dans `observations`. Vérifiez aussi que les index du notebook apparaissent dans la base restaurée.

## CRUD Python

Le module [`crud`](crud/) contient la configuration MongoDB, les modèles et les
opérations create, read, update et delete sur la collection `countries`.
La suppression refuse de supprimer un pays encore référencé dans
`observations`. Le script `crud_demo.py` utilise directement ce module.

Renseignez `MONGODB_URI` et `MONGODB_DATABASE` dans `.env`, puis lancez :

```bash
python -m pip install -r requirements.txt
python crud_demo.py
```

Le script utilise le code synthétique `ZZZ` et attend après chaque opération.
Dans Atlas, ouvrez `world-data`, puis `countries`, et utilisez le filtre
`{ "_id": "ZZZ" }`. Rafraîchissez la collection avant de continuer dans le
terminal. Le document apparaît après create, change après update, puis disparaît
après delete.

Pour exécuter le parcours sans pause :

```bash
python crud_demo.py --no-pause
```

Le script refuse de démarrer si `ZZZ` existe déjà et supprime le document créé
lorsqu'une opération échoue.

## Interface web

Le dossier [`web`](web/) contient une interface React et Tailwind, une API
FastAPI pour les quatre agrégations et un catalogue sémantique basé sur Atlas
Vector Search. Les deux services disposent de leurs Dockerfiles et sont
orchestrés par Docker Compose.

Avant de lancer l'application, chargez les données avec le notebook et
renseignez au minimum `MONGODB_URI` et `MONGODB_DATABASE` dans le fichier
`.env` racine. L'interface attend les collections `countries`, `indicators` et
`observations` créées par le notebook.

Si `.env` n'existe pas encore :

```bash
cp .env.example .env
```

### Lancer avec Docker Compose

Cette méthode demande Docker avec le plugin Compose. Depuis la racine du
dépôt :

```bash
docker compose up --build
```

La première exécution construit les images et installe les dépendances. Ouvrez
ensuite :

- l'interface sur [http://localhost:8080](http://localhost:8080) ;
- l'état de l'API sur
  [http://localhost:8000/api/health](http://localhost:8000/api/health) ;
- la documentation FastAPI sur
  [http://localhost:8000/docs](http://localhost:8000/docs).

Arrêtez les services avec `Ctrl+C`, puis supprimez les conteneurs :

```bash
docker compose down
```

### Activer la recherche sémantique

Les quatre visualisations fonctionnent sans clé Voyage AI. La recherche
sémantique demande en plus `VOYAGE_API_KEY` dans `.env` et le fichier
`data/WDISeries.csv`. Indexez le catalogue avec :

```bash
docker compose run --rm backend \
  python -m app.vector.index_catalog --csv /data/WDISeries.csv
```

La commande crée la collection et l'index Atlas Vector Search s'ils n'existent
pas. Elle peut être relancée, les entrées inchangées ne sont pas recalculées.

### Lancer sans Docker

Le frontend demande Node.js `20.19.x`, ou Node.js `22.12` et les versions
ultérieures. Dans un premier terminal, depuis la racine du dépôt, lancez
l'API :

```bash
source .venv/bin/activate
python -m pip install -r web/backend/requirements.txt
python -m uvicorn app.main:app --reload --app-dir web/backend
```

Dans un second terminal, lancez le frontend :

```bash
cd web/frontend
npm ci
npm run dev
```

Ouvrez [http://localhost:5173](http://localhost:5173). En développement, Vite
transmet les requêtes `/api` au backend sur le port `8000`. Arrêtez chaque
processus avec `Ctrl+C`.
