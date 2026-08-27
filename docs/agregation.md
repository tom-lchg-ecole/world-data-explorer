# Agrégations et modélisation MongoDB

Les quatre analyses suivantes utilisent `WDICSV.csv`, `WDICountry.csv` et `WDISeries.csv`. Elles sont descriptives : une association ne prouve pas une causalité.

## 1. Mortalité avant cinq ans

Question : quels pays ont réduit `SH.DYN.MORT` entre 2000 et 2024 ? Calculer `valeur2000 - valeur2024`, en nombre de décès pour 1 000 naissances, puis visualiser les 20 plus fortes baisses en barres. Limites : estimations révisables et années manquantes.

```javascript
[
 {$match:{indicatorCode:"SH.DYN.MORT"}},{$unwind:"$values"},
 {$match:{$or:[{"values.year":2000},{"values.year":2024}],"values.value":{$ne:null}}},
 {$group:{_id:"$countryCode",m:{$push:{y:"$values.year",v:"$values.value"}}}},
 {$project:{a:{$arrayElemAt:[{$filter:{input:"$m",as:"x",cond:{$eq:["$$x.y",2000]}}},0]},b:{$arrayElemAt:[{$filter:{input:"$m",as:"x",cond:{$eq:["$$x.y",2024]}}},0]}}},
 {$match:{a:{$ne:null},b:{$ne:null}}},{$project:{variation:{$subtract:["$a.v","$b.v"]}}},
 {$lookup:{from:"countries",localField:"_id",foreignField:"_id",as:"c"}},{$unwind:"$c"},
 {$match:{"c.region":{$nin:["",null]}}},{$sort:{variation:-1}},{$limit:20}
]
```

## 2. Fracture numérique par revenu

Question : quel est le taux d'utilisation d'Internet (`IT.NET.USER.ZS`) par groupe de revenus en 2000, 2010, 2020 et 2024 ? Rapprocher `SP.POP.TOTL`, puis calculer `somme(taux * population) / somme(population)`. Une moyenne simple donnerait le même poids à chaque pays. Tracer une courbe par groupe. Les changements de classification et la couverture inégale sont des limites.

Pipeline complet :

```javascript
[
 {$match:{indicatorCode:{$in:["IT.NET.USER.ZS","SP.POP.TOTL"]}}},{$unwind:"$values"},
 {$match:{"values.year":{$in:[2000,2010,2020,2024]},"values.value":{$ne:null}}},
 {$group:{_id:{country:"$countryCode",year:"$values.year"},m:{$push:{ind:"$indicatorCode",v:"$values.value"}}}},
 {$project:{_id:1,internet:{$arrayElemAt:[{$filter:{input:"$m",as:"x",cond:{$eq:["$$x.ind","IT.NET.USER.ZS"]}}},0]},population:{$arrayElemAt:[{$filter:{input:"$m",as:"x",cond:{$eq:["$$x.ind","SP.POP.TOTL"]}}},0]}}},
 {$match:{internet:{$ne:null},population:{$ne:null},"population.v":{$gt:0}}},
 {$lookup:{from:"countries",localField:"_id.country",foreignField:"_id",as:"c"}},{$unwind:"$c"},
 {$match:{"c.region":{$nin:["",null]},"c.incomeGroup":{$nin:["",null]}}},
 {$group:{_id:{incomeGroup:"$c.incomeGroup",year:"$_id.year"},populationTotale:{$sum:"$population.v"},tauxPondere:{$sum:{$multiply:["$internet.v","$population.v"]}}}},
 {$match:{populationTotale:{$gt:0}}},
 {$project:{_id:0,incomeGroup:"$_id.incomeGroup",year:"$_id.year",internetRate:{$divide:["$tauxPondere","$populationTotale"]}}},
 {$sort:{year:1,incomeGroup:1}}
]
```

## 3. PIB et espérance de vie

Question : existe-t-il une association entre `NY.GDP.PCAP.CD` et `SP.DYN.LE00.IN` en 2024 ? Filtrer les deux séries, `$unwind`, regrouper par pays, extraire les deux valeurs, puis faire `$lookup` vers `countries`. Produire des documents `{country, region, incomeGroup, gdpPerCapita, lifeExpectancy}`. Nuage de points avec PIB en échelle logarithmique. Le PIB courant dépend des taux de change et le graphique ne montre pas un effet causal.

Pipeline complet :

```javascript
[
 {$match:{indicatorCode:{$in:["NY.GDP.PCAP.CD","SP.DYN.LE00.IN"]}}},{$unwind:"$values"},
 {$match:{"values.year":2024,"values.value":{$ne:null}}},
 {$group:{_id:"$countryCode",m:{$push:{ind:"$indicatorCode",v:"$values.value"}}}},
 {$project:{gdp:{$arrayElemAt:[{$filter:{input:"$m",as:"x",cond:{$eq:["$$x.ind","NY.GDP.PCAP.CD"]}}},0]},vie:{$arrayElemAt:[{$filter:{input:"$m",as:"x",cond:{$eq:["$$x.ind","SP.DYN.LE00.IN"]}}},0]}}},
 {$match:{gdp:{$ne:null},vie:{$ne:null}}},
 {$lookup:{from:"countries",localField:"_id",foreignField:"_id",as:"c"}},{$unwind:"$c"},
 {$match:{"c.region":{$nin:["",null]},"c.incomeGroup":{$nin:["",null]}}},
 {$project:{_id:0,country:"$c.name",region:"$c.region",incomeGroup:"$c.incomeGroup",gdpPerCapita:"$gdp.v",lifeExpectancy:"$vie.v"}},
 {$sort:{region:1,country:1}}
]
```

## 4. Électricité renouvelable

Question : quels pays ont augmenté `EG.ELC.RNEW.ZS` entre 2000 et 2021 ? Une variation de 20 % à 35 % vaut +15 points de pourcentage. Pipeline autonome :

```javascript
[
 {$match:{indicatorCode:"EG.ELC.RNEW.ZS"}},{$unwind:"$values"},
 {$match:{$or:[{"values.year":2000},{"values.year":2021}],"values.value":{$ne:null}}},
 {$group:{_id:"$countryCode",m:{$push:{y:"$values.year",v:"$values.value"}}}},
 {$project:{v2000:{$arrayElemAt:[{$filter:{input:"$m",as:"x",cond:{$eq:["$$x.y",2000]}}},0]},v2021:{$arrayElemAt:[{$filter:{input:"$m",as:"x",cond:{$eq:["$$x.y",2021]}}},0]}}},
 {$match:{v2000:{$ne:null},v2021:{$ne:null}}},
 {$lookup:{from:"countries",localField:"_id",foreignField:"_id",as:"c"}},{$unwind:"$c"},
 {$match:{"c.region":{$nin:["",null]}}},
 {$project:{_id:0,country:"$c.name",region:"$c.region",value2000:"$v2000.v",value2021:"$v2021.v",variationPoints:{$subtract:["$v2021.v","$v2000.v"]}}},
 {$sort:{variationPoints:-1}}
]
```

Pour montrer hausses et baisses, utiliser ensuite `$facet` avec un tri descendant et ascendant, chacun limité à 10. Afficher aussi le nombre d'observations retenues.

## Schéma envoyé à MongoDB Atlas

Collections et relations :

```mermaid
erDiagram
 countries ||--o{ observations : "_id / countryCode"
 indicators ||--o{ observations : "_id / indicatorCode"
```

`countries` : `{"_id":"FRA","code":"FRA","name":"France","region":"Europe & Central Asia","incomeGroup":"High income"}`.

`indicators` : `{"_id":"SP.DYN.LE00.IN","code":"SP.DYN.LE00.IN","name":"Life expectancy at birth, total (years)","unit":"Years","aggregationMethod":"Weighted average"}`. Seuls les six indicateurs utilisés par les quatre analyses sont importés ; leur liste et sa justification sont dans [modelisation.md](modelisation.md).

`observations` : `{"_id":"FRA-SP.DYN.LE00.IN","countryCode":"FRA","indicatorCode":"SP.DYN.LE00.IN","values":[{"year":2000,"value":79.05609756097562},{"year":2024,"value":82.98048780487807}]}`.

`_id` porte la clé de référence dans `countries` et `indicators`. Le champ `code` duplique cette clé pour rendre les documents plus explicites, mais les `$lookup` utilisent `_id` et son index automatique. Embarquer `values` réduit le nombre de documents et lit une série entière en une requête. Une mise à jour réécrit toutefois le document. La limite MongoDB de 16 Mo ne pose pas de problème ici, car une série contient au plus les 66 années de 1960 à 2025.

### Mapping et règles de transformation

Les CSV sont encodés en UTF-8 avec un marqueur BOM. `WDISeries.csv` contient aussi des champs entre guillemets sur plusieurs lignes. La transformation doit donc utiliser un lecteur CSV qui gère le BOM, les guillemets, les virgules et les retours à la ligne. Un découpage manuel par ligne ou par virgule corromprait les données.

| Collection | Champ MongoDB | Colonne source ou règle |
|---|---|---|
| `countries` | `_id`, `code` | `Country Code` de `WDICountry.csv` |
| `countries` | `name` | `Short Name` |
| `countries` | `region` | `Region` |
| `countries` | `incomeGroup` | `Income Group` |
| `indicators` | `_id`, `code` | `Series Code` de `WDISeries.csv`, seulement s'il fait partie des six codes du périmètre |
| `indicators` | `name` | `Indicator Name` |
| `indicators` | `unit` | `Unit of measure` |
| `indicators` | `aggregationMethod` | `Aggregation method` |
| `observations` | `_id` | concaténation de `Country Code`, `-` et `Indicator Code` |
| `observations` | `countryCode` | `Country Code` de `WDICSV.csv` |
| `observations` | `indicatorCode` | `Indicator Code` |
| `observations` | `values` | colonnes annuelles non vides, converties en `{year: int, value: nombre}` et triées par année croissante |

Conserver dans `countries` uniquement les lignes dont `Region` n'est pas vide. Lors de la transformation de `WDICSV.csv`, conserver uniquement les lignes dont `Country Code` existe dans `countries` et dont `Indicator Code` fait partie des six indicateurs retenus. Cela exclut les agrégats comme `WLD` et `AFE`, ainsi que `INX`, qui n'a pas de ligne dans `WDICountry.csv`.

Une cellule annuelle vide ne produit aucun élément dans `values`. Ne pas la convertir en zéro ou en `null`. Ne pas créer de document `observations` si toutes les cellules annuelles de la ligne sont vides. Le couple `countryCode` et `indicatorCode` doit apparaître une seule fois. Le jeu fourni respecte déjà cette unicité.

MongoDB ne vérifie pas qu'un `countryCode` ou un `indicatorCode` existe dans une autre collection. La transformation doit faire ce contrôle avant l'import. Les validateurs ci-dessous vérifient la forme et les types des documents, pas les relations entre collections.

### Ordre de création et d'import

1. Transformer les trois CSV en documents JSON ou JSON Lines selon le mapping ci-dessus. Un import direct de `WDICSV.csv` ne peut pas construire le tableau imbriqué `values`.
2. Créer les trois collections avec leurs validateurs avant l'import.
3. Importer `countries`, puis `indicators`, puis `observations`.
4. Vérifier les nombres de documents, puis créer et mesurer les index décrits dans [index.md](index.md).

Le notebook affiche le nombre de pays, d'indicateurs et de séries non vides produits avant l'import. Ces nombres servent de contrôle pour la version des CSV présente dans `data/` ; ils doivent correspondre aux documents attendus lors de l'import.

Validation Atlas :

```javascript
db.createCollection("countries",{validator:{$jsonSchema:{
 bsonType:"object",required:["_id","code","name","region","incomeGroup"],
 properties:{
  _id:{bsonType:"string"},code:{bsonType:"string"},name:{bsonType:"string"},
  region:{bsonType:"string"},incomeGroup:{bsonType:"string"}
 }
}},validationLevel:"strict",validationAction:"error"})

db.createCollection("indicators",{validator:{$jsonSchema:{
 bsonType:"object",required:["_id","code","name","unit","aggregationMethod"],
 properties:{
  _id:{bsonType:"string"},code:{bsonType:"string"},name:{bsonType:"string"},
  unit:{bsonType:"string"},aggregationMethod:{bsonType:"string"}
 }
}},validationLevel:"strict",validationAction:"error"})

db.createCollection("observations",{validator:{$jsonSchema:{
 bsonType:"object",required:["_id","countryCode","indicatorCode","values"],
 properties:{
  _id:{bsonType:"string"},countryCode:{bsonType:"string"},indicatorCode:{bsonType:"string"},
  values:{bsonType:"array",items:{bsonType:"object",required:["year","value"],
   properties:{year:{bsonType:"int"},value:{bsonType:["double","int","long","decimal"]}}}}
 }
}},validationLevel:"strict",validationAction:"error"})
```

Les trois index retenus sont `{indicatorCode:1,countryCode:1}` avec contrainte unique, `{countryCode:1,indicatorCode:1}` pour les accès qui commencent uniquement par le pays, et `countries:{region:1,incomeGroup:1}` pour les recherches directes sur ces champs. L'index multikey `{indicatorCode:1,"values.year":1}` reste un test optionnel, pas un des trois index retenus. Le détail et les limites sont dans [index.md](index.md).
