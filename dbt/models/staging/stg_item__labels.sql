-- Les etiquettes de Riot sur chaque objet (texte du jeu) : sa categorie
-- (Dueling, Anti-Armor...) et ses groupes uniques ("Unique: Fatality").
-- label_type : categorie, unique, semi_unique ou autre (un sous-titre qui
-- n'est ni l'un ni l'autre, garde pour le lire plus tard).
--
-- Premier chargement verifie le 30/11/2026 : 23 patches, 14 031 lignes,
-- 0 doublon.

SELECT
    CAST(SPLIT(patch, '.')[OFFSET(0)] AS INT64) * 100
    + CAST(SPLIT(patch, '.')[OFFSET(1)] AS INT64) AS patch_key,
    patch,
    item_id,
    label_type,
    label

FROM {{ source('lol_raw', 'item_labels') }}
