"""Mapa de obras: dónde se están adjudicando y licitando obras de construcción.

Idea de uso: quien ofrece alojamiento para trabajadores (o arriendo de equipos) ve en qué comunas
se vienen obras grandes y largas, y qué empresa constructora las ganó.
Se actualiza cada día en el monitoreo, desde la tabla `fct_obras` del warehouse.

Salida: `reports/obras.json`, que lee la pestaña "Mapa de obras" de la demo.
- `obras`: adjudicadas en los últimos VENTANA_DIAS días (hasta la última adjudicación en los datos)
  y publicadas que siguen abiertas (cierre futuro). Solo con comuna conocida y monto desconocido o de
  al menos MONTO_MIN_CLP (las obras chicas no mueven cuadrillas).
- Claves cortas para que el archivo pese poco: c código, n nombre, o organismo, k código de comuna (BCN),
  s situación ("a" adjudicada, "p" abierta), m monto CLP, d duración en días, e empresa(s) adjudicada(s),
  f fecha (adjudicación o cierre), u ubicación según "nombre" de la obra o el "comprador".

Uso: python -m compras.monitor.obras [--db data/warehouse.duckdb]
Fuente de los datos: Dirección ChileCompra. Límites comunales: Biblioteca del Congreso Nacional.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

VENTANA_DIAS = 120
MONTO_MIN_CLP = 10_000_000
TZ_CHILE = ZoneInfo("America/Santiago")


def _fecha(x) -> str | None:
    return None if pd.isna(x) else pd.Timestamp(x).strftime("%Y-%m-%d")


def seleccionar(obras: pd.DataFrame, ahora: datetime) -> tuple[pd.DataFrame, dict]:
    """Filtra `fct_obras`: adjudicadas recientes y publicadas aún abiertas, con comuna y monto relevante."""
    adj = obras[obras["situacion"] == "adjudicada"]
    fadj = pd.to_datetime(adj["fecha_adjudicacion"])
    hasta = fadj.max()
    desde = hasta - pd.Timedelta(days=VENTANA_DIAS)
    adj = adj[fadj > desde]
    pub = obras[obras["situacion"] == "publicada"]
    pub = pub[pd.to_datetime(pub["fecha_cierre"]) > pd.Timestamp(ahora.replace(tzinfo=None))]
    sel = pd.concat([adj, pub])
    sin_comuna = int(sel["cod_comuna"].isna().sum())
    sel = sel[sel["cod_comuna"].notna()]
    sel = sel[sel["monto_clp"].isna() | (sel["monto_clp"] >= MONTO_MIN_CLP)]
    sel = sel.sort_values(["monto_clp", "codigo"], ascending=[False, True], na_position="last")
    ventana = {"dias": VENTANA_DIAS, "desde": _fecha(desde), "hasta": _fecha(hasta)}
    return sel, {"ventana": ventana, "sin_comuna": sin_comuna}


def compactar(sel: pd.DataFrame) -> list[dict]:
    filas = []
    for f in sel.itertuples():
        adjudicada = f.situacion == "adjudicada"
        fila = {
            "c": f.codigo, "n": f.nombre, "o": f.organismo, "k": int(f.cod_comuna),
            "s": "a" if adjudicada else "p",
            "f": _fecha(f.fecha_adjudicacion if adjudicada else f.fecha_cierre),
            "u": f.ubicacion_segun,
        }
        if not pd.isna(f.monto_clp):
            fila["m"] = int(round(f.monto_clp))
        if not pd.isna(f.duracion_contrato_dias):
            fila["d"] = int(round(f.duracion_contrato_dias))
        if adjudicada and isinstance(f.empresas_adjudicadas, str):
            fila["e"] = f.empresas_adjudicadas
        filas.append(fila)
    return filas


def main(argv: list[str] | None = None) -> int:
    import duckdb

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", type=Path, default=Path("data/warehouse.duckdb"))
    ap.add_argument("--salida", type=Path, default=Path("reports/obras.json"))
    a = ap.parse_args(argv)

    con = duckdb.connect(str(a.db), read_only=True)
    obras = con.execute("select * from fct_obras").df()
    con.close()
    ahora = datetime.now(TZ_CHILE)
    sel, meta = seleccionar(obras, ahora)
    salida = {
        "generado": ahora.isoformat(timespec="minutes"),
        **meta,
        "monto_min_clp": MONTO_MIN_CLP,
        "obras": compactar(sel),
        "fuente": "Dirección ChileCompra; límites comunales: Biblioteca del Congreso Nacional",
    }
    a.salida.parent.mkdir(parents=True, exist_ok=True)
    a.salida.write_text(json.dumps(salida, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    n_adj = sum(o["s"] == "a" for o in salida["obras"])
    print(f"{n_adj} obras adjudicadas y {len(salida['obras']) - n_adj} abiertas → {a.salida}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
