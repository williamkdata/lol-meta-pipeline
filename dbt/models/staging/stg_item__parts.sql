-- Les morceaux des formules des objets, un par patch, objet, formule et
-- position dans l'arbre. Memes colonnes que les morceaux des sorts
-- (stg_kit__parts) : la collecte utilise la meme fonction.

SELECT
    CAST(SPLIT(patch, '.')[OFFSET(0)] AS INT64) * 100
    + CAST(SPLIT(patch, '.')[OFFSET(1)] AS INT64) AS patch_key,
    patch,
    item_id,
    calc_name,
    part_path,
    part_type,
    -- Codes decodes (projet3_explications.md, 9.7) : stat 0 = AP, 1 = armure,
    -- 2 = AD, 6 = RM, 12 = PV ; formule 0 = total, 2 = bonus.
    stat,
    stat_formula,
    coefficient,
    data_value,
    number,
    start_value,
    end_value,
    modified_calc

FROM {{ source('lol_raw', 'item_formula_parts') }}
