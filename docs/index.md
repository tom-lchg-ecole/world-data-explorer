# Index MongoDB Atlas

Ce document décrit trois index candidats pour le schéma du projet et les accès présentés dans [agregation.md](agregation.md). Le premier sert directement les quatre agrégations. Les deux autres répondent à des accès applicatifs précis et ne doivent être conservés que si ces accès existent et si les mesures montrent leur intérêt.

Schéma : `observations` contient `countryCode`, `indicatorCode`, `values: [{ year, value }]`; `countries` contient `code`, `name`, `region`, `incomeGroup`; `indicators` contient les métadonnées.

## Créer dans Atlas

Dans MongoDB Atlas, ouvrez **Data Explorer**, sélectionnez la base puis la collection, ouvrez l'onglet **Indexes**, et cliquez sur **Create Index**. Ajoutez les champs avec leur direction (`1` ascendant ou `-1` descendant), saisissez le nom indiqué, puis validez. Attendez la fin de la construction avant de lancer la mesure après indexation. La création d'un index dans Data Explorer demande au moins le rôle `Project Data Access Admin`.

La même opération peut être faite dans `mongosh` :

```javascript
db = db.getSiblingDB("world-data") // Remplacer par le nom réel de la base
```

## Trois index justifiés

### 1. Indicateur puis pays

```javascript
db.observations.createIndex(
  { indicatorCode: 1, countryCode: 1 },
  { name: "observations_indicator_country", unique: true }
)
```

Il sert le premier `$match` des quatre agrégations et impose un seul document par couple indicateur-pays. Si des doublons sont déjà présents, sa création échoue. Le contrôle par `_id` pendant l'import offre une première protection, car le mapping construit aussi `_id` à partir de ce couple.

Exemple d'agrégation concernée :

```javascript
db.observations.aggregate([
  { $match: { indicatorCode: "SH.DYN.MORT" } },
  { $unwind: "$values" },
  { $match: { "values.year": 2024, "values.value": { $ne: null } } }
])
```

Il sert aussi une série précise avec `indicatorCode` et `countryCode`. Le préfixe `indicatorCode` est cohérent avec les pipelines. Le coût est de l'espace disque et du travail supplémentaire lors des insertions et mises à jour. Il ne supprime pas le coût de `$unwind`, des regroupements ni des `$lookup`.

### 2. Pays puis indicateur

```javascript
db.observations.createIndex(
  { countryCode: 1, indicatorCode: 1 },
  { name: "observations_country_indicator" }
)
```

Cet ordre inverse sert surtout les accès qui filtrent seulement par pays :

```javascript
db.observations.find({
  countryCode: "FRA"
})
```

Une recherche qui fixe à la fois `indicatorCode` et `countryCode` peut déjà utiliser le premier index. Le second devient utile quand `countryCode` est le seul filtre ou le premier filtre. Les deux index augmentent le coût d'écriture et de stockage. Garder le second sans accès par pays mesuré serait inutile.

### 3. Région et groupe de revenus

```javascript
db.countries.createIndex(
  { region: 1, incomeGroup: 1 },
  { name: "countries_region_income" }
)
```

Il sert une recherche directe :

```javascript
db.countries.find({
  region: "Europe & Central Asia",
  incomeGroup: "High income"
})
```

Les agrégations 2 et 3 utilisent ces champs après un `$lookup`. Dans leur forme actuelle, cet index ne garantit donc pas l'accélération du `$match` postérieur au `$lookup`. Il est justifié par les recherches directes, ou par une sous-pipeline `$lookup` filtrée. Ne le présentez pas comme accélérant automatiquement le `$match` final actuel.

Les `$lookup` de [agregation.md](agregation.md) relient `observations.countryCode` à `countries._id`. Ils utilisent donc l'index `_id_` créé automatiquement par MongoDB. Aucun index supplémentaire sur `countries.code` n'est nécessaire pour ces pipelines.

## Limite de l'index sur `values.year`

Un index multikey peut être testé :

```javascript
db.observations.createIndex(
  { indicatorCode: 1, "values.year": 1 },
  { name: "observations_indicator_year_test" }
)
```

Mais il n'est pas retenu parmi les trois principaux : si chaque document contient presque les mêmes années, `values.year` est peu sélectif. Beaucoup de documents restent candidats et le gain peut être faible. En outre, un `$match` placé après `$unwind` n'est pas accéléré comme un `$match` initial. Mesurez au lieu de le supposer.

## Mesure avant/après avec explain

Exécutez exactement la même commande avant et après la création de chaque index. Pour une requête :

```javascript
db.observations
  .find({ indicatorCode: "SH.DYN.MORT", countryCode: "FRA" })
  .explain("executionStats")
```

Pour un pipeline :

```javascript
db.observations
  .explain("executionStats")
  .aggregate([
    { $match: { indicatorCode: "SH.DYN.MORT" } },
    { $unwind: "$values" },
    { $match: { "values.year": 2024, "values.value": { $ne: null } } }
  ])
```

Mesurez d'abord sans l'index à tester, puis créez-le avec `createIndex` et relancez la même commande. Relevez `executionTimeMillis`, `totalDocsExamined`, `totalKeysExamined` et le plan (`COLLSCAN` ou `IXSCAN`). N'inventez pas de chiffres : les résultats dépendent de la taille et de la sélectivité des données. MongoDB peut conserver un scan complet s'il l'estime moins coûteux.

## Vérifier et supprimer un test

```javascript
db.observations.getIndexes()
db.countries.getIndexes()
```

Pour retirer uniquement l'index de test, vérifiez son nom puis utilisez :

```javascript
db.observations.dropIndex("observations_indicator_year_test")
```

Ne supprimez pas `_id_` et n'utilisez pas de suppression globale.

## Tableau pour la soutenance

| Index | Requête/pipeline | Plan avant/après | Documents avant/après | Clés avant/après | Temps avant/après (ms) |
|---|---|---|---|---|---|
| `observations_indicator_country` | indicateur/pays |  |  |  |  |
| `observations_country_indicator` | pays/indicateur |  |  |  |  |
| `countries_region_income` | région/revenu |  |  |  |  |

Pour chaque ligne, conservez la commande `explain`, la date, le nombre de documents et une explication du coût (stockage, maintenance des écritures, gain éventuellement limité).

## Documentation MongoDB

- [Gérer les index dans Atlas](https://www.mongodb.com/docs/atlas/atlas-ui/indexes/)
- [Exécuter des commandes dans mongosh](https://www.mongodb.com/docs/mongodb-shell/run-commands/)
