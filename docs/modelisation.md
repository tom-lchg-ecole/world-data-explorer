# Fiche de modélisation MongoDB Atlas

## Objectif et périmètre

La base sert à répondre aux quatre analyses décrites dans [agregation.md](agregation.md) : mortalité des moins de cinq ans, fracture numérique par revenu, relation PIB/espérance de vie et évolution de l'électricité renouvelable. Les données proviennent de `WDICSV.csv`, `WDICountry.csv` et `WDISeries.csv`.

Pour ne charger dans Atlas que ce qui est utile à ces analyses, la transformation conserve les six indicateurs suivants :

| Code | Usage |
|---|---|
| `SH.DYN.MORT` | analyse 1 : mortalité avant cinq ans |
| `IT.NET.USER.ZS` | analyse 2 : utilisation d'Internet |
| `SP.POP.TOTL` | analyse 2 : pondération par population |
| `NY.GDP.PCAP.CD` | analyse 3 : PIB par habitant |
| `SP.DYN.LE00.IN` | analyse 3 : espérance de vie |
| `EG.ELC.RNEW.ZS` | analyse 4 : électricité renouvelable |

Les pays sans région sont exclus : ce sont des agrégats de la Banque mondiale (par exemple `WLD` ou `AFE`), pas des pays comparables dans les visualisations demandées.

## Schéma retenu

```mermaid
erDiagram
    COUNTRIES ||--o{ OBSERVATIONS : "countryCode -> _id"
    INDICATORS ||--o{ OBSERVATIONS : "indicatorCode -> _id"

    COUNTRIES {
      string _id PK "code pays, ex. FRA"
      string name
      string region
      string incomeGroup
    }
    INDICATORS {
      string _id PK "code indicateur"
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

Exemples de documents :

```javascript
// countries
{ _id: "FRA", code: "FRA", name: "France",
  region: "Europe & Central Asia", incomeGroup: "High income" }

// indicators
{ _id: "SP.DYN.LE00.IN", code: "SP.DYN.LE00.IN",
  name: "Life expectancy at birth, total (years)", unit: "Years",
  aggregationMethod: "Weighted average" }

// observations
{ _id: "FRA-SP.DYN.LE00.IN", countryCode: "FRA",
  indicatorCode: "SP.DYN.LE00.IN",
  values: [{ year: 2000, value: 79.0561 }, { year: 2024, value: 82.9805 }] }
```

## Fiche des relations et décisions

| Relation | Cardinalité | Décision | Question qui a tranché | Coût et limite |
|---|---|---|---|---|
| `countries` → `observations` | 1 → 0..N | Référencer le pays par `observations.countryCode`, qui vaut `countries._id`. Les métadonnées du pays restent dans `countries`. | « Un pays apparaît-il dans beaucoup de séries et ses métadonnées peuvent-elles être corrigées indépendamment ? » Oui : chaque pays porte plusieurs indicateurs et région/groupe de revenu ne doivent avoir qu'une source de vérité. | Chaque analyse nécessitant le nom, la région ou le groupe de revenu fait un `$lookup`. MongoDB ne garantit pas l'intégrité référentielle : la transformation filtre donc les codes pays inconnus. |
| `indicators` → `observations` | 1 → 0..N | Référencer l'indicateur par `observations.indicatorCode`, qui vaut `indicators._id`. | « Une même définition, unité et méthode d'agrégation est-elle réutilisée pour de nombreux pays ? » Oui : une fiche indicateur est commune à tous les pays. | Un `$lookup` supplémentaire est nécessaire seulement si une analyse affiche les métadonnées de l'indicateur. Le chargement doit vérifier que le code existe dans `indicators`. |
| `observations` → `values` | 1 → 1..N, embarqué | Embarquer les mesures annuelles d'un couple pays–indicateur dans `values`, trié par année. | « Les analyses lisent-elles plusieurs années d'une même série ensemble ? » Oui : les analyses 1 et 4 comparent deux années, l'analyse 2 en lit quatre, et les séries ne dépassent pas 66 années. | Les filtres sur l'année demandent `$unwind`, et une mise à jour d'une valeur réécrit le document. En échange, une série entière s'obtient en un seul document et la taille reste très loin de la limite MongoDB de 16 Mo. |
| Couple pays–indicateur | 1 → 1 document `observations` | Identifier le document par `_id = countryCode + "-" + indicatorCode` et imposer aussi l'unicité de `{ indicatorCode, countryCode }`. | « Peut-il y avoir plusieurs séries pour le même pays et le même indicateur ? » Non, les années appartiennent à une seule série. | L'unicité consomme un index et ajoute un coût aux insertions. Elle évite les doublons qui fausseraient les agrégations. |

## Pourquoi ne pas tout embarquer dans le pays ?

Un document `countries` contenant tous les indicateurs et toutes leurs valeurs annuelles éviterait le `$lookup` vers les pays. Cependant, il deviendrait un document très large, plus délicat à mettre à jour, et il faudrait parcourir de nombreuses séries pour sélectionner un indicateur. Le modèle retenu crée un document par couple pays–indicateur : c'est le bon niveau de lecture des pipelines, qui commencent tous par filtrer un code indicateur.

À l'inverse, créer un document par mesure annuelle multiplierait fortement le nombre de documents. Les comparaisons entre années nécessiteraient alors de regrouper des documents séparés. Le tableau `values` garde les mesures d'une série ensemble tout en restant petit.

## Contraintes, qualité et transformations

- Lire les CSV avec un lecteur compatible UTF-8 BOM, champs entre guillemets et retours à la ligne ; en Python, `csv.DictReader(..., encoding="utf-8-sig", newline="")` répond à cette contrainte.
- Créer `countries` à partir de `WDICountry.csv` en ne conservant que les lignes dont `Region` n'est pas vide.
- Créer `indicators` uniquement pour les six codes du périmètre. Les documents reprennent le nom, l'unité et la méthode d'agrégation de `WDISeries.csv`.
- Conserver dans `WDICSV.csv` seulement un code pays connu, un des six indicateurs et au moins une valeur annuelle non vide. Une cellule vide ne devient ni `0` ni `null` : elle est absente de `values`.
- Convertir les années en entiers et les valeurs en nombres, puis trier `values` par année croissante.
- Importer dans l'ordre `countries`, `indicators`, puis `observations`. Les validateurs indiqués dans [agregation.md](agregation.md) contrôlent les types ; le notebook contrôle les références avant l'import.

## Index retenus

Les index et leurs compromis sont détaillés dans [index.md](index.md). Ils répondent aux accès réels sans prétendre accélérer ce qu'ils ne couvrent pas.

| Index | Décision et question | Coût |
|---|---|---|
| `observations: { indicatorCode: 1, countryCode: 1 }`, unique | Retenu car les quatre pipelines commencent par `indicatorCode`, et il garantit une série unique par pays et indicateur. | Espace disque et maintenance à chaque écriture ; ne supprime pas le coût de `$unwind` sur `values`. |
| `observations: { countryCode: 1, indicatorCode: 1 }` | À conserver seulement si l'application consulte fréquemment toutes les séries d'un pays. Il est inutile pour une recherche qui ne commence pas par le pays. | Deuxième index proche du premier : coût de stockage et d'écriture additionnel. |
| `countries: { region: 1, incomeGroup: 1 }` | Utile pour les recherches directes par région et revenu. Les `$lookup` des pipelines utilisent déjà l'index automatique `_id_`. | Ne rend pas automatiquement plus rapide un `$match` placé après un `$lookup`; il faut le mesurer avec `explain`. |

L'index multikey `{ indicatorCode: 1, "values.year": 1 }` reste un essai mesurable. Comme beaucoup de séries partagent les mêmes années, il peut être peu sélectif ; il ne fait donc pas partie des trois index principaux.

## Conséquences pour les analyses

Le choix privilégie les lectures analytiques demandées : filtrer d'abord les quelques séries utiles, déplier les années nécessaires, puis joindre le pays pour le contexte. Il accepte le coût de ce `$lookup` afin de garder les métadonnées pays normalisées et corrigeables. Les résultats restent descriptifs : les données manquantes, les méthodes de mesure et les changements de classification doivent être rappelés lors de l'interprétation.
