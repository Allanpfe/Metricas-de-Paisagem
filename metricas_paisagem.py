"""
metricas_paisagem.py
====================
Extrai métricas de paisagem por polígono (parque, fragmento ou qualquer área)
a partir de shapefiles vetoriais de classes de uso e ocupação do solo (LULC)
ou de rasters classificados.

Métricas calculadas
-------------------
  GA    — Área total do polígono (ha)
  WA    — Área de vegetação/cobertura de interesse (ha)
  PA    — Proporção da área de interesse em relação ao total (%)
  PP    — Perímetro do polígono (m)
  PPAR  — Razão Perímetro/Área (m/ha) — forma do fragmento
  PFD   — Dimensão Fractal do Perímetro — complexidade da borda
  PIL   — Índice de Paisagem Integrado (WA × PA / PPAR)
  NF    — Número de fragmentos de vegetação dentro do polígono

Dependências
------------
  pip install geopandas shapely numpy pandas openpyxl
"""

from __future__ import annotations
from pathlib import Path
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import geopandas as gpd
from shapely.geometry import mapping

# ══════════════════════════════════════════════════════════════════════════════
# CONFIGURAÇÕES
# ══════════════════════════════════════════════════════════════════════════════

CONFIG = {
    # Shapefile / GeoPackage das unidades de análise (parques, fragmentos…)
    "shapefile_areas":      r"caminho/para/areas_verdes.shp",

    # Coluna de identificação de cada área
    "coluna_nome":          "nome",

    # ── OPÇÃO A: shapefiles vetoriais de classes LULC ─────────────────────────
    # Use se você tiver shapefiles separados por classe (ex.: gerados por OBIA).
    # Deixe None para ignorar uma classe.
    "shp_vegetacao":        r"caminho/para/vegetacao.shp",
    "shp_agua":             r"caminho/para/agua.shp",
    "shp_impermeavel":      None,

    # Coluna no shapefile de vegetação que distingue veg. densa da esparsa.
    # Deixe None se não houver subdivisão.
    "shp_veg_densa":        None,

    # ── OPÇÃO B: raster classificado (LULC) ───────────────────────────────────
    # Use se você tiver um único raster com classes numéricas.
    # Deixe None para usar apenas vetorial (Opção A).
    "raster_lulc":          None,        # ex.: "caminho/lulc.tif"
    "valor_vegetacao":      [2, 4],      # valores de pixel considerados vegetação
    "valor_agua":           [1],
    "valor_impermeavel":    [3],

    # CRS de trabalho (projetado, metros)
    "crs_trabalho":         "EPSG:31983",

    # Saídas
    "dir_saida":            r"saida_metricas/",
    "excel_saida":          r"saida_metricas/metricas_paisagem.xlsx",
}

# ══════════════════════════════════════════════════════════════════════════════
# FUNÇÕES
# ══════════════════════════════════════════════════════════════════════════════

def area_intersecao_ha(geom_area, gdf_classe: gpd.GeoDataFrame) -> float:
    """Área (ha) da interseção entre um polígono e um GeoDataFrame de classe."""
    if gdf_classe is None or gdf_classe.empty:
        return 0.0
    try:
        clip = gdf_classe.clip(geom_area)
        return float(clip.geometry.area.sum() / 10_000)
    except Exception:
        return 0.0


def contar_fragmentos(geom_area, gdf_classe: gpd.GeoDataFrame) -> int:
    """Conta polígonos individuais de uma classe dentro do polígono de análise."""
    if gdf_classe is None or gdf_classe.empty:
        return 0
    try:
        clip = gdf_classe.clip(geom_area)
        return int(len(clip))
    except Exception:
        return 0


def dimensao_fractal(perimetro: float, area: float) -> float:
    """
    Dimensão Fractal do Perímetro (PFD).

    PFD = 2 × ln(P/4) / ln(A)

    Valores entre 1.0 (forma simples) e 2.0 (forma muito irregular).
    Referência: McGarigal & Marks (1995) — FRAGSTATS manual.
    """
    if area <= 0 or perimetro <= 0:
        return np.nan
    try:
        return round(2 * np.log(perimetro / 4) / np.log(area), 4)
    except Exception:
        return np.nan


def area_raster_por_classes_ha(geom, arr_lulc, transform, classes: list) -> float:
    """Área (ha) de pixels pertencentes às classes dentro do polígono."""
    try:
        from rasterio.features import geometry_mask
        mask = geometry_mask(
            [mapping(geom)], transform=transform,
            invert=True, out_shape=arr_lulc.shape,
        )
        pixels = np.sum(np.isin(arr_lulc[mask], classes))
        pixel_area_m2 = abs(transform.a * transform.e)
        return round(float(pixels * pixel_area_m2 / 10_000), 4)
    except Exception:
        return 0.0


def calcular_metricas(row, gdf_veg=None, gdf_agua=None, gdf_imp=None,
                      arr_lulc=None, tr_lulc=None) -> dict:
    """Calcula todas as métricas para um polígono."""
    geom = row.geometry
    nome = str(row[CONFIG["coluna_nome"]])

    ga   = round(geom.area / 10_000, 4)          # ha
    pp   = round(geom.length, 2)                  # m
    ppar = round(pp / ga, 4) if ga > 0 else np.nan

    # Dimensão fractal
    pfd = dimensao_fractal(pp, geom.area)

    # Área de vegetação
    if arr_lulc is not None:
        wa_ha = area_raster_por_classes_ha(geom, arr_lulc, tr_lulc,
                                            CONFIG["valor_vegetacao"])
        wa_agua = area_raster_por_classes_ha(geom, arr_lulc, tr_lulc,
                                              CONFIG["valor_agua"])
        wa_imp  = area_raster_por_classes_ha(geom, arr_lulc, tr_lulc,
                                              CONFIG["valor_impermeavel"])
        nf = np.nan  # não disponível via raster diretamente
    else:
        wa_ha   = area_intersecao_ha(geom, gdf_veg)
        wa_agua = area_intersecao_ha(geom, gdf_agua)
        wa_imp  = area_intersecao_ha(geom, gdf_imp)
        nf      = contar_fragmentos(geom, gdf_veg)

    pa  = round(wa_ha / ga * 100, 2) if ga > 0 else np.nan  # %

    # PIL — Índice de Paisagem Integrado
    pil = round(wa_ha * pa / ppar, 4) if (pa and ppar and ppar > 0) else np.nan

    return {
        "nome":        nome,
        "GA_ha":       ga,
        "PP_m":        pp,
        "WA_ha":       wa_ha,
        "WA_agua_ha":  wa_agua,
        "WA_imp_ha":   wa_imp,
        "PA_pct":      pa,
        "PPAR":        ppar,
        "PFD":         pfd,
        "PIL":         pil,
        "NF":          nf,
    }


def main():
    dir_saida = Path(CONFIG["dir_saida"])
    dir_saida.mkdir(parents=True, exist_ok=True)
    crs = CONFIG["crs_trabalho"]

    print("Carregando shapefile de áreas...")
    gdf = gpd.read_file(CONFIG["shapefile_areas"]).to_crs(crs)
    print(f"  {len(gdf)} polígonos.")

    # Carregar camadas vetoriais (Opção A)
    def _ler_shp(caminho):
        if caminho and Path(caminho).exists():
            return gpd.read_file(caminho).to_crs(crs)
        return None

    gdf_veg  = _ler_shp(CONFIG["shp_vegetacao"])
    gdf_agua = _ler_shp(CONFIG["shp_agua"])
    gdf_imp  = _ler_shp(CONFIG["shp_impermeavel"])

    # Carregar raster LULC (Opção B)
    arr_lulc, tr_lulc = None, None
    if CONFIG.get("raster_lulc") and Path(CONFIG["raster_lulc"]).exists():
        import rasterio
        from rasterio.warp import calculate_default_transform, reproject, Resampling
        from rasterio.crs import CRS
        print("Carregando raster LULC...")
        with rasterio.open(CONFIG["raster_lulc"]) as src:
            transform_dst, w, h = calculate_default_transform(
                src.crs, CRS.from_string(crs), src.width, src.height, *src.bounds)
            arr_lulc = np.empty((h, w), dtype=np.uint8)
            reproject(source=rasterio.band(src, 1), destination=arr_lulc,
                      src_transform=src.transform, src_crs=src.crs,
                      dst_transform=transform_dst, dst_crs=CRS.from_string(crs),
                      resampling=Resampling.nearest)
            tr_lulc = transform_dst

    print("\nCalculando métricas...")
    resultados = []
    for i, (_, row) in enumerate(gdf.iterrows(), 1):
        nome = str(row[CONFIG["coluna_nome"]])
        print(f"  [{i}/{len(gdf)}] {nome}")
        try:
            m = calcular_metricas(row, gdf_veg, gdf_agua, gdf_imp,
                                   arr_lulc, tr_lulc)
            resultados.append(m)
        except Exception as e:
            print(f"    ⚠ Erro: {e}")

    df = pd.DataFrame(resultados)
    df.to_excel(CONFIG["excel_saida"], index=False)
    print(f"\n✓ Métricas salvas em: {CONFIG['excel_saida']}")
    print(df.to_string(index=False))


if __name__ == "__main__":
    main()
