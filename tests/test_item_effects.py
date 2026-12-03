"""Les effets des objets (30/11/2026) : les nombres de leurs effets, lus dans le
fichier des objets du jeu (CommunityDragon, items.cdtb.bin.json)."""

import json

from item_effects import (
    flatten_item_data_values,
    flatten_item_formulas,
    item_effect_texts,
    item_tooltip_rows,
)

# Eclipse au 16.23 (vraies valeurs, reduites) : une valeur propre a l'ARAM
# dans DataValuesModeOverride, qui ne doit pas etre lue.
ECLIPSE = {
    "itemID": 6692,
    "mDataValues": [
        {"mName": "WindowDuration", "mValue": 2.0, "__type": "ItemDataValue"},
        {"mName": "Cooldown", "mValue": 6.0, "__type": "ItemDataValue"},
        {"mName": "MeleeBaseShield", "mValue": 150.0, "__type": "ItemDataValue"},
    ],
    "DataValuesModeOverride": {
        "ARAM": {
            "DataValues": [
                {
                    "mName": "MeleeShieldADRatio",
                    "mValue": 0.5,
                    "__type": "ItemDataValue",
                }
            ],
            "__type": "ItemDataValues",
        }
    },
    "__type": "ItemData",
}


def valeurs(fichier):
    """{(objet, nom): valeur} des lignes lues."""
    return {
        (ligne["item_id"], ligne["value_name"]): ligne["value"]
        for ligne in flatten_item_data_values("16.23", fichier)
    }


def test_les_valeurs_d_un_objet_sont_lues():
    lignes = flatten_item_data_values("16.23", {"Items/6692": ECLIPSE})

    assert lignes == [
        {
            "patch": "16.23",
            "item_id": 6692,
            "value_name": "WindowDuration",
            "value": 2.0,
        },
        {"patch": "16.23", "item_id": 6692, "value_name": "Cooldown", "value": 6.0},
        {
            "patch": "16.23",
            "item_id": 6692,
            "value_name": "MeleeBaseShield",
            "value": 150.0,
        },
    ]


def test_les_valeurs_des_autres_modes_ne_sont_pas_lues():
    # Le bouclier d'Eclipse n'a pas le meme ratio en ARAM : seule la Faille
    # compte (29 objets termines ont de telles valeurs au 16.23).
    assert (6692, "MeleeShieldADRatio") not in valeurs({"Items/6692": ECLIPSE})


def test_une_valeur_sans_nombre_reste_vide():
    # 98 valeurs sans mValue au 16.23 (le jeu omet sans doute la valeur par
    # defaut) : ni zero invente, ni nom perdu.
    objet = {"mDataValues": [{"mName": "Haste", "__type": "ItemDataValue"}]}

    assert valeurs({"Items/3142": objet}) == {(3142, "Haste"): None}


def test_une_valeur_repetee_ne_compte_qu_une_fois():
    # Wit's End (3142) au 16.23 : Cooldown ecrit deux fois, meme valeur.
    cooldown = {"mName": "Cooldown", "mValue": 45.0, "__type": "ItemDataValue"}
    objet = {"mDataValues": [cooldown, dict(cooldown)]}

    assert len(flatten_item_data_values("16.23", {"Items/3142": objet})) == 1


def test_les_nombres_a_l_ancienne_prennent_le_nom_de_l_infobulle():
    # mEffectAmount : une liste ; l'infobulle appelle le n-ieme @Effect<n>Amount@.
    objet = {"mEffectAmount": [180.0, 0.25]}

    assert valeurs({"Items/772043": objet}) == {
        (772043, "Effect1Amount"): 180.0,
        (772043, "Effect2Amount"): 0.25,
    }


def test_seules_les_entrees_items_numero_sont_des_objets():
    fichier = {
        "Items/6692": ECLIPSE,
        "Items/ItemGroups/Default": {"mDataValues": ECLIPSE["mDataValues"]},
        "{b969c22e}": {"mDataValues": ECLIPSE["mDataValues"]},
        "Items/1234": "pas un objet",
    }

    assert {objet for objet, _ in valeurs(fichier)} == {6692}


def test_un_objet_sans_valeur_ne_donne_rien():
    assert flatten_item_data_values("16.23", {"Items/1001": {"price": 300}}) == []


# --- flatten_item_formulas : les formules des effets ---------------------------
#
# Vraies formules du 16.23 (reduites). Le bouclier d'Eclipse s'appelle
# {d02ea590} dans le fichier : l'empreinte FNV-1a de "shieldsplit", le nom que
# lui donne l'infobulle (@ShieldSplit@). {51df2a01} = "rangedshieldmult", une
# valeur en clair de l'objet.
BOUCLIER_ECLIPSE = {
    "mFormulaParts": [
        {"mDataValue": "MeleeBaseShield", "__type": "NamedDataValueCalculationPart"},
    ],
    "mRangedMultiplier": {
        "mDataValue": "{51df2a01}",
        "__type": "NamedDataValueCalculationPart",
    },
    "__type": "{e9a3c91d}",
}
ECLIPSE_AVEC_FORMULES = {
    "mDataValues": [
        {"mName": "MeleeBaseShield", "mValue": 150.0},
        {"mName": "RangedShieldMult", "mValue": 0.5},
    ],
    "mItemCalculations": {"{d02ea590}": BOUCLIER_ECLIPSE},
}
TEXTES_ECLIPSE = {
    "generatedtip_item_6692_tooltipshop": (
        "<mainText>grants you a <shield>@ShieldSplit@ Shield</shield></mainText>"
    ),
}
# Kraken Slayer : 150 au niveau 1, +5 par niveau a partir du 9.
DEGATS_KRAKEN = {
    "mFormulaParts": [
        {
            "mLevel1Value": 150.0,
            "mBreakpoints": [
                {"mLevel": 9, "mBonusPerLevelAtAndAfter": 5.0, "__type": "Breakpoint"}
            ],
            "__type": "ByCharLevelBreakpointsCalculationPart",
        }
    ],
    "__type": "{e9a3c91d}",
}


def formules_et_morceaux(fichier, textes=None):
    return flatten_item_formulas("16.23", fichier, textes)


def test_une_formule_est_gardee_entiere_en_texte():
    # Comme les kits : le texte canonique (cles triees) garde TOUT, meme les
    # details qu'aucune colonne ne lit (les paliers du Kraken).
    lignes = formules_et_morceaux(
        {"Items/6672": {"mItemCalculations": {"DamageAmount": DEGATS_KRAKEN}}}
    )

    assert lignes["formulas"] == [
        {
            "patch": "16.23",
            "item_id": 6672,
            "calc_name": "DamageAmount",
            "formula": json.dumps(DEGATS_KRAKEN, sort_keys=True),
        }
    ]


def test_chaque_morceau_est_une_ligne_meme_d_un_type_nouveau():
    lignes = formules_et_morceaux(
        {"Items/6672": {"mItemCalculations": {"DamageAmount": DEGATS_KRAKEN}}}
    )

    morceaux = {(m["part_path"], m["part_type"]) for m in lignes["parts"]}
    assert ("mFormulaParts.0", "ByCharLevelBreakpointsCalculationPart") in morceaux
    assert ("mFormulaParts.0.mBreakpoints.0", "Breakpoint") in morceaux
    assert all(m["item_id"] == 6672 for m in lignes["parts"])
    assert all(m["calc_name"] == "DamageAmount" for m in lignes["parts"])


def test_un_nom_de_formule_code_est_retrouve_par_l_infobulle():
    lignes = formules_et_morceaux({"Items/6692": ECLIPSE_AVEC_FORMULES}, TEXTES_ECLIPSE)

    # Les noms de l'infobulle sont en minuscules (tooltip_number_tags).
    assert [f["calc_name"] for f in lignes["formulas"]] == ["shieldsplit"]
    assert {m["calc_name"] for m in lignes["parts"]} == {"shieldsplit"}


def test_une_valeur_codee_est_retrouvee_avec_son_nom_en_clair():
    # Le multiplicateur a distance du bouclier : la valeur RangedShieldMult,
    # avec ses majuscules (le nom vient des valeurs de l'objet).
    lignes = formules_et_morceaux({"Items/6692": ECLIPSE_AVEC_FORMULES}, TEXTES_ECLIPSE)

    valeurs = {m["part_path"]: m["data_value"] for m in lignes["parts"]}
    assert valeurs["mRangedMultiplier"] == "RangedShieldMult"
    assert valeurs["mFormulaParts.0"] == "MeleeBaseShield"


def test_sans_le_texte_du_jeu_le_nom_de_formule_reste_code():
    lignes = formules_et_morceaux({"Items/6692": ECLIPSE_AVEC_FORMULES})

    assert [f["calc_name"] for f in lignes["formulas"]] == ["{d02ea590}"]


def test_un_code_inconnu_reste_tel_quel_partout():
    # {792cf56b} : un calcul interne qu'aucune infobulle ne cite (sur beaucoup
    # d'objets au 16.23). Garde tel quel, ET la formule qui le cite aussi :
    # le lien entre les deux tient.
    objet = {
        "mItemCalculations": {
            "{792cf56b}": {"mFormulaParts": [], "__type": "GameCalculation"},
            "Total": {
                "mFormulaParts": [
                    {
                        "mModifiedGameCalculation": "{792cf56b}",
                        "__type": "GameCalculationModified",
                    }
                ],
                "__type": "GameCalculation",
            },
        }
    }

    lignes = formules_et_morceaux({"Items/3179": objet}, {})

    assert {f["calc_name"] for f in lignes["formulas"]} == {"{792cf56b}", "Total"}
    cite = [m["modified_calc"] for m in lignes["parts"] if m["modified_calc"]]
    assert cite == ["{792cf56b}"]


def test_une_formule_citee_par_un_code_retrouve_suit_le_meme_nom():
    # Le meme annuaire pour tous les champs : la formule et sa citation
    # portent le meme nom retrouve.
    objet = {
        **ECLIPSE_AVEC_FORMULES,
        "mItemCalculations": {
            "{d02ea590}": BOUCLIER_ECLIPSE,
            "Total": {
                "mFormulaParts": [
                    {
                        "mModifiedGameCalculation": "{d02ea590}",
                        "__type": "GameCalculationModified",
                    }
                ],
                "__type": "GameCalculation",
            },
        },
    }

    lignes = formules_et_morceaux({"Items/6692": objet}, TEXTES_ECLIPSE)

    cite = [m["modified_calc"] for m in lignes["parts"] if m["modified_calc"]]
    assert cite == ["shieldsplit"]


def test_seuls_les_objets_avec_des_formules_comptent():
    fichier = {
        "Items/1001": {"price": 300},
        "Items/ItemGroups/Default": {"mItemCalculations": {"X": DEGATS_KRAKEN}},
        "Items/6672": {"mItemCalculations": {"DamageAmount": DEGATS_KRAKEN}},
    }

    lignes = formules_et_morceaux(fichier)

    assert {f["item_id"] for f in lignes["formulas"]} == {6672}


def test_a_nom_egal_celui_des_valeurs_garde_ses_majuscules():
    # L'infobulle cite aussi la valeur (en minuscules apres lecture) : le nom
    # des valeurs de l'objet passe devant (sabotage du 30/11 : l'ordre inverse
    # de l'annuaire passait).
    textes = {
        "generatedtip_item_6692_tooltipshop": (
            "<shield>@ShieldSplit@</shield> (@RangedShieldMult*100@% a distance)"
        ),
    }

    lignes = formules_et_morceaux({"Items/6692": ECLIPSE_AVEC_FORMULES}, textes)

    valeurs = {m["part_path"]: m["data_value"] for m in lignes["parts"]}
    assert valeurs["mRangedMultiplier"] == "RangedShieldMult"


def test_une_infobulle_faite_de_renvois_est_depliee():
    # Comme les sorts (Gnar Q) : le nom n'est que dans le texte nomme
    # (sabotage du 30/11 : sans depliage, rien ne le voyait).
    textes = {
        "generatedtip_item_6692_tooltipshop": "{{Item_6692_Effet}}",
        "item_6692_effet": "<shield>@ShieldSplit@ Shield</shield>",
    }

    lignes = formules_et_morceaux({"Items/6692": ECLIPSE_AVEC_FORMULES}, textes)

    assert [f["calc_name"] for f in lignes["formulas"]] == ["shieldsplit"]


# --- item_tooltip_rows : les infobulles des objets ------------------------------
#
# Texte du jeu 16.23 (reduit). La categorie de Riot est aussi sous la cle
# ..._brief (identique au sous-titre de gauche pour 105 objets sur 105) ; le
# groupe unique est dans le sous-titre de droite.
INFOBULLE_COUPERET = (
    "<titleLeft>Black Cleaver</titleLeft>"
    "<subtitleLeft>{{ Item_BriefIcon_@ItemActiveness@ }}Anti-Armor</subtitleLeft>"
    "<subtitleRight>Unique: Fatality</subtitleRight>"
    "<mainText><attention>@FlatPhysicalDamageMod@</attention> Attack Damage<br>"
    "<passive>Carve</passive><br>{{Item_3071_Carve}}</mainText>"
)
TEXTES_COUPERET = {
    "generatedtip_item_3071_tooltipshop": INFOBULLE_COUPERET,
    "generatedtip_item_3071_brief": "Anti-Armor",
    "item_3071_carve": (
        "reduces the target's <scaleArmor>Armor by @ShredPerStack*100@%"
        "</scaleArmor> for @DebuffDuration@ seconds."
    ),
}
COUPERET = {"Items/3071": {"price": 3000}}


def test_chaque_nombre_de_l_infobulle_depliee_est_une_ligne():
    lignes = item_tooltip_rows("16.23", COUPERET, TEXTES_COUPERET)["tooltips"]

    assert {(ligne["name"], ligne["tag"]) for ligne in lignes} >= {
        ("shredperstack", "scaleArmor"),  # dans le texte nomme par le renvoi
        ("debuffduration", "mainText"),
        ("flatphysicaldamagemod", "attention"),  # une stat : gardee (brut)
    }
    ombre = next(ligne for ligne in lignes if ligne["name"] == "shredperstack")
    assert ombre["following_text"] == "% for"
    assert all(ligne["patch"] == "16.23" for ligne in lignes)
    assert all(ligne["item_id"] == 3071 for ligne in lignes)
    # Le sort nomme (nombres qualifies) n'est pas une colonne.
    assert all("spell" not in ligne for ligne in lignes)


def etiquettes(textes, fichier=COUPERET):
    return {
        (ligne["item_id"], ligne["label_type"], ligne["label"])
        for ligne in item_tooltip_rows("16.23", fichier, textes)["labels"]
    }


def test_chaque_effet_de_l_infobulle_depliee_est_une_ligne():
    # La phrase du passif est dans un texte nomme : elle n'apparait qu'une
    # fois l'infobulle depliee.
    assert item_tooltip_rows("16.23", COUPERET, TEXTES_COUPERET)["texts"] == [
        {
            "patch": "16.23",
            "item_id": 3071,
            "effect_index": 1,
            "kind": "passive",
            "effect_name": "Carve",
            "cooldown_name": None,
            "text": (
                "reduces the target's Armor by @ShredPerStack*100@% for"
                " @DebuffDuration@ seconds."
            ),
        }
    ]


def test_la_categorie_de_riot_et_le_groupe_unique():
    assert etiquettes(TEXTES_COUPERET) == {
        (3071, "categorie", "Anti-Armor"),
        (3071, "unique", "Fatality"),
    }


def avec_sous_titre_droit(texte):
    infobulle = INFOBULLE_COUPERET.replace("Unique: Fatality", texte)
    return {**TEXTES_COUPERET, "generatedtip_item_3071_tooltipshop": infobulle}


def test_deux_groupes_uniques():
    # Au 16.23, un objet est dans deux groupes : "Unique: Blight, Fatality".
    assert etiquettes(avec_sous_titre_droit("Unique: Blight, Fatality")) >= {
        (3071, "unique", "Blight"),
        (3071, "unique", "Fatality"),
    }


def test_un_groupe_semi_unique():
    # 3 objets au 16.23 : "Semi-Unique: Manaflow" (cumul en partie permis).
    assert (3071, "semi_unique", "Manaflow") in etiquettes(
        avec_sous_titre_droit("Semi-Unique: Manaflow")
    )


def test_un_sous_titre_jamais_vu_est_garde_tel_quel():
    # Pas perdu en silence : il apparaitra, et on apprendra sa forme.
    assert (3071, "autre", "Limited to 2") in etiquettes(
        avec_sous_titre_droit("Limited to 2")
    )


def test_un_sous_titre_vide_ne_donne_pas_de_groupe():
    # 73 objets termines sur 105 au 16.23.
    assert etiquettes(avec_sous_titre_droit("")) == {(3071, "categorie", "Anti-Armor")}


def test_sans_texte_du_jeu_ou_sans_infobulle_rien():
    rien = {"tooltips": [], "labels": [], "texts": []}
    assert item_tooltip_rows("16.23", COUPERET, None) == rien
    assert item_tooltip_rows("16.23", {"Items/1001": {}}, TEXTES_COUPERET) == rien


def test_seules_les_entrees_items_numero_sont_lues():
    fichier = {**COUPERET, "Items/ItemGroups/Default": {}, "{24adb712}": {}}

    assert {objet for objet, _, _ in etiquettes(TEXTES_COUPERET, fichier)} == {3071}


def test_le_premier_sous_titre_droit_seulement():
    # Une infobulle depliee peut en contenir deux (un texte nomme qui a le
    # sien) : le motif s'arrete a la premiere fermeture (sabotage du 30/11 :
    # un motif gourmand collait les deux).
    textes = avec_sous_titre_droit(
        "Unique: Fatality</subtitleRight><br><subtitleRight>Autre chose"
    )

    assert {e for e in etiquettes(textes) if e[1] == "unique"} == {
        (3071, "unique", "Fatality")
    }


# --- load_item_effects_season : le chargement, table par table -----------------

from fakes import BigQueryParTable, FakeBigQuery, FakeHttp, FakeResponse  # noqa: E402
from item_effects import (  # noqa: E402
    ITEM_EFFECT_SCHEMAS,
    ITEM_EFFECT_TABLES,
    load_item_effects_season,
)
from item_stats import item_stats_url  # noqa: E402
from kits import game_texts_url  # noqa: E402

FICHIER_16_23 = {"Items/6692": ECLIPSE_AVEC_FORMULES, **COUPERET}
TEXTES_16_23 = {**TEXTES_ECLIPSE, **TEXTES_COUPERET}


def serveur(fichier=FICHIER_16_23, textes=TEXTES_16_23):
    """Les deux fichiers du 16.23 ; tout le reste repond 404."""
    http = FakeHttp()
    http.reponse = FakeResponse(status_code=404)
    if fichier is not None:
        http.reponses[item_stats_url("16.23")] = FakeResponse(fichier)
    if textes is not None:
        http.reponses[game_texts_url("16.23")] = FakeResponse({"entries": textes})
    return http


def deja_en_base(*tables):
    """Le 16.23 deja charge dans ces tables (cles de ITEM_EFFECT_TABLES)."""
    return BigQueryParTable({ITEM_EFFECT_TABLES[t]: ["16.23"] for t in tables})


def test_tout_manque_les_six_tables_sont_chargees_un_telechargement_chacun():
    http = serveur()
    client = deja_en_base()

    [bilan] = load_item_effects_season(["16.23.1"], http, client)

    assert [destination for _, destination, _ in client.appels] == [
        ITEM_EFFECT_TABLES[t]
        for t in ("values", "formulas", "parts", "tooltips", "labels", "texts")
    ]
    assert [url for url, _ in http.appels] == [
        item_stats_url("16.23"),
        game_texts_url("16.23"),
    ]
    assert bilan["patch"] == "16.23"
    assert bilan["formulas"] == 1  # le bouclier d'Eclipse
    assert bilan["labels"] == 2  # Couperet : Anti-Armor, Fatality
    # Le nom code du bouclier est retrouve grace au texte du jeu.
    formules = next(
        rows for rows, dest, _ in client.appels if dest.endswith("formulas")
    )
    assert [f["calc_name"] for f in formules] == ["shieldsplit"]


def test_une_table_ajoutee_plus_tard_remplit_ses_seuls_patches():
    client = deja_en_base("values", "formulas", "parts", "labels", "texts")

    bilans = load_item_effects_season(["16.23.1"], serveur(), client)

    [(rows, destination, config)] = client.appels
    assert destination == ITEM_EFFECT_TABLES["tooltips"]
    assert config.schema == ITEM_EFFECT_SCHEMAS["tooltips"]
    assert bilans == [{"patch": "16.23", "tooltips": len(rows)}]


def test_le_texte_des_effets_ajoute_apres_les_autres_tables():
    # Le cas du premier run avec l'image 9 : les cinq tables ont deja la
    # saison, seule la nouvelle se remplit, avec le texte du jeu.
    http = serveur()
    client = deja_en_base("values", "formulas", "parts", "tooltips", "labels")

    bilans = load_item_effects_season(["16.23.1"], http, client)

    [(rows, destination, config)] = client.appels
    assert destination == "lol-meta-pipeline.lol_raw.item_effect_texts"
    assert config.schema == ITEM_EFFECT_SCHEMAS["texts"]
    assert game_texts_url("16.23") in [url for url, _ in http.appels]
    assert [(r["item_id"], r["effect_name"]) for r in rows] == [(3071, "Carve")]
    assert bilans == [{"patch": "16.23", "texts": 1}]


def test_seules_les_valeurs_manquent_le_texte_du_jeu_n_est_pas_telecharge():
    # 32 Mo epargnes : les valeurs n'en ont pas besoin.
    http = serveur()
    client = deja_en_base("formulas", "parts", "tooltips", "labels", "texts")

    load_item_effects_season(["16.23.1"], http, client)

    assert [url for url, _ in http.appels] == [item_stats_url("16.23")]
    assert [dest for _, dest, _ in client.appels] == [ITEM_EFFECT_TABLES["values"]]


def test_rien_a_charger_rien_a_telecharger():
    http = serveur()
    client = deja_en_base(*ITEM_EFFECT_TABLES)

    assert load_item_effects_season(["16.23.1"], http, client) == []
    assert http.appels == []


def test_un_patch_pas_encore_publie_ne_charge_rien():
    http = serveur(fichier=None, textes=None)
    client = FakeBigQuery(table_absente=True)

    load_item_effects_season(["16.23.1"], http, client)

    assert client.appels == []
    # Le texte du jeu (32 Mo) n'est pas demande pour rien.
    assert [url for url, _ in http.appels] == [item_stats_url("16.23")]


def test_sans_le_texte_du_jeu_rien_n_est_charge_pour_le_patch():
    # Sinon les formules partiraient avec leurs noms codes, et le patch ne
    # serait jamais recharge (sa table ne "manquerait" plus). Repris demain.
    client = FakeBigQuery(table_absente=True)

    [bilan] = load_item_effects_season(["16.23.1"], serveur(textes=None), client)

    assert client.appels == []
    assert bilan == {"patch": "16.23", "texte_du_jeu": "absent"}


def test_chaque_colonne_fabriquee_est_dans_le_schema_de_sa_table():
    # Une colonne inconnue serait refusee par BigQuery au premier chargement.
    client = FakeBigQuery(table_absente=True)

    load_item_effects_season(["16.23.1"], serveur(), client)

    assert len(client.appels) == 6
    for rows, destination, config in client.appels:
        colonnes = {champ.name for champ in config.schema}
        for ligne in rows:
            assert set(ligne) <= colonnes, (destination, set(ligne) - colonnes)


def test_chaque_table_a_son_schema():
    assert set(ITEM_EFFECT_TABLES) == set(ITEM_EFFECT_SCHEMAS)


def test_seules_les_formules_manquent_le_texte_du_jeu_est_telecharge():
    # Les noms codes ne se retrouvent qu'avec l'infobulle (sabotage du 30/11 :
    # oublier que les formules ont besoin du texte passait).
    http = serveur()
    client = deja_en_base("values", "tooltips", "labels")

    load_item_effects_season(["16.23.1"], http, client)

    assert game_texts_url("16.23") in [url for url, _ in http.appels]
    formules = next(
        rows for rows, dest, _ in client.appels if dest.endswith("formulas")
    )
    assert [f["calc_name"] for f in formules] == ["shieldsplit"]


# --- Le texte de chaque effet (01/12/2026) : vraies infobulles du 16.23 ---

KRAKEN = (
    "<mainText><stats><attention>%i:scaleAD% @FlatPhysicalDamageMod@</attention>"
    " Attack Damage</stats><section><passive>Bring It Down</passive><br>Every third"
    " Attack deals <physicalDamage>@DamageAmount@ bonus physical damage"
    "</physicalDamage>"
    " %i:OnHit% <OnHit>On-Hit</OnHit>.</section><section></section></mainText>"
)


def test_un_effet_passif_son_nom_et_sa_phrase_nettoyee():
    assert item_effect_texts(KRAKEN) == [
        {
            "effect_index": 1,
            "kind": "passive",
            "effect_name": "Bring It Down",
            "cooldown_name": None,
            # Balises et icones retirees ; les @noms@ des nombres restent.
            "text": (
                "Every third Attack deals @DamageAmount@ bonus physical damage On-Hit."
            ),
        }
    ]


def test_deux_effets_dans_la_meme_section_et_le_temps_de_recharge():
    archange = (
        "<section><passive>Awe</passive><br>Gain Ability Power equal to"
        " <scaleMana>@APFromMana*100@% bonus Mana.</scaleMana><br><br>"
        "<passive>Manaflow</passive> %i:cooldown% (@ManaChargeAmmoCD@s, max"
        " @ManaChargeMaxAmmo@ charges)<br>Landing Abilities grants"
        " <scaleMana>@ManaPerCharge@ max Mana</scaleMana>.<br>Transforms into"
        " <rarityLegendary>Seraph's Embrace</rarityLegendary>.</section>"
    )
    effets = item_effect_texts(archange)
    assert [(e["effect_index"], e["effect_name"]) for e in effets] == [
        (1, "Awe"),
        (2, "Manaflow"),
    ]
    assert (
        effets[0]["text"] == "Gain Ability Power equal to @APFromMana*100@% bonus Mana."
    )
    # Le premier nom cite dans l'en-tete, en minuscules (comme les nombres).
    assert effets[1]["cooldown_name"] == "manachargeammocd"
    # Le <br> au milieu de la phrase devient une espace.
    assert effets[1]["text"] == (
        "Landing Abilities grants @ManaPerCharge@ max Mana."
        " Transforms into Seraph's Embrace."
    )


def test_un_nom_d_effet_cite_dans_une_phrase_n_ouvre_pas_un_effet():
    # Death's Dance : "cleanse <passive>Ignore Pain's</passive> remaining..."
    danse = (
        "<section><passive>Ignore Pain</passive><br>"
        "{{ Item_Range_Mod_@ChampRange@_Dynamic }} of damage taken is dealt to you"
        " instead.<br><br><passive>Defy</passive><br>When a champion dies, cleanse"
        " <passive>Ignore Pain's</passive> remaining damage.</section>"
    )
    effets = item_effect_texts(danse)
    assert [e["effect_name"] for e in effets] == ["Ignore Pain", "Defy"]
    assert effets[0]["text"].startswith(
        "{{ Item_Range_Mod_@ChampRange@_Dynamic }} of damage"
    )
    assert (
        effets[1]["text"]
        == "When a champion dies, cleanse Ignore Pain's remaining damage."
    )


def test_un_actif_et_un_passif_dans_deux_sections():
    # Stridebreaker : passif dans une section, actif (icone) dans la suivante.
    briseur = (
        "<section><passive>Cleave</passive><br>Attacks deal damage.</section>"
        "<section>%i:activeEffect% <active>Breaking Shockwave</active> %i:cooldown%"
        " (@Cooldown@s)<br>Deal damage.<br>Gain Move Speed.</section>"
        "<section><flavorText>Un vieux marteau.</flavorText></section>"
    )
    # La phrase s'arrete a la fin de sa section : le texte d'ambiance n'y entre pas.
    assert item_effect_texts(briseur) == [
        {
            "effect_index": 1,
            "kind": "passive",
            "effect_name": "Cleave",
            "cooldown_name": None,
            "text": "Attacks deal damage.",
        },
        {
            "effect_index": 2,
            "kind": "active",
            "effect_name": "Breaking Shockwave",
            "cooldown_name": "cooldown",
            "text": "Deal damage. Gain Move Speed.",
        },
    ]


def test_un_en_tete_sans_phrase_se_fond_dans_l_effet_suivant():
    # Hextech Gunblade : "ACTIVE" (avec le temps de recharge) puis le vrai nom.
    pistolame = (
        "<section>%i:activeEffect% <active>ACTIVE</active> %i:cooldown%"
        " (@Cooldown@s)<br>"
        "<active>Lightning Bolt</active><br>Shocks the target enemy champion.</section>"
    )
    assert item_effect_texts(pistolame) == [
        {
            "effect_index": 1,
            "kind": "active",
            "effect_name": "Lightning Bolt",
            "cooldown_name": "cooldown",
            "text": "Shocks the target enemy champion.",
        }
    ]


def test_un_objet_sans_effet_ou_sans_infobulle():
    # Infinity Edge : des stats, aucun passif.
    lame = (
        "<section><attention>@FlatCritChanceMod*100@%</attention> Crit</section>"
        "<section></section>"
    )
    assert item_effect_texts(lame) == []
    assert item_effect_texts("") == []


def test_un_nom_d_effet_cite_puis_un_saut_de_ligne_n_ouvre_pas_un_effet():
    # Horizon Focus : "... Revealed by <passive>Hypershot</passive>.<br><br>" :
    # un point entre le nom et le saut de ligne, donc pas un en-tete.
    horizon = (
        "<section><passive>Hypershot</passive><br>Reveals them. Deal more damage to"
        " enemies Revealed by <passive>Hypershot</passive>.<br><br>"
        "<passive>Focus</passive>"
        " %i:cooldown% (@Cooldown@s)<br>When <passive>Hypershot</passive> is triggered,"
        " Reveal all other enemy champions.</section>"
    )
    effets = item_effect_texts(horizon)
    assert [e["effect_name"] for e in effets] == ["Hypershot", "Focus"]
    assert effets[0]["text"] == (
        "Reveals them. Deal more damage to enemies Revealed by Hypershot."
    )


def test_des_mots_apres_la_parenthese_du_temps_de_recharge():
    # Sundered Sky : "(@Cooldown@s) per target" : un temps de recharge par cible.
    ciel = (
        "<section><passive>Lightshield Strike</passive> %i:cooldown% (@Cooldown@s) per"
        " target<br>Your first Attack against a champion Critically Strikes.</section>"
    )
    assert item_effect_texts(ciel) == [
        {
            "effect_index": 1,
            "kind": "passive",
            "effect_name": "Lightshield Strike",
            "cooldown_name": "cooldown",
            "text": "Your first Attack against a champion Critically Strikes.",
        }
    ]


def test_un_nom_cite_suivi_d_une_parenthese_puis_d_une_fin_de_phrase():
    # Cas fabrique (pas vu au 16.23) : apres la parenthese, une phrase qui se
    # termine par un point : c'est du texte, pas un temps de recharge.
    texte = (
        "<section><passive>Spellblade</passive><br>Your next Attack deals damage.<br>"
        "Refreshes <passive>Spellblade</passive> (once per cast) on kill.<br>"
        "Gain Move Speed.</section>"
    )
    assert item_effect_texts(texte) == [
        {
            "effect_index": 1,
            "kind": "passive",
            "effect_name": "Spellblade",
            "cooldown_name": None,
            "text": (
                "Your next Attack deals damage. Refreshes Spellblade (once per cast)"
                " on kill. Gain Move Speed."
            ),
        }
    ]
