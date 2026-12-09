# Monitoreo del modelo de licitaciones desiertas

Generado: 2026-12-09T00:19:06 · Modelo: 2026-10-24 (46 días)

**No es necesario reentrenar.**

## 1. ¿Cambiaron los datos?
Licitaciones publicadas en los últimos 28 días (2026-11-07 → 2026-12-05, n = 8963) frente a la cohorte de entrenamiento (n = 33118). PSI: < 0.1 estable, 0.1–0.25 vigilar, > 0.25 alerta.

| Variable | PSI | Estado |
|---|---|---|
| rubro_principal | 0.038 | 🟢 estable |
| dia_semana_publicacion | 0.017 | 🟢 estable |
| hora_publicacion | 0.008 | 🟢 estable |
| region | 0.008 | 🟢 estable |
| log_monto | 0.006 | 🟢 estable |
| n_items | 0.005 | 🟢 estable |
| tipo | 0.005 | 🟢 estable |
| monto_desconocido | 0.002 | 🟢 estable |
| moneda | 0.000 | 🟢 estable |
| n_rubros | 0.000 | 🟢 estable |
| convocatoria | 0.000 | 🟢 estable |

## 2. ¿Cambió lo que predice el modelo?
Probabilidad media predicha en la ventana: **21.2%** (tasa base del entrenamiento: 20.5%). Nivel alto: 10.4% de las licitaciones (esperado ≈ 10%).

## 3. ¿Sigue acertando?
20752 predicciones guardadas; 8566 ya resueltas. Solo las publicadas hace ≥ 120 días son una evaluación definitiva (las que se resuelven antes están sesgadas hacia desiertas).

| Evaluación | n | Probabilidad media predicha | Tasa observada | ROC-AUC |
|---|---|---|---|---|
| Definitiva (≥ 120 días) | 0 | – | – | – |
| Provisional (sesgada) | 8566 | 22.2% | 23.5% | 0.632 |

## Reglas de reentrenamiento
Reentrenar si ocurre cualquiera de estas condiciones: alguna variable con PSI > 0.25; con ≥ 300 evaluaciones definitivas, diferencia entre lo predicho y lo observado > 5%; con ≥ 500 definitivas, ROC-AUC < 0.589 (el baseline tipo × rubro); o un modelo de más de 90 días.

*Fuente de los datos: Dirección ChileCompra.*
