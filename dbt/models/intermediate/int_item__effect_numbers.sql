-- Chaque nombre de l'infobulle d'un objet, avec D'OU il vient (30/11/2026).
-- L'infobulle d'Eclipse cite @ShieldSplit@ : ce modele dit que ce nombre est
-- une formule de l'objet. C'est le pont entre le texte que lit le joueur et
-- les chiffres que le simulateur utilisera.
--
-- source, dans cet ordre (la premiere qui colle) :
--   valeur    : une valeur de l'objet (stg_item__values) ;
--   formule   : une formule de l'objet (stg_item__formulas) ;
--   stat      : une stat de l'objet (@FlatHPPoolMod@ = "+400 PV"), deja dans
--               stg_item_stats : pas un effet ;
--   generique : deux mots communs a tous les objets (itemactiveness, value =
--               le prix) : pas un effet ;
--   calcule   : f1, f2... : le jeu les calcule a l'affichage, par script ; ils
--               ne sont ecrits nulle part dans le fichier ;
--   introuvable : rien de tout ca. Le garde-fou
--               tests/assert_item_effect_numbers_are_found.sql les compte.
--
-- Mesure du 30/11/2026 au 16.23, objets termines : 356 nombres d'effet hors
-- stats, 10 introuvables (surtout les ...MeleeRangedSplit : une valeur pour le
-- corps-a-corps, une autre a distance).

WITH nombres AS (
    SELECT patch_key, patch, item_id, name, tag, following_text
    FROM {{ ref('stg_item__tooltips') }}
),

-- Les noms de stats, tous patches confondus, en minuscules comme l'infobulle.
noms_de_stats AS (
    SELECT DISTINCT LOWER(stat) AS name
    FROM {{ ref('stg_item_stats') }}
)

SELECT
    n.patch_key,
    n.patch,
    n.item_id,
    n.name,
    n.tag,
    n.following_text,
    CASE
        WHEN v.name_key IS NOT NULL THEN 'valeur'
        WHEN f.name_key IS NOT NULL THEN 'formule'
        WHEN s.name IS NOT NULL THEN 'stat'
        WHEN n.name IN ('itemactiveness', 'value') THEN 'generique'
        WHEN REGEXP_CONTAINS(n.name, r'^f\d+$') THEN 'calcule'
        ELSE 'introuvable'
    END AS source,
    -- Les objets termines (seed item_families) : ceux des builds, ceux que le
    -- garde-fou surveille.
    fam.item_id IS NOT NULL AS is_completed_item

FROM nombres AS n
LEFT JOIN {{ ref('stg_item__values') }} AS v
    ON v.patch_key = n.patch_key
    AND v.item_id = n.item_id
    AND v.name_key = n.name
LEFT JOIN {{ ref('stg_item__formulas') }} AS f
    ON f.patch_key = n.patch_key
    AND f.item_id = n.item_id
    AND f.name_key = n.name
LEFT JOIN noms_de_stats AS s
    ON s.name = n.name
LEFT JOIN {{ ref('item_families') }} AS fam
    ON fam.item_id = n.item_id
