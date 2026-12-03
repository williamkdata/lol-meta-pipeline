-- Effets des objets (30/11/2026) : les nombres d'effet de l'infobulle des
-- objets termines doivent presque tous se retrouver dans le fichier du jeu,
-- comme valeur ou comme formule. Renvoie les patches ou plus de
-- item_effect_max_missing_rate (5 %) sont introuvables, avec leurs noms.
--
-- Mesure du 30/11/2026 : 2,3 % au 16.23 (8 sur 354 : surtout les
-- ...MeleeRangedSplit). Une hausse veut dire que Riot a change la facon
-- d'ecrire les effets : le simulateur perdrait des effets sans bruit.
--
-- Les stats, les mots generiques et les nombres calcules par le jeu (f1...)
-- ne comptent pas : ce ne sont pas des effets ecrits dans le fichier.
-- Severite warn : ne doit pas bloquer la collecte du jour.

{{ config(severity='warn') }}

SELECT
    patch_key,
    COUNTIF(source = 'introuvable') AS missing_numbers,
    COUNT(*) AS effect_numbers,
    ROUND(COUNTIF(source = 'introuvable') / COUNT(*), 3) AS missing_rate,
    STRING_AGG(
        DISTINCT IF(source = 'introuvable', name, NULL) ORDER BY IF(source = 'introuvable', name, NULL)
        LIMIT 20
    ) AS missing_names
FROM {{ ref('int_item__effect_numbers') }}
WHERE is_completed_item
    AND source IN ('valeur', 'formule', 'introuvable')
GROUP BY patch_key
HAVING COUNTIF(source = 'introuvable') / COUNT(*) > {{ var('item_effect_max_missing_rate') }}
