# metricas_paisagem

Extrai métricas quantitativas de paisagem para cada polígono de uma camada vetorial, a partir de shapefiles de classes LULC (uso e cobertura do solo) ou de um raster classificado.

---

## Métricas calculadas

| Sigla | Nome | Unidade | Descrição |
|-------|------|---------|-----------|
| **GA** | Green Area | ha | Área total do polígono |
| **WA** | Woody/Vegetation Area | ha | Área de vegetação dentro do polígono |
| **PA** | Proportion Area | % | WA / GA × 100 |
| **PP** | Park Perimeter | m | Perímetro do polígono |
| **PPAR** | Perimeter–Area Ratio | m/ha | Indicador de forma |
| **PFD** | Perimeter Fractal Dimension | — | Complexidade da borda (1–2) |
| **PIL** | Integrated Landscape Index | — | WA × PA / PPAR |
| **NF** | Number of Fragments | — | Fragmentos de vegetação no interior |

> **PFD** calculado segundo McGarigal & Marks (1995) — FRAGSTATS.

---

## Instalação

```bash
pip install geopandas shapely numpy pandas openpyxl
```

Para usar a Opção B (raster LULC), adicione:

```bash
pip install rasterio
```

## Configuração

### Opção A — shapefiles vetoriais por classe (OBIA, digitalização manual)

```python
CONFIG = {
    "shapefile_areas":  "areas_verdes.shp",
    "coluna_nome":      "nome",
    "shp_vegetacao":    "vegetacao.shp",
    "shp_agua":         "agua.shp",
    "shp_impermeavel":  None,           # opcional
    "raster_lulc":      None,           # desativa Opção B
    "crs_trabalho":     "EPSG:31983",
    "excel_saida":      "saida/metricas.xlsx",
}
```

### Opção B — raster classificado

```python
CONFIG = {
    "shapefile_areas":  "areas_verdes.shp",
    "raster_lulc":      "lulc.tif",
    "valor_vegetacao":  [2, 4],         # valores de pixel = vegetação
    "valor_agua":       [1],
    "valor_impermeavel": [3],
    "shp_vegetacao":    None,           # desativa Opção A
    "crs_trabalho":     "EPSG:31983",
    "excel_saida":      "saida/metricas.xlsx",
}
```

## Uso

```bash
python metricas_paisagem.py
```

## Saída

```
saida_metricas/
└── metricas_paisagem.xlsx
```

Cada linha corresponde a um polígono da camada de entrada.

## Referência

McGarigal, K. & Marks, B. J. (1995). *FRAGSTATS: spatial pattern analysis program for quantifying landscape structure*. USDA Forest Service General Technical Report PNW-GTR-351.
