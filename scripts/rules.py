"""The cleaning rules of the atlas, in one place.

Every rule here was decided in the notebooks (01_hospitals, 02_sponsors) and is
copied from them unchanged. The pipeline (silver) and the notebooks both use
this file, so a rule is changed once and the change shows up everywhere.

Sites:    barcelona_only, add_hospital, one_status_per_hospital
Trials:   add_spain_status (from the EU register, decided 25 Dec, not in the notebooks)
Sponsors: countries_to_english, add_sponsor, sponsor_types
Shared:   normalise
"""

import html
import re
import unicodedata

import pandas as pd


# ---------------------------------------------------------------- shared

def normalise(text):
    """Make spellings comparable: "Vall D&amp;#39;Hebron" -> "vall d hebron"."""
    text = html.unescape(html.unescape(str(text)))   # &amp;#39; -> &#39; -> '
    text = unicodedata.normalize("NFKD", text)       # ó -> o + a separate accent mark
    text = "".join(ch for ch in text if not unicodedata.combining(ch))  # drop the accent marks
    text = text.lower()                              # capitals -> small letters
    text = re.sub(r"[^a-z0-9 ]", " ", text)          # anything not a letter, digit or space -> space
    return re.sub(r"\s+", " ", text).strip()         # several spaces -> one; trim the ends


def readable(raw_name):
    """The original name, with HTML codes undone, for names no rule matched."""
    return html.unescape(html.unescape(str(raw_name))).strip()


# ---------------------------------------------------------------- sites

def barcelona_only(sites):
    """Rule 1. Keep the sites in Barcelona province (a trial also lists its sites elsewhere)."""
    return sites[sites["PROVINCIA"] == "BARCELONA"].copy()


# Rule 3. Raw site name -> hospital. Checked top to bottom, the first match wins,
# so a specific pattern must come before a general one that also matches it.
HOSPITAL_RULES = [
    # Vall d'Hebron campus (Sant Jordi first, it also contains "hebron")
    (r"sant jordi de la vall d hebron", "Centre Sociosanitari Sant Jordi"),
    (r"hebron|\bvhio\b|\bvhir\b",       "Vall d'Hebron"),
    # ICO before Germans Trias: some ICO names also say "Germans Trias"
    (r"oncolog.*(catal|catl|\bico\b)|(catal|catl)\w* .*oncolog|duran i reynals", "ICO"),
    (r"trias",                          "Germans Trias i Pujol"),
    (r"\bclinic (i provincial )?(de )?barcelona|august pi i sunyer|hospital clinic (of|and university of) barcelona",
                                        "Hospital Clínic"),
    (r"sant pau",                       "Hospital de Sant Pau"),
    (r"hospital del mar\b|salut mar\b|mar parc de salut|municipal institute of medical", "Hospital del Mar"),
    (r"bellvitge",                      "Hospital de Bellvitge"),
    (r"parc sanitari sant joan de deu", "Parc Sanitari Sant Joan de Déu (Sant Boi)"),
    (r"sant joan de deu.*manresa|althaia", "Althaia (Manresa)"),
    (r"sant joan de deu",               "Hospital Sant Joan de Déu"),
    (r"tauli|hospital de sabadell",     "Parc Taulí (Sabadell)"),
    (r"mutua (de )?terrassa",           "Mútua Terrassa"),
    (r"consorci sanitari de terrassa|hospital de terrassa", "Hospital de Terrassa (CST)"),
    (r"dexeus",                         "Quirónsalud Dexeus"),
    (r"teknon",                         "Centro Médico Teknon"),
    (r"quironsalud barcelona|quiron salud barcelona|^hospital quiron$", "Hospital Quirónsalud Barcelona"),
    (r"delfos",                         "HM Delfos"),
    (r"general de catalunya",           "Hospital General de Catalunya"),
    (r"puigvert",                       "Fundació Puigvert"),
    # One organisation, three hospitals: most of its trials don't say which one (decision 28 Dec)
    (r"consorci sanitari integral|broggi|general de l hospitalet|dos de maig",
                                        "Consorci Sanitari Integral (Broggi, L'Hospitalet, Dos de Maig)"),
    (r"general de granollers",          "Hospital de Granollers"),
    (r"maresme|hospital de mataro",     "Hospital de Mataró (Maresme)"),
    (r"hospitalari de vic",             "Hospital de Vic"),
    (r"\bace\b",                        "Fundació ACE"),
    (r"barraquer",                      "Barraquer"),
    (r"barcelonabeta",                  "BarcelonaBeta Brain Research Center"),
    (r"pere claver",                    "Sant Pere Claver"),
    (r"hospitalaries|sant rafael|benito menni", "Germanes Hospitalàries"),
    (r"hestia palau",                   "Hestia Palau"),
    (r"rosell",                         "Instituto Oncológico Dr Rosell"),
    (r"juanola",                        "Clínica Respira Dr Juanola"),
    # Added 28 Dec: every place with 3 or more trials waiting or running
    # Micancer is UOMi, the cancer unit of Clínica Mi Tres Torres; Pratia runs its trial unit there
    (r"micancer|pratia mcc|clinica (mi )?tres torres", "Clínica Mi Tres Torres"),
    (r"pectus",                         "Pectus Respiratory Health"),
    (r"catala de retina",               "Institut Català de Retina"),
    (r"microcirugia ocular",            "IMO (Instituto de Microcirugía Ocular)"),
    (r"quironsalud del valles",         "Hospital Quirónsalud del Vallès (Sabadell)"),
    (r"guttmann",                       "Institut Guttmann"),
    (r"sagrat cor",                     "Hospital Sagrat Cor"),
    (r"valles ophthalmology",           "Vallès Ophthalmology Research"),
    (r"^cap |\bcap$|^eap |^eba |assir|atencio primaria|assistencia primaria", "Primary care (CAP, EAP)"),
]

SJD = "Hospital Sant Joan de Déu"


def to_hospital(raw_name, raw_town):
    """Rules 3 and 4. One raw site name (and its town) -> one hospital name."""
    name = normalise(raw_name)
    town = normalise(raw_town)
    for pattern, clean_name in HOSPITAL_RULES:
        if re.search(pattern, name):
            # Rule 4: the same name means different hospitals in different towns
            if clean_name == "ICO":
                return "ICO Badalona" if "badalona" in town else "ICO L'Hospitalet"
            if clean_name == SJD and "martorell" in town:
                return SJD + " (Martorell)"
            if clean_name == SJD and "manresa" in town:
                return "Althaia (Manresa)"
            return clean_name
    return "Other: " + readable(raw_name)   # nothing matched: keep it, visibly


def add_hospital(sites):
    """Add a 'hospital' column to the sites table."""
    sites = sites.copy()
    sites["hospital"] = [to_hospital(n, t) for n, t in
                         zip(sites["NOMBRE CENTRO"], sites["LOCALIDAD CENTRO"])]
    return sites


# Rule 5. When one trial has several statuses at one hospital, the best one wins.
STATUS_PRIORITY = {"Activo": 1, "Finalizado": 2, "No iniciado": 3}


def one_status_per_hospital(sites):
    """Rule 5. One row per trial and hospital, with the winning status."""
    return (sites.assign(rank=sites["ESTADO"].map(STATUS_PRIORITY))
                 .sort_values("rank", kind="stable")                    # best status first
                 .drop_duplicates(subset=["IDENTIFICADOR", "hospital"])  # keep that one
                 .drop(columns="rank"))


# ---------------------------------------------------------------- trials

# Rule 6. REec says where a trial runs; the EU register (CTIS) says its status in Spain.
# CTIS code for Spain -> our group. The meanings are in the comments.
SPAIN_STATUS = {
    "2": "waiting",      # approved, recruitment not started
    "3": "running",      # started, recruitment not reported as open
    "4": "running",      # recruiting
    "5": "running",      # recruitment ended, the trial goes on
    "6": "left out",     # halted
    "7": "left out",     # suspended
    "8": "left out",     # ended
    "9": "left out",     # probably an expired approval
}
CANT_TELL = "can't tell"     # not in the EU list, or a code we don't know: saved, not on the map


def short_phase(text):
    """'Phase I and Phase II (Integrated)- Other' -> 'Phase I/II'."""
    return "Phase " + "/".join(re.findall(r"phase (IV|I{1,3})\b", str(text), flags=re.IGNORECASE))


def add_spain_status(trials, eu):
    """Rule 6. Add to each REec trial: eu_code, approved (date in Spain, YYYY-MM-DD), phase and status.
    A left join: a trial that is not in the EU list stays, with the status "can't tell"."""
    eu = pd.DataFrame({
        "IDENTIFICADOR": eu["ctNumber"],
        "eu_code": eu["trialCountries"].str.extract(r"Spain:(\d+)", expand=False),
        "approved": pd.to_datetime(eu["decisionDate"].str.extract(r"ES: ?(\d{2}/\d{2}/\d{4})", expand=False),
                                   format="%d/%m/%Y").dt.strftime("%Y-%m-%d"),
        "phase": eu["trialPhase"].map(short_phase, na_action="ignore"),
    })
    # validate: stops the run if a trial number is repeated in either table
    merged = trials.merge(eu, on="IDENTIFICADOR", how="left", validate="one_to_one")
    merged["status"] = merged["eu_code"].map(SPAIN_STATUS).fillna(CANT_TELL)
    return merged


# ---------------------------------------------------------------- sponsors

# Rule 7. The export mixes Spanish and English country names.
SPANISH_TO_ENGLISH = {"España": "Spain", "Estados Unidos": "United States",
                      "Suiza": "Switzerland", "Francia": "France"}


def countries_to_english(sponsors):
    sponsors = sponsors.copy()
    sponsors["PAIS"] = sponsors["PAIS"].replace(SPANISH_TO_ENGLISH)
    return sponsors


# Rule 8. Raw sponsor name -> one name per sponsor. First match wins.
SPONSOR_RULES = [
    (r"merck sharp",                  "MSD"),          # Merck & Co., United States
    (r"merck (healthcare )?kgaa",     "Merck KGaA"),   # Merck group, Germany
    (r"astrazeneca",                  "AstraZeneca"),
    (r"novartis",                     "Novartis"),
    (r"hoffmann la roche|\broche\b",  "Roche"),
    (r"janssen",                      "Janssen"),
    (r"pfizer",                       "Pfizer"),
    (r"boehringer",                   "Boehringer Ingelheim"),
    (r"eli lilly",                    "Eli Lilly"),
    (r"bristol myers",                "Bristol Myers Squibb"),
    (r"glaxo",                        "GSK"),
    (r"sanofi",                       "Sanofi"),
    (r"abbvie",                       "AbbVie"),
    (r"amgen",                        "Amgen"),
    (r"bayer",                        "Bayer"),
    # Barcelona research institutes (VHIO before VHIR: both names contain "vall d hebron")
    (r"vall d hebron institute of oncology|\bvhio\b", "VHIO (Vall d'Hebron Institute of Oncology)"),
    (r"vall de? hebron",              "VHIR (Vall d'Hebron Research Institute)"),
    (r"sant pau",                     "Sant Pau Research Institute"),
    (r"mar parc de salut|parc de salut mar|hospital del mar", "Hospital del Mar (Parc de Salut Mar)"),   # not Pharma Mar
    (r"bellvitge",                    "Bellvitge (IDIBELL)"),
    (r"germans trias",                "Germans Trias i Pujol (IGTP)"),
    (r"august pi i sunyer|\bidibaps\b|recerca clinic barcelona", "Clínic Barcelona (FRCB-IDIBAPS)"),
    # Non commercial sponsors listed under several names (translations, old and new names)
    (r"prin(ses|cess) maxima",        "Princess Máxima Center"),
    (r"research and treatment of cancer|onderzoek en behandeling van kanker", "EORTC"),
    (r"investigacion en salud de sevilla", "FISEVI (Sevilla)"),
]


def to_sponsor(raw_name):
    """Rule 8. One raw sponsor name -> one sponsor name."""
    name = normalise(raw_name)
    for pattern, clean_name in SPONSOR_RULES:
        if re.search(pattern, name):
            return clean_name
    return html.unescape(html.unescape(str(raw_name))).replace("¿", "'")   # no rule: original name, readable


def add_sponsor(sponsors):
    """Add a 'sponsor' column to the sponsors table."""
    sponsors = sponsors.copy()
    sponsors["sponsor"] = sponsors["NOMBRE PROMOTOR"].map(to_sponsor)
    return sponsors


def sponsor_types(sponsors):
    """Rule 9. A sponsor listed as both Comercial and No Comercial gets its most
    common type (on a tie, the first alphabetically, as pandas' mode() does)."""
    return sponsors.groupby("sponsor")["TIPO PROMOTOR"].agg(lambda s: s.mode()[0])
