# Monitoreo del modelo de licitaciones desiertas

Generado: 2026-12-26T18:21:55 · Modelo: 2026-10-24 (63 días)

**No es necesario reentrenar.**

## 1. ¿Cambiaron los datos?
Licitaciones publicadas en los últimos 28 días (2026-11-27 → 2026-12-24, n = 6848) frente a la cohorte de entrenamiento (n = 38404). PSI: < 0.1 estable, 0.1–0.25 vigilar, > 0.25 alerta.

| Variable | PSI | Estado |
|---|---|---|
| dia_semana_publicacion | 0.051 | 🟢 estable |
| rubro_principal | 0.039 | 🟢 estable |
| tipo | 0.026 | 🟢 estable |
| log_monto | 0.022 | 🟢 estable |
| region | 0.014 | 🟢 estable |
| n_items | 0.013 | 🟢 estable |
| hora_publicacion | 0.011 | 🟢 estable |
| convocatoria | 0.001 | 🟢 estable |
| moneda | 0.001 | 🟢 estable |
| n_rubros | 0.000 | 🟢 estable |
| monto_desconocido | 0.000 | 🟢 estable |

## 2. ¿Cambió lo que predice el modelo?
Probabilidad media predicha en la ventana: **21.3%** (tasa base del entrenamiento: 20.5%). Nivel alto: 10.6% de las licitaciones (esperado ≈ 10%).

## 3. ¿Sigue acertando?
25272 predicciones guardadas; 12876 ya resueltas. Solo las publicadas hace ≥ 120 días son una evaluación definitiva (las que se resuelven antes están sesgadas hacia desiertas).

| Evaluación | n | Probabilidad media predicha | Tasa observada | ROC-AUC |
|---|---|---|---|---|
| Definitiva (≥ 120 días) | 0 | – | – | – |
| Provisional (sesgada) | 12876 | 21.9% | 22.5% | 0.633 |

## Reglas de reentrenamiento
Reentrenar si ocurre cualquiera de estas condiciones: alguna variable con PSI > 0.25; con ≥ 300 evaluaciones definitivas, diferencia entre lo predicho y lo observado > 5%; con ≥ 500 definitivas, ROC-AUC < 0.589 (el baseline tipo × rubro); o un modelo de más de 90 días.

*Fuente de los datos: Dirección ChileCompra.*
