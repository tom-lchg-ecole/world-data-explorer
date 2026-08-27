# Télécharger le dataset

```
https://datacatalogfiles.worldbank.org/ddh-published/0037712/DR0095335/WDI_CSV_2026_07_15.zip
```

Et extraire tous les fichiers dans le dossier `data`

## Documentation du projet

- [Agrégations MongoDB](docs/agregation.md)
- [Fiche de modélisation](docs/modelisation.md)
- [Index MongoDB](docs/index.md)

## Modélisation MongoDB justifiée

La base ne charge que les six indicateurs nécessaires aux quatre analyses : `SH.DYN.MORT`, `IT.NET.USER.ZS`, `SP.POP.TOTL`, `NY.GDP.PCAP.CD`, `SP.DYN.LE00.IN` et `EG.ELC.RNEW.ZS`. Les agrégats de la Banque mondiale sans région (par exemple `WLD`) sont exclus.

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

| Relation | Cardinalité | Décision | Question qui a tranché | Coût / limite |
|---|---|---|---|---|
| `countries` → `observations` | 1 → 0..N | Référence par `countryCode`, égal à `countries._id`; les métadonnées pays restent normalisées dans `countries`. | Un pays est-il présent dans plusieurs séries et ses métadonnées peuvent-elles évoluer indépendamment ? Oui. | Les analyses qui ont besoin du nom, de la région ou du revenu font un `$lookup`. MongoDB ne garantit pas la référence : le notebook filtre les pays inconnus avant import. |
| `indicators` → `observations` | 1 → 0..N | Référence par `indicatorCode`, égal à `indicators._id`; définition et unité centralisées dans `indicators`. | La même définition d’indicateur est-elle utilisée par beaucoup de pays ? Oui. | Un `$lookup` n’est requis que pour afficher ses métadonnées. Le chargement vérifie que le code fait partie des six indicateurs retenus. |
| `observations` → `values` | 1 → 1..N, embarqué | Les valeurs annuelles d’un couple pays–indicateur sont regroupées dans le tableau `values`, trié par année. | Les analyses lisent-elles plusieurs années de la même série ensemble ? Oui : deux ou quatre années selon l’analyse. | Les filtres annuels utilisent `$unwind` et une modification réécrit le document. En échange, une série se lit en un document et reste loin de 16 Mo. |
| Couple pays–indicateur | 1 → 1 document | `_id = countryCode + "-" + indicatorCode`, renforcé par l’index unique `{indicatorCode, countryCode}`. | Plusieurs séries peuvent-elles exister pour un même pays et indicateur ? Non. | L’index consomme de l’espace et ralentit légèrement les écritures, mais empêche les doublons qui fausseraient les agrégations. |

Ce modèle privilégie les lectures analytiques : les pipelines filtrent d’abord un indicateur, lisent les années utiles, puis joignent le pays. Il évite à la fois un document pays trop volumineux et un document par valeur annuelle, qui multiplierait les documents et les regroupements.

La fiche détaillée (règles de transformation, validateurs, exemples de documents et index) est disponible dans [docs/modelisation.md](docs/modelisation.md).
