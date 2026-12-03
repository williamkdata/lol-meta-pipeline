-- Les formules des effets des objets (JSON canonique, comme les sorts), une par
-- patch, objet et nom de formule.
--
-- Un nom pas retrouve garde son empreinte FNV-1a ({d02ea590}) : la collecte ne
-- retrouve que les noms cites par l'infobulle ou par les valeurs de l'objet.
-- Au 30/11/2026 : 4 494 formules sur 17 695 ; aucune n'est citee par une
-- infobulle (sinon son nom aurait ete retrouve).

SELECT
    CAST(SPLIT(patch, '.')[OFFSET(0)] AS INT64) * 100
    + CAST(SPLIT(patch, '.')[OFFSET(1)] AS INT64) AS patch_key,
    patch,
    item_id,
    calc_name,
    LOWER(calc_name) AS name_key,
    REGEXP_CONTAINS(calc_name, r'^\{[0-9a-f]{8}\}$') AS is_hashed_name,
    formula

FROM {{ source('lol_raw', 'item_formulas') }}
