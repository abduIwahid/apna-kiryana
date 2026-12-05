"""Local unit words and quantity normalization. Deterministic, no model.

Local units from the brief: dedh = 1.5, paao = 0.25 kg, darjan = 12,
aadha = 0.5. Number words in Roman Urdu / Urdu transliteration / English,
plus Urdu script: Whisper often transcribes spoken Urdu in Urdu script
(e.g. 'ڈیڑھ درجن انڈے'), so number words, units and digits are accepted
in Urdu script too (ایک، دو، ڈیڑھ، درجن، کلو، Urdu digits ۰-۹).
"""
import re

# Urdu-Indic digits -> Latin digits; Urdu decimal separator -> '.'
_URDU_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")


def _latin_digits(s):
    return s.translate(_URDU_DIGITS).replace("٫", ".")

NUMBER_WORDS = {
    "ek": 1, "aik": 1, "one": 1,
    "do": 2, "two": 2, "dou": 2,
    "teen": 3, "tin": 3, "three": 3,
    "chaar": 4, "char": 4, "four": 4,
    "paanch": 5, "panch": 5, "five": 5,
    "chhay": 6, "chhe": 6, "six": 6,
    "saat": 7, "seven": 7,
    "aath": 8, "eight": 8,
    "nau": 9, "nine": 9,
    "das": 10, "ten": 10,
    "barah": 12, "twelve": 12,
    "dedh": 1.5, "derh": 1.5,
    "aadha": 0.5, "adha": 0.5, "half": 0.5,
    "paona": 0.75, "pona": 0.75,
    "sawa": 1.25,
    # Urdu script number words
    "ایک": 1, "دو": 2, "تین": 3, "چار": 4, "پانچ": 5,
    "چھ": 6, "چھے": 6, "سات": 7, "آٹھ": 8, "نو": 9,
    "دس": 10, "بارہ": 12,
    "ڈیڑھ": 1.5, "آدھا": 0.5, "پونا": 0.75, "سوا": 1.25,
}

# raw unit string -> (family, factor to the family's base unit)
# families: weight (base kg), count (base piece), pack (base pack)
UNIT_MAP = {
    "kg": ("weight", 1.0), "kilo": ("weight", 1.0), "kilogram": ("weight", 1.0),
    "g": ("weight", 0.001), "gram": ("weight", 0.001), "grams": ("weight", 0.001),
    "paao": ("weight", 0.25), "pao": ("weight", 0.25), "pav": ("weight", 0.25),
    "dozen": ("count", 12.0), "darjan": ("count", 12.0), "darzan": ("count", 12.0),
    "piece": ("count", 1.0), "pieces": ("count", 1.0), "pc": ("count", 1.0),
    "pcs": ("count", 1.0), "adad": ("count", 1.0),
    "pack": ("pack", 1.0), "packs": ("pack", 1.0), "packet": ("pack", 1.0),
    "dabba": ("pack", 1.0), "carton": ("pack", 12.0),
    "litre": ("pack", 1.0), "liter": ("pack", 1.0), "l": ("pack", 1.0),
    "bori": ("weight", 50.0), "bag": ("weight", 50.0),
    # Urdu script units
    "کلو": ("weight", 1.0), "گرام": ("weight", 0.001),
    "پاؤ": ("weight", 0.25),
    "درجن": ("count", 12.0), "عدد": ("count", 1.0),
    "پیکٹ": ("pack", 1.0), "ڈبہ": ("pack", 1.0),
    "لیٹر": ("pack", 1.0),
}

# catalog unit -> family
CATALOG_UNIT_FAMILY = {"kg": "weight", "dozen": "count", "pack": "pack", "piece": "count"}


def parse_number(token):
    """Return float for a numeric token or number word, else None.

    Accepts Latin and Urdu-Indic digits, and number words in English,
    Roman Urdu and Urdu script. (Urdu has no letter case, so the
    lowercasing below leaves Urdu tokens untouched.)
    """
    if token is None:
        return None
    t = _latin_digits(str(token).strip()).lower()
    if t in NUMBER_WORDS:
        return float(NUMBER_WORDS[t])
    try:
        return float(t)
    except ValueError:
        m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)", t)
        if m:
            return float(m.group(1)) / float(m.group(2))
        return None


def normalize_quantity(quantity, raw_unit, catalog_unit):
    """Convert an extracted (quantity, raw_unit) into catalog units.

    Returns dict: qty (in catalog unit, float), flags (list), assumed (bool).
    Flags include 'unit_conflict' when the raw phrasing is ambiguous in a
    money-affecting way (e.g. '2 anday' for a per-dozen item: 2 pieces or
    2 dozen?) and 'unit_mismatch' when families cannot be reconciled.
    """
    flags = []
    if quantity is None:
        return {"qty": None, "flags": ["missing_quantity"], "assumed": False}
    if isinstance(quantity, str):
        # Extractor may pass the quantity as spoken: a number word or
        # Urdu-script digits (e.g. 'ڈیڑھ', '۲'). Resolve deterministically.
        parsed = parse_number(quantity)
        if parsed is None:
            return {"qty": None, "flags": ["missing_quantity"],
                    "assumed": False}
        quantity = parsed
    qty = float(quantity)
    cat_family = CATALOG_UNIT_FAMILY.get(catalog_unit, catalog_unit)
    if raw_unit is None or str(raw_unit).strip() == "":
        # No unit spoken: assume the catalog unit, except count items where a
        # small bare number is ambiguous (handled by caller via item context).
        return {"qty": qty, "flags": flags, "assumed": True}
    ru = str(raw_unit).strip().lower()
    if ru == catalog_unit:
        return {"qty": qty, "flags": flags, "assumed": False}
    if ru not in UNIT_MAP:
        flags.append("unit_mismatch")
        return {"qty": qty, "flags": flags, "assumed": True}
    fam, factor = UNIT_MAP[ru]
    if fam != cat_family:
        flags.append("unit_mismatch")
        return {"qty": qty, "flags": flags, "assumed": True}
    base_qty = qty * factor  # in family base unit (kg / piece / pack)
    if catalog_unit == "kg":
        out = base_qty
    elif catalog_unit == "dozen":
        out = base_qty / 12.0
        if ru in ("piece", "pieces", "pc", "pcs", "adad", "عدد") and qty < 12:
            # "2 anday" against a dozen-priced item: pieces or dozens?
            flags.append("unit_conflict")
    elif catalog_unit == "pack":
        out = base_qty
    elif catalog_unit == "piece":
        out = base_qty
    else:
        out = base_qty
    # keep integers clean
    if out == int(out):
        out = int(out)
    return {"qty": out, "flags": flags, "assumed": False}


def fmt_qty(q):
    if q is None:
        return "?"
    if isinstance(q, float) and q == int(q):
        return str(int(q))
    return ("%g" % q)
