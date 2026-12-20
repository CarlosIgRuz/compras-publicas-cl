from datetime import datetime

import pandas as pd

from compras.geo.comunas import ALIAS, clave, filas_seed
from compras.monitor.obras import MONTO_MIN_CLP, VENTANA_DIAS, compactar, seleccionar

AHORA = datetime(2026, 12, 20, 5, 0)


def obra(codigo, situacion, monto=200e6, adj=None, cierre=None, comuna=13101, **kw):
    return {"codigo": codigo, "nombre": f"Obra {codigo}", "organismo": "MOP", "situacion": situacion,
            "cod_comuna": comuna, "monto_clp": monto, "fecha_adjudicacion": pd.Timestamp(adj) if adj else pd.NaT,
            "fecha_cierre": pd.Timestamp(cierre) if cierre else pd.NaT, "duracion_contrato_dias": kw.get("dur"),
            "empresas_adjudicadas": kw.get("empresas"), "ubicacion_segun": kw.get("u", "comprador")}


def test_seleccion_ventana_abiertas_comuna_y_monto():
    df = pd.DataFrame([
        obra("RECIENTE", "adjudicada", adj="2026-12-15", empresas="CONSTRUCTORA X", dur=180),
        obra("VIEJA", "adjudicada", adj="2026-07-01"),  # fuera de la ventana
        obra("ABIERTA", "publicada", monto=None, cierre="2026-12-28"),
        obra("CERRADA", "publicada", cierre="2026-12-10"),          # ya cerró: no se muestra
        obra("SIN_COMUNA", "adjudicada", adj="2026-12-01", comuna=None),
        obra("CHICA", "adjudicada", adj="2026-12-01", monto=MONTO_MIN_CLP - 1),
    ])
    sel, meta = seleccionar(df, AHORA)
    assert list(sel["codigo"]) == ["RECIENTE", "ABIERTA"]  # monto desconocido al final
    assert meta["sin_comuna"] == 1
    assert meta["ventana"] == {"dias": VENTANA_DIAS, "desde": "2026-08-17", "hasta": "2026-12-15"}

    filas = compactar(sel)
    assert filas[0] == {"c": "RECIENTE", "n": "Obra RECIENTE", "o": "MOP", "k": 13101, "s": "a", "f": "2026-12-15",
                        "u": "comprador", "m": 200_000_000, "d": 180, "e": "CONSTRUCTORA X"}
    assert filas[1]["s"] == "p" and filas[1]["f"] == "2026-12-28" and "m" not in filas[1] and "e" not in filas[1]


def test_clave_de_comuna_y_alias():
    assert clave("Ñuñoa") == "nunoa"
    assert clave("Llay-Llay") == "llay llay"
    assert clave("  San Vicente de Tagua Tagua ") == "san vicente de tagua tagua"
    comunas = [{"cod_comuna": i, "comuna": c, "region": "R"} for i, c in enumerate(sorted(set(ALIAS.values())))]
    filas = filas_seed(comunas)
    por_clave = {f["clave"]: f["comuna"] for f in filas}
    assert por_clave["santiago centro"] == "Santiago" and por_clave["santiago"] == "Santiago"
    assert len(filas) == len(comunas) + len(ALIAS)
