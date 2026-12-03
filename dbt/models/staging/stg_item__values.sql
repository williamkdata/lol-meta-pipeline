-- Les valeurs des effets des objets (fichiers du jeu, mDataValues et l'ancienne
-- forme mEffectAmount -> Effect1Amount...), une par patch, objet et nom.
-- Seulement les valeurs par defaut (la Faille) : les valeurs des autres modes
-- (ARAM, Arena) sont ecartees des la collecte (30/11/2026).
--
-- Premier chargement verifie le 30/11/2026 : 23 patches, 97 403 lignes,
-- 0 doublon ; 2 282 valeurs sans nombre (value vide).

SELECT
    -- "16.4" -> 1604 : la meme cle que toutes les autres sources.
    CAST(SPLIT(patch, '.')[OFFSET(0)] AS INT64) * 100
    + CAST(SPLIT(patch, '.')[OFFSET(1)] AS INT64) AS patch_key,
    patch,
    item_id,
    value_name,
    -- Le nom en minuscules : les infobulles citent les nombres en minuscules
    -- (@ShieldSplit@ -> shieldsplit). C'est la cle de jointure avec elles.
    LOWER(value_name) AS name_key,
    value

FROM {{ source('lol_raw', 'item_data_values') }}
