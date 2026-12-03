-- Les nombres de l'infobulle de boutique de chaque objet (texte du jeu,
-- generatedtip_item_<id>_tooltipshop, renvois entre doubles accolades suivis), chacun avec la
-- balise la plus proche qui l'entoure et les mots qui le suivent. name en
-- minuscules ; tag vide : le nombre n'est dans aucune balise.
--
-- Premier chargement verifie le 30/11/2026 : 23 patches, 107 438 lignes,
-- 0 doublon.

SELECT
    CAST(SPLIT(patch, '.')[OFFSET(0)] AS INT64) * 100
    + CAST(SPLIT(patch, '.')[OFFSET(1)] AS INT64) AS patch_key,
    patch,
    item_id,
    name,
    tag,
    following_text

FROM {{ source('lol_raw', 'item_tooltips') }}
