"""Límites comunales para el mapa de obras.

Genera, a partir de los mapas vectoriales de la Biblioteca del Congreso Nacional (BCN), en la
versión GeoJSON de https://github.com/fcortes/Chile-GeoJSON:
- `src/compras/api/static/comunas.geojson`: polígonos simplificados (lo dibuja la página de demo).
- `dbt/seeds/comunas.csv`: una fila por nombre de comuna (oficial y variantes que usa Mercado Público)
  con su código, para unir las licitaciones a su comuna en dbt.

Se corre una sola vez (los límites comunales casi no cambian) y los archivos quedan versionados.
Uso: python -m compras.geo.comunas ruta/comunas.geojson
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import unicodedata
from pathlib import Path

GEOJSON_SALIDA = Path("src/compras/api/static/comunas.geojson")
SEED_SALIDA = Path("dbt/seeds/comunas.csv")
TOLERANCIA_GRADOS = 0.005  # ~500 m: suficiente para un mapa nacional y deja el archivo liviano
AREA_MIN_ISLA = 0.0005  # grados² (~5 km²): las islas más chicas se omiten (son la mayor parte del peso)

# Nombres que usa Mercado Público (ComunaUnidad) distintos del nombre oficial de la BCN.
ALIAS = {
    "Santiago Centro": "Santiago",
    "Puerto Natales": "Natales",
    "Llay-Llay": "Llaillay",
    "Alto Bio Bio": "Alto Biobío",
    "San Vicente de Tagua Tagua": "San Vicente",
    "La Calera": "Calera",
    "Til Til": "Tiltil",
    "Chol Chol": "Cholchol",
    "Puerto Saavedra": "Saavedra",
    "Torres del Payne": "Torres del Paine",
    "Las Guaitecas": "Guaitecas",
    "Trehuaco": "Treguaco",
}


def clave(nombre: str | None) -> str:
    """Nombre normalizado para unir: sin tildes, minúsculas, solo letras y números.
    Debe coincidir con la expresión SQL de `fct_obras` (strip_accents + regexp_replace)."""
    s = unicodedata.normalize("NFKD", nombre or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def filas_seed(comunas: list[dict]) -> list[dict]:
    """`comunas`: [{"cod_comuna", "comuna", "region"}] → filas del seed, con los alias."""
    por_nombre = {c["comuna"]: c for c in comunas}
    filas = [{"clave": clave(c["comuna"]), **c} for c in comunas]
    for alias, oficial in ALIAS.items():
        filas.append({"clave": clave(alias), **por_nombre[oficial]})
    claves = [f["clave"] for f in filas]
    assert len(claves) == len(set(claves)), "claves de comuna repetidas"
    return sorted(filas, key=lambda f: f["clave"])


def generar(fuente: Path, geojson_salida: Path = GEOJSON_SALIDA, seed_salida: Path = SEED_SALIDA) -> None:
    from shapely.geometry import MultiPolygon, mapping, shape

    origen = json.loads(fuente.read_text(encoding="utf-8"))
    features, comunas = [], []
    for f in origen["features"]:
        p = f["properties"]
        geom = shape(f["geometry"])
        if geom.geom_type == "MultiPolygon":
            partes = [g for g in geom.geoms if g.area >= AREA_MIN_ISLA] or [max(geom.geoms, key=lambda g: g.area)]
            geom = MultiPolygon(partes) if len(partes) > 1 else partes[0]
        geom = geom.simplify(TOLERANCIA_GRADOS, preserve_topology=True)
        geo = json.loads(json.dumps(mapping(geom)), parse_float=lambda x: round(float(x), 3))
        comuna = {"cod_comuna": int(p["cod_comuna"]), "comuna": p["Comuna"], "region": p["Region"]}
        comunas.append(comuna)
        features.append({"type": "Feature", "properties": {"cod": comuna["cod_comuna"], "comuna": comuna["comuna"]},
                         "geometry": geo})
    geojson_salida.write_text(json.dumps({"type": "FeatureCollection", "features": features},
                                         ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    seed_salida.parent.mkdir(parents=True, exist_ok=True)
    with seed_salida.open("w", encoding="utf-8", newline="") as out:
        w = csv.DictWriter(out, fieldnames=["clave", "cod_comuna", "comuna", "region"])
        w.writeheader()
        w.writerows(filas_seed(comunas))
    print(f"{len(features)} comunas → {geojson_salida} ({geojson_salida.stat().st_size / 1e3:.0f} KB) y {seed_salida}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("fuente", type=Path, help="comunas.geojson de fcortes/Chile-GeoJSON (BCN)")
    generar(ap.parse_args(argv).fuente)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
