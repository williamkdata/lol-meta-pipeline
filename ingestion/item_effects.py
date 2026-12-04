"""Les effets des objets (30/11/2026), lus dans le fichier des objets du jeu
(CommunityDragon, items.cdtb.bin.json, le meme que pour leurs stats).

Les stats d'un objet (+400 PV) sont dans item_stats.py. Ici, les NOMBRES de
ses effets : le bouclier d'Eclipse, la brulure de Liandry... Mesure du 30/11
au 16.23, sur les 105 objets termines : 357 nombres d'effets cites par les
infobulles, 343 retrouves dans les valeurs, les formules ou mEffectAmount.
"""

import json
import logging
import re

import requests
from google.cloud import bigquery

from bigquery_loader import load_rows
from ddragon import fetch_versions
from item_stats import _empreinte, item_stats_url, loaded_item_stat_patches
from kits import (
    KIT_SCHEMAS,
    TIMEOUT_S,
    fetch_game_texts,
    flatten_formula,
    season_patches,
)
from tooltips import tooltip_number_tags, unfold_tooltip_references

journal = logging.getLogger(__name__)

# Les tables brutes des effets (30/11/2026 ; texts le 03/12), dans l'ordre de
# chargement.
_RAW = "lol-meta-pipeline.lol_raw"
ITEM_EFFECT_TABLES = {
    "values": f"{_RAW}.item_data_values",
    "formulas": f"{_RAW}.item_formulas",
    "parts": f"{_RAW}.item_formula_parts",
    "tooltips": f"{_RAW}.item_tooltips",
    "labels": f"{_RAW}.item_labels",
    "texts": f"{_RAW}.item_effect_texts",
}


def _champ(nom: str, genre: str, mode: str = "NULLABLE") -> bigquery.SchemaField:
    return bigquery.SchemaField(nom, genre, mode=mode)


_OBJET = [
    _champ("patch", "STRING", "REQUIRED"),
    _champ("item_id", "INTEGER", "REQUIRED"),
]
# Les colonnes d'un morceau de formule : celles des kits (flatten_formula est la
# meme), sans la touche ni le sort.
_KIT = {"patch", "champion_id", "champion_code", "slot", "spell_name"}
ITEM_EFFECT_SCHEMAS = {
    "values": [
        *_OBJET,
        _champ("value_name", "STRING", "REQUIRED"),
        # Vide : la valeur existe sans nombre (98 au 16.23).
        _champ("value", "FLOAT"),
    ],
    "formulas": [
        *_OBJET,
        _champ("calc_name", "STRING", "REQUIRED"),
        _champ("formula", "STRING", "REQUIRED"),
    ],
    "parts": [*_OBJET, *[c for c in KIT_SCHEMAS["parts"] if c.name not in _KIT]],
    "tooltips": [
        *_OBJET,
        _champ("name", "STRING", "REQUIRED"),
        _champ("tag", "STRING"),
        _champ("following_text", "STRING"),
    ],
    "labels": [
        *_OBJET,
        # categorie, unique, semi_unique ou autre.
        _champ("label_type", "STRING", "REQUIRED"),
        _champ("label", "STRING", "REQUIRED"),
    ],
    # Le texte de chaque effet (item_effect_texts) : la matiere des declencheurs.
    "texts": [
        *_OBJET,
        _champ("effect_index", "INTEGER", "REQUIRED"),
        # passive ou active.
        _champ("kind", "STRING", "REQUIRED"),
        _champ("effect_name", "STRING", "REQUIRED"),
        # Vide : l'effet n'a pas de temps de recharge.
        _champ("cooldown_name", "STRING"),
        _champ("text", "STRING", "REQUIRED"),
    ],
}
# Les tables qui ont besoin du texte du jeu (32 Mo) : les formules aussi, pour
# retrouver les noms codes.
BESOIN_DU_TEXTE = {"formulas", "parts", "tooltips", "labels", "texts"}


def flatten_item_data_values(patch: str, fichier: dict) -> list[dict]:
    """Une ligne par objet et par valeur de ses effets : mDataValues (le nom et
    le nombre), puis mEffectAmount (le n-ieme nombre s'appelle Effect<n>Amount,
    comme dans l'infobulle).

    Seules les valeurs par defaut, celles de la Faille, sont lues : celles des
    autres modes (DataValuesModeOverride : ARAM, Arena...) sont ignorees. Une
    valeur sans nombre (98 au 16.23) garde son nom, avec une valeur vide (None) :
    pas de zero invente. Une valeur ecrite deux fois (2 au 16.23, meme nombre)
    ne compte qu'une fois. Seules les entrees "Items/<numero>" sont des objets.
    """
    lignes = []
    for cle, objet in fichier.items():
        numero = cle.removeprefix("Items/")
        if not cle.startswith("Items/") or not numero.isdigit():
            continue
        if not isinstance(objet, dict):
            continue
        commun = {"patch": patch, "item_id": int(numero)}

        vus = set()  # les noms deja lus pour cet objet
        for valeur in objet.get("mDataValues") or []:
            nom = valeur.get("mName")
            if nom is None or nom in vus:
                continue
            vus.add(nom)
            lignes.append({**commun, "value_name": nom, "value": valeur.get("mValue")})

        # enumerate(..., start=1) : numerote a partir de 1 (Effect1Amount).
        for rang, nombre in enumerate(objet.get("mEffectAmount") or [], start=1):
            lignes.append(
                {**commun, "value_name": f"Effect{rang}Amount", "value": nombre}
            )
    return lignes


def flatten_item_formulas(
    patch: str, fichier: dict, textes: dict | None = None
) -> dict[str, list[dict]]:
    """Les formules des effets (mItemCalculations), comme celles des kits :
    formulas (une ligne par formule, l'arbre entier en texte canonique) et
    parts (une ligne par morceau, flatten_formula des kits : un type jamais vu
    est note aussi, ex. les paliers du Kraken).

    Riot code certains noms : le bouclier d'Eclipse s'appelle {d02ea590},
    l'empreinte FNV-1a de "shieldsplit", le nom que lui donne l'infobulle.
    Chaque objet a son annuaire (empreinte -> nom) : les noms de son infobulle
    (si textes est donne), de ses formules et de ses valeurs. Un code retrouve
    est remplace dans le nom de la formule et dans les morceaux (valeur
    citee, formule citee) ; PAS dans le texte JSON de la formule, garde tel
    que le fichier l'ecrit (le simulateur retrouve les noms lui-meme :
    sorts._valeur, 03/12/2026). Un code inconnu reste tel quel. Mesure du
    30/11 (16.23) : 72 valeurs citees codees, 72 retrouvees ; 214 noms de
    formules codes, dont beaucoup de calculs internes qu'aucune infobulle ne
    cite (restent codes).
    """
    lignes = {"formulas": [], "parts": []}
    for cle, objet in fichier.items():
        numero = cle.removeprefix("Items/")
        if not cle.startswith("Items/") or not numero.isdigit():
            continue
        if not isinstance(objet, dict) or not objet.get("mItemCalculations"):
            continue
        calculs = objet["mItemCalculations"]

        # Les noms connus de l'objet. Ordre voulu : ceux de l'infobulle (en
        # minuscules) d'abord, ceux des formules et des valeurs ensuite (avec
        # leurs majuscules) : a empreinte egale, les derniers gagnent.
        noms = []
        infobulle = (textes or {}).get(f"generatedtip_item_{numero}_tooltipshop")
        if infobulle:
            depliee = unfold_tooltip_references(infobulle, textes)
            noms += [nombre["name"] for nombre in tooltip_number_tags(depliee)]
        noms += list(calculs)
        noms += [v["mName"] for v in objet.get("mDataValues") or [] if v.get("mName")]
        # Un nom deja code n'est pas un candidat.
        annuaire = {_empreinte(nom): nom for nom in noms if not nom.startswith("{")}

        for nom_calcul, calcul in calculs.items():
            commun = {
                "patch": patch,
                "item_id": int(numero),
                "calc_name": annuaire.get(nom_calcul.lower(), nom_calcul),
            }
            texte = json.dumps(calcul, sort_keys=True)
            lignes["formulas"].append({**commun, "formula": texte})
            for morceau in flatten_formula(calcul):
                for champ in ("data_value", "modified_calc"):
                    if morceau[champ]:
                        morceau[champ] = annuaire.get(
                            morceau[champ].lower(), morceau[champ]
                        )
                lignes["parts"].append({**commun, **morceau})
    return lignes


# L'en-tete d'un effet : <passive>Nom</passive> ou <active>Nom</active>, suivi
# seulement d'espaces, d'icones (%i:cooldown%) et d'une parenthese (le temps de
# recharge, parfois suivi de mots sans point : "(@Cooldown@s) per target",
# Sundered Sky), puis d'un <br>. Un nom d'effet cite au milieu d'une phrase
# ("... Revealed by <passive>Hypershot</passive>.<br>") est suivi d'autre
# chose : il n'ouvre pas d'effet. Le nom ne contient aucune balise : sinon,
# depuis un nom cite, la lecture traverserait jusqu'au </passive> de l'effet
# suivant (Horizon Focus : "Hypershot. Focus", vu par les tests le 01/12).
_EN_TETE_EFFET = re.compile(
    r"<(passive|active)>([^<]*)</\1>((?:\s|%i:\w+%|\([^()<]*\)[^<.()]*)*)<br\s*/?>"
)
_PREMIER_NOMBRE = re.compile(r"@(\w+)")
_ICONE = re.compile(r"%i:\w+%")
_BALISE = re.compile(r"<[^>]+>")
_SAUT_DE_LIGNE = re.compile(r"<br\s*/?>")


def _phrase_nettoyee(morceau: str) -> str:
    """Le texte lisible d'un morceau d'infobulle : sauts de ligne en espaces,
    balises et icones retirees, espaces en trop resserrees. Les @noms@ des
    nombres et les renvois restent : ils relient la phrase a ses nombres."""
    morceau = _SAUT_DE_LIGNE.sub(" ", morceau)
    morceau = _BALISE.sub("", morceau)
    morceau = _ICONE.sub("", morceau)
    return " ".join(morceau.split())


def item_effect_texts(texte: str) -> list[dict]:
    """Les effets d'une infobulle d'objet (depliee), dans l'ordre : leur genre
    (passive, active), leur nom, le nom du nombre de leur temps de recharge
    (en minuscules, comme les nombres ; None sans recharge) et leur phrase.

    La phrase va de l'en-tete jusqu'a l'en-tete suivant ou la fin de la
    section. Un en-tete sans phrase (Hextech Gunblade : "ACTIVE", puis le vrai
    nom) se fond dans l'effet suivant, qui herite de son temps de recharge.
    Mesure du 01/12 (16.23, 105 objets termines) : 146 effets.
    """
    en_tetes = list(_EN_TETE_EFFET.finditer(texte))
    effets = []
    recharge_en_attente = None
    for rang, en_tete in enumerate(en_tetes):
        suivant = en_tetes[rang + 1].start() if rang + 1 < len(en_tetes) else len(texte)
        corps = texte[en_tete.end() : suivant].split("</section>")[0]
        nombre = _PREMIER_NOMBRE.search(en_tete.group(3))
        recharge = nombre.group(1).lower() if nombre else recharge_en_attente
        phrase = _phrase_nettoyee(corps)
        if not phrase:
            recharge_en_attente = recharge
            continue
        recharge_en_attente = None
        effets.append(
            {
                "effect_index": len(effets) + 1,
                "kind": en_tete.group(1),
                "effect_name": _phrase_nettoyee(en_tete.group(2)),
                "cooldown_name": recharge,
                "text": phrase,
            }
        )
    return effets


# Le sous-titre de droite de l'infobulle : le groupe unique ("Unique: Fatality").
# .*? : le plus court possible (s'arrete a la premiere fermeture).
_SOUS_TITRE_DROIT = re.compile(r"<subtitleRight>(.*?)</subtitleRight>", re.DOTALL)
# "Unique: Fatality", "Semi-Unique: Manaflow", "Unique: Blight, Fatality".
_GROUPE = re.compile(r"^(Semi-)?Unique:\s*(.+)$")


def item_tooltip_rows(patch: str, fichier: dict, textes: dict | None) -> dict:
    """L'infobulle de chaque objet (texte du jeu), en trois listes :
    tooltips (chaque nombre de l'infobulle depliee, avec sa balise et les mots
    qui le suivent : stats comprises, le tri se fait dans dbt), labels (les
    etiquettes de l'objet : sa categorie ecrite par Riot, "Dueling", cle
    ..._brief ; son groupe unique, "Unique: Fatality", sous-titre de droite) et
    texts (chaque effet, sa phrase : item_effect_texts, 03/12/2026).

    label_type : categorie, unique, semi_unique, ou autre (un sous-titre jamais
    vu, garde tel quel plutot que perdu). Mesure du 30/11 (16.23, 105 objets
    termines) : 105 categories (= le sous-titre de gauche, 105 sur 105) ; 32
    sous-titres de droite, tous "Unique:" ou "Semi-Unique:", un avec deux
    groupes. Sans texte du jeu ou sans infobulle : rien.
    """
    lignes = {"tooltips": [], "labels": [], "texts": []}
    for cle, objet in fichier.items():
        numero = cle.removeprefix("Items/")
        if not cle.startswith("Items/") or not numero.isdigit():
            continue
        infobulle = (textes or {}).get(f"generatedtip_item_{numero}_tooltipshop")
        if not isinstance(objet, dict) or not infobulle:
            continue
        commun = {"patch": patch, "item_id": int(numero)}

        depliee = unfold_tooltip_references(infobulle, textes)
        for nombre in tooltip_number_tags(depliee):
            # Le sort nomme (nombres qualifies) n'est pas une colonne.
            nombre.pop("spell")
            lignes["tooltips"].append({**commun, **nombre})

        for effet in item_effect_texts(depliee):
            lignes["texts"].append({**commun, **effet})

        categorie = textes.get(f"generatedtip_item_{numero}_brief")
        if categorie:
            lignes["labels"].append(
                {**commun, "label_type": "categorie", "label": categorie}
            )

        droit = _SOUS_TITRE_DROIT.search(depliee)
        texte = re.sub(r"<[^>]*>", "", droit.group(1)).strip() if droit else ""
        if not texte:
            continue
        groupe = _GROUPE.match(texte)
        if groupe is None:
            lignes["labels"].append({**commun, "label_type": "autre", "label": texte})
            continue
        genre = "semi_unique" if groupe.group(1) else "unique"
        for nom in groupe.group(2).split(","):
            lignes["labels"].append(
                {**commun, "label_type": genre, "label": nom.strip()}
            )
    return lignes


def load_item_effects_season(versions: list[str], session, client) -> list[dict]:
    """Charge, pour chaque patch de la saison, les tables des effets ou il
    MANQUE (table par table, comme les stats d'objets et les kits : rien n'est
    charge deux fois). Le fichier des objets une fois par patch ; le texte du
    jeu seulement si une table manquante en a besoin.

    Un patch pas encore publie (404) ne charge rien. Si le texte du jeu manque
    alors qu'il faut : RIEN n'est charge pour ce patch (sinon les formules
    partiraient avec leurs noms codes et ne seraient jamais rechargees) ;
    repris le lendemain. Le bilan ne parle que des tables chargees."""
    deja = {
        nom: loaded_item_stat_patches(client, table)
        for nom, table in ITEM_EFFECT_TABLES.items()
    }
    bilans = []
    for patch in season_patches(versions):
        manquantes = [nom for nom in ITEM_EFFECT_TABLES if patch not in deja[nom]]
        if not manquantes:
            continue
        reponse = session.get(item_stats_url(patch), timeout=TIMEOUT_S)
        if reponse.status_code == 404:
            continue
        reponse.raise_for_status()
        fichier = reponse.json()

        textes = None
        # & : les elements communs aux deux ensembles.
        if set(manquantes) & BESOIN_DU_TEXTE:
            textes = fetch_game_texts(patch, session)
            if textes is None:
                bilan = {"patch": patch, "texte_du_jeu": "absent"}
                journal.warning("effets d'objets %s : %s", patch, bilan)
                bilans.append(bilan)
                continue

        lignes = {
            "values": flatten_item_data_values(patch, fichier),
            **flatten_item_formulas(patch, fichier, textes),
            **item_tooltip_rows(patch, fichier, textes),
        }
        bilan = {"patch": patch}
        for nom in manquantes:
            load_rows(
                lignes[nom], ITEM_EFFECT_TABLES[nom], ITEM_EFFECT_SCHEMAS[nom], client
            )
            bilan[nom] = len(lignes[nom])
        journal.info("effets d'objets %s : %s", patch, bilan)
        bilans.append(bilan)
    return bilans


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s : %(message)s"
    )
    client = bigquery.Client(project="lol-meta-pipeline")
    bilans = load_item_effects_season(fetch_versions(), requests.Session(), client)
    journal.info("%d patches charges", len(bilans))
