-- Licitaciones de obras de construcción con su comuna: insumo del mapa de obras de la demo.
-- Obra = algún ítem de la categoría 7213 "Construcción de edificios en general / obras civiles"
--        o marcada como obra por la API (Obras = 2). Se excluye la mantención (categoría 7210).
-- situacion:
--   'adjudicada': resuelta y adjudicada (data/raw/detalle), con la(s) empresa(s) ganadora(s).
--   'publicada' : detalle al publicarse (data/raw/detalle_publicacion) y aún sin resultado en los datos;
--                 si sigue abierta se decide en Python con la fecha de cierre.
-- Ubicación (cod_comuna): la comuna del comprador no siempre es la de la obra (el MOP compra desde
-- Santiago obras en todo Chile). Si el nombre de la obra menciona exactamente una comuna, se usa esa,
-- salvo en las municipalidades, que construyen en su propia comuna (evita calles o villas con nombre
-- de comuna, p. ej. "calle La Unión" en Monte Patria). ubicacion_segun: 'nombre' o 'comprador'.
-- Fuente: Dirección ChileCompra. Comunas: Biblioteca del Congreso Nacional.
with obras_resueltas as (
    select distinct codigo from {{ ref('stg_detalle_items') }} where codigo_categoria like '7213%'
    union
    select codigo from {{ ref('stg_detalle') }} where marcada_obra
),

obras_publicadas as (
    select distinct codigo from {{ ref('stg_publicacion_items') }} where codigo_categoria like '7213%'
    union
    select codigo from {{ ref('stg_publicacion') }} where marcada_obra
),

ganadores as (
    select
        codigo,
        string_agg(distinct proveedor, ' · ' order by proveedor) as empresas_adjudicadas,
        sum(monto_adjudicado)                                     as monto_adjudicado
    from {{ ref('stg_detalle_items') }}
    where rut_proveedor is not null
    group by codigo
),

adjudicadas as (
    select
        d.codigo, d.nombre, d.organismo, d.region, d.comuna,
        'adjudicada'                                              as situacion,
        d.fecha_publicacion, d.fecha_cierre, d.fecha_adjudicacion,
        d.duracion_contrato_dias,
        case when d.moneda = 'CLP' then g.monto_adjudicado end    as monto_clp,
        g.empresas_adjudicadas
    from {{ ref('stg_detalle') }} d
    join obras_resueltas using (codigo)
    left join ganadores g using (codigo)
    where d.estado = 'adjudicada'
),

publicadas as (
    select
        p.codigo, p.nombre, p.organismo, p.region, p.comuna,
        'publicada'                                               as situacion,
        p.fecha_publicacion, p.fecha_cierre, null::timestamp      as fecha_adjudicacion,
        p.duracion_contrato_dias,
        case when p.moneda = 'CLP' and p.monto_visible then p.monto_estimado end as monto_clp,
        null::varchar                                             as empresas_adjudicadas
    from {{ ref('stg_publicacion') }} p
    join obras_publicadas using (codigo)
    where p.codigo not in (select codigo from {{ ref('stg_detalle') }})  -- ya resuelta: cuenta su resultado
),

obras as (
    select * from adjudicadas
    union all
    select * from publicadas
),

{% set normalizar %}trim(regexp_replace(lower(strip_accents(coalesce({}, ''))), '[^a-z0-9]+', ' ', 'g')){% endset %}

-- comunas mencionadas en el nombre (palabras completas); si una mención contiene a otra
-- ("san pedro de la paz" contiene "san pedro"), se queda la más larga
menciones as (
    select o.codigo, c.clave, c.cod_comuna
    from obras o
    join {{ ref('comunas') }} c
      on ' ' || {{ normalizar.format('o.nombre') }} || ' ' like '% ' || c.clave || ' %'
),

menciones_largas as (
    select * from menciones a
    where not exists (
        select 1 from menciones b
        where b.codigo = a.codigo and b.clave <> a.clave and b.clave like '%' || a.clave || '%'
    )
),

comuna_en_nombre as (
    select codigo, min(cod_comuna) as cod_comuna
    from menciones_largas
    group by codigo
    having count(distinct cod_comuna) = 1
),

ubicadas as (
    select
        o.*,
        c.cod_comuna                                              as cod_comuna_comprador,
        n.cod_comuna                                              as cod_comuna_nombre,
        coalesce(o.organismo, '') ilike '%municipalidad%'          as es_municipalidad
    from obras o
    left join {{ ref('comunas') }} c on c.clave = {{ normalizar.format('o.comuna') }}
    left join comuna_en_nombre n using (codigo)
)

select
    * exclude (cod_comuna_nombre, es_municipalidad),
    case when cod_comuna_nombre is not null and not (es_municipalidad and cod_comuna_comprador is not null)
         then cod_comuna_nombre else cod_comuna_comprador end  as cod_comuna,
    case when cod_comuna_nombre is not null and not (es_municipalidad and cod_comuna_comprador is not null)
              and cod_comuna_nombre is distinct from cod_comuna_comprador then 'nombre'
         when cod_comuna_comprador is not null then 'comprador' end as ubicacion_segun
from ubicadas
