-- Le texte de chaque effet des objets (03/12/2026, image 9) : son genre
-- (passive, active), son nom, le nom du nombre de son temps de recharge (vide
-- sans recharge) et sa phrase nettoyee, qui garde les @noms@ des nombres.
-- Une ligne par patch, objet et rang de l'effet dans l'infobulle.
--
-- Essai a blanc du 03/12 au 16.23 : 566 effets sur 405 objets.

SELECT
    CAST(SPLIT(patch, '.')[OFFSET(0)] AS INT64) * 100
    + CAST(SPLIT(patch, '.')[OFFSET(1)] AS INT64) AS patch_key,
    patch,
    item_id,
    effect_index,
    kind,
    effect_name,
    cooldown_name,
    text

FROM {{ source('lol_raw', 'item_effect_texts') }}
