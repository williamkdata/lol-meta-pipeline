-- Declencheurs des effets d'objets (03/12/2026) : chaque effet d'un objet
-- termine doit avoir un declencheur connu de la seed item_triggers. Renvoie
-- les effets "inconnu", avec leur phrase : un nouvel objet, ou une nouvelle
-- facon d'ecrire de Riot. Il faut alors ajouter une mecanique a la seed (ou
-- un motif a une mecanique existante), puis une nouvelle image.
--
-- Mesure du 03/12 au 16.23 : 147 effets, 0 inconnu.
-- Severite warn : ne doit pas bloquer la collecte du jour.

{{ config(severity='warn') }}

SELECT
    patch_key,
    item_id,
    effect_index,
    effect_name,
    text
FROM {{ ref('int_item__effect_triggers') }}
WHERE is_completed_item
    AND trigger_code = 'inconnu'
