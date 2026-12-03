-- Le declencheur de chaque effet d'objet (03/12/2026) : QUAND l'effet joue.
-- Le Kraken frappe "chaque 3e attaque" ; Liandry brule "quand un sort blesse" ;
-- Sterak protege "sous 30 % de PV". Le simulateur en a besoin pour savoir
-- quand compter un effet.
--
-- Regle : un actif est "actif" ; un passif prend la premiere mecanique de la
-- seed item_triggers (par trigger_order) dont le motif colle a sa phrase ;
-- aucune ne colle -> "inconnu". Garde-fou :
-- tests/assert_item_effect_triggers_are_known.sql.

WITH effets AS (
    SELECT patch_key, patch, item_id, effect_index, kind, effect_name, text
    FROM {{ ref('stg_item__effect_texts') }}
),

-- Toutes les mecaniques qui collent a chaque passif, puis la premiere.
candidats AS (
    SELECT
        e.patch_key,
        e.item_id,
        e.effect_index,
        t.trigger_code
    FROM effets AS e
    INNER JOIN {{ ref('item_triggers') }} AS t
        ON REGEXP_CONTAINS(e.text, t.pattern)
    WHERE e.kind = 'passive'
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY e.patch_key, e.item_id, e.effect_index
        ORDER BY t.trigger_order
    ) = 1
)

SELECT
    e.patch_key,
    e.patch,
    e.item_id,
    e.effect_index,
    e.kind,
    e.effect_name,
    CASE
        WHEN e.kind = 'active' THEN 'actif'
        ELSE COALESCE(c.trigger_code, 'inconnu')
    END AS trigger_code,
    e.text,
    fam.item_id IS NOT NULL AS is_completed_item

FROM effets AS e
LEFT JOIN candidats AS c
    ON c.patch_key = e.patch_key
    AND c.item_id = e.item_id
    AND c.effect_index = e.effect_index
LEFT JOIN {{ ref('item_families') }} AS fam
    ON fam.item_id = e.item_id
