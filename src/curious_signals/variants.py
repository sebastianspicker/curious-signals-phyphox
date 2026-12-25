"""Single-source variants of the astronomy experiments, derived from the maintained files.

phyphox starts recording only when every declared Bluetooth device is connected, so each
variant declares a single data source. The edits are textual and keep all other bytes.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass

from defusedxml import ElementTree as ET
from defusedxml.common import DefusedXmlException

from . import ToolError
from .checkout import Checkout
from .phyphox_xml import translatable_originals

LOCALES = ("en", "de", "fr")


@dataclass(frozen=True)
class Variant:
    name: str
    source: str
    # One title suffix for all locales, or one per entry of LOCALES.
    suffixes: tuple[str, ...]
    # Start tags of the elements to remove.
    remove: tuple[str, ...]
    # Description sentence per entry of LOCALES.
    notes: tuple[str, ...]
    # Fixed value of the transit file's source selector, which is removed.
    fixed_source: int | None = None
    # (old, new) texts that would otherwise promise a removed source.
    edits: tuple[tuple[str, str], ...] = ()
    # Fixed value of the transit file's meter model, for variants without a meter.
    fixed_meter: int | None = None


LIGHT = '<sensor type="light"'
SENSORTAG = '<bluetooth name="SensorTag"'
OWON = '<bluetooth name="BDM"'
PHONE_SUFFIXES = (" (phone sensor)", " (Smartphone-Sensor)", " (capteur du téléphone)")
PHONE_NOTES = (
    "This version of the file records only with the phone sensor.",
    "Diese Fassung der Datei misst nur mit dem Smartphone-Sensor.",
    "Cette version du fichier mesure uniquement avec le capteur du téléphone.",
)
SENSORTAG_NOTES = (
    "This version of the file records only with the SensorTag.",
    "Diese Fassung der Datei misst nur mit dem SensorTag.",
    "Cette version du fichier mesure uniquement avec le SensorTag.",
)
OWON_NOTES = (
    "This version of the file records only with the Owon multimeter.",
    "Diese Fassung der Datei misst nur mit dem Owon-Multimeter.",
    "Cette version du fichier mesure uniquement avec le multimètre Owon.",
)
SOURCE_EDIT = '<edit label="Signal source (1 phone, 2 SensorTag, 3 Owon)"'
SOURCE_INFO = '<info label="Select one signal source'
METER_PARTS = (
    '<edit label="Owon model (1 B35T, 2 W18B)"',
    '<info label="Choose the actual meter model',
    '<data name="Meter model"',
    '<set name="Owon Raw"',
)
TRANSIT_EDITS = (
    (
        "The measurement can use the smartphone light sensor, the TI SensorTag, or a solar cell"
        " connected to the supported Owon multimeter. All three acquisition paths are interpreted"
        " as a relative signal over time. ",
        "",
    ),
    (
        "Die Messung kann mit dem Lichtsensor des Smartphones, dem TI SensorTag oder einer"
        " Solarzelle am unterstützten Owon-Multimeter erfolgen. Alle drei Messpfade werden als"
        " relatives Signal in Abhängigkeit von der Zeit ausgewertet. ",
        "",
    ),
    (
        "La mesure peut utiliser le capteur de lumière du smartphone, le TI SensorTag ou une"
        " cellule solaire reliée au multimètre Owon pris en charge. Les trois voies d'acquisition"
        " sont interprétées comme un signal relatif en fonction du temps. ",
        "",
    ),
    ("Select one source, measure local", "Measure local"),
    ("Eine Quelle wählen, lokale", "Lokale"),
    ("Choisir une source, mesurer les", "Mesurer les"),
    (
        " phyphox starts the recording only while both the SensorTag and the Owon multimeter are"
        " connected; for a single source, use the matching file in single-source.",
        "",
    ),
    (
        " phyphox startet die Aufnahme nur, wenn SensorTag und Owon-Multimeter verbunden sind;"
        " für eine einzelne Quelle die passende Datei aus single-source verwenden.",
        "",
    ),
    (
        " phyphox ne démarre l'enregistrement que si le SensorTag et le multimètre Owon sont"
        " connectés ; pour une seule source, utiliser le fichier correspondant du dossier"
        " single-source.",
        "",
    ),
)

VARIANTS = (
    Variant(
        "transitmethode-phone",
        "transitmethode",
        PHONE_SUFFIXES,
        (SENSORTAG, OWON, SOURCE_EDIT, SOURCE_INFO, *METER_PARTS, '<set name="SensorTag Raw"'),
        PHONE_NOTES,
        1,
        TRANSIT_EDITS,
        fixed_meter=1,
    ),
    Variant(
        "transitmethode-sensortag",
        "transitmethode",
        (" (SensorTag)",),
        (LIGHT, OWON, SOURCE_EDIT, SOURCE_INFO, *METER_PARTS, '<set name="Phone Raw"'),
        SENSORTAG_NOTES,
        2,
        TRANSIT_EDITS,
        fixed_meter=1,
    ),
    Variant(
        "transitmethode-owon",
        "transitmethode",
        (" (Owon)",),
        (
            LIGHT,
            SENSORTAG,
            SOURCE_EDIT,
            SOURCE_INFO,
            '<set name="Phone Raw"',
            '<set name="SensorTag Raw"',
        ),
        OWON_NOTES,
        3,
        TRANSIT_EDITS,
    ),
    Variant(
        "albedo-phone",
        "albedo",
        PHONE_SUFFIXES,
        (
            SENSORTAG,
            '<view label="SensorTag reflectance proxy"',
            '<set name="SensorTag Raw"',
            '<set name="SensorTag reduction"',
        ),
        PHONE_NOTES,
        edits=(
            (
                " The same file supports the phone light sensor or the TI SensorTag light sensor."
                " phyphox starts the recording only while a SensorTag is connected, even when you"
                " use the phone light sensor.",
                "",
            ),
            (
                " Dieselbe Datei unterstützt den Lichtsensor des Smartphones oder den Lichtsensor"
                " des TI SensorTag. phyphox startet die Aufnahme nur bei verbundenem SensorTag,"
                " auch wenn du den Lichtsensor des Smartphones nutzt.",
                "",
            ),
            (
                " Le même fichier prend en charge le capteur de lumière du téléphone ou celui du"
                " TI SensorTag. phyphox ne démarre l'enregistrement que si un SensorTag est"
                " connecté, même avec le capteur de lumière du téléphone.",
                "",
            ),
        ),
    ),
    Variant(
        "missiontomars-phone",
        "missiontomars",
        PHONE_SUFFIXES,
        (
            SENSORTAG,
            '<view label="SensorTag Air Pressure Data"',
            '<view label="SensorTag Graph"',
            '<set name="SensorTag Raw Data"',
            '<info label="SensorTag times are Bluetooth receive times',
        ),
        PHONE_NOTES,
        edits=(
            (
                "The same file supports either the phone pressure sensor or the pressure sensor of"
                " the TI CC2650 SensorTag (BMP280; not the older CC2541 SensorTag). Both"
                " measurement paths record air pressure [hPa] as a function of time [s] and report",
                "The file records air pressure [hPa] as a function of time [s] and reports",
            ),
            (
                "Dieselbe Datei unterstützt entweder den Luftdrucksensor des Smartphones oder den"
                " Drucksensor des TI CC2650 SensorTag (BMP280; nicht das ältere CC2541 SensorTag)."
                " Beide Messpfade erfassen den Luftdruck [hPa] in Abhängigkeit von der Zeit [s] und"
                " geben",
                "Die Datei erfasst den Luftdruck [hPa] in Abhängigkeit von der Zeit [s] und gibt",
            ),
            (
                "Le même fichier prend en charge soit le capteur de pression du téléphone, soit le"
                " capteur de pression du TI SensorTag CC2650 (BMP280 ; pas l'ancien SensorTag"
                " CC2541). Les deux chaînes de mesure enregistrent la pression de l'air [hPa] en"
                " fonction du temps [s] et donnent",
                "Le fichier enregistre la pression de l'air [hPa] en fonction du temps [s]"
                " et donne",
            ),
            (
                " phyphox starts the recording only while a SensorTag is connected,"
                " even when you use the phone pressure sensor.",
                "",
            ),
            (
                " phyphox startet die Aufnahme nur bei verbundenem SensorTag,"
                " auch wenn du den Drucksensor des Smartphones nutzt.",
                "",
            ),
            (
                " phyphox ne démarre l'enregistrement que si un SensorTag est connecté,"
                " même avec le capteur de pression du téléphone.",
                "",
            ),
        ),
    ),
)


def _once(pattern: str, replacement: str, text: str, what: str, flags: int = 0) -> str:
    result, count = re.subn(pattern, lambda _match: replacement, text, flags=flags)
    if count != 1:
        raise ToolError(f"{what}: expected exactly once (found {count})")
    return result


def _append_per_locale(text: str, name: str, tag: str, additions: tuple[str, ...]) -> str:
    """Append to the element ``tag`` of every locale, before its trailing whitespace."""

    added = dict(zip(LOCALES, additions * (len(LOCALES) // len(additions))))
    found: list[str] = []

    def append(match: re.Match) -> str:
        opened = re.findall(r'<translation locale="(\w+)"', text[: match.start()])
        locale = opened[-1] if opened else "en"
        found.append(locale)
        return f"{match[1]}{added.get(locale, '')}{match[2]}"

    result = re.sub(rf"(<{tag}>[^<]*?)(\s*</{tag}>)", append, text)
    if sorted(found) != sorted(LOCALES):
        raise ToolError(f"{name}: expected one {tag} per locale (found {found})")
    return result


def _drop_unused_strings(source: str, result: str) -> str:
    """Remove translations that matched in the source and match nothing any more."""

    dropped = translatable_originals(ET.fromstring(source)) - translatable_originals(
        ET.fromstring(result)
    )
    return re.sub(
        r'^[ \t]*<string original="([^"]*)">[^<]*</string>[ \t]*\r?\n',
        lambda match: "" if html.unescape(match[1]) in dropped else match[0],
        result,
        flags=re.MULTILINE,
    )


def derive(source: str, variant: Variant) -> str:
    """Return the variant's XML, raising ToolError when an expected part is not unique."""

    text = source
    for start in variant.remove:
        tag = start[1:].split()[0]
        element = rf"{re.escape(start)}(?:[^<>]*/>|[ >].*?</{tag}>)"
        pattern = rf"^[ \t]*{element}[ \t]*\r?\n"
        text = _once(pattern, "", text, f"{variant.name}: {start}", re.MULTILINE | re.DOTALL)
    for old, new in variant.edits:
        text = _once(re.escape(old), new, text, f"{variant.name}: {old.strip()!r}")
    for name, value in (("source", variant.fixed_source), ("meter_model", variant.fixed_meter)):
        if value is not None:
            text = _once(
                f'<container size="1">{name}</container>',
                f'<container size="1" init="{value}">{name}</container>',
                text,
                f"{variant.name}: {name}",
            )
    text = _append_per_locale(text, variant.name, "title", variant.suffixes)
    text = _append_per_locale(
        text, variant.name, "description", tuple(f" {note}" for note in variant.notes)
    )
    note = f"Generated from ../{variant.source}.phyphox by make build; edit that file instead."
    text = _once(
        r"\A<!--[^\n]*Licence:[^\n]*-->\n",
        f"{source.split(chr(10), 1)[0]}\n<!-- {note} -->\n",
        text,
        f"{variant.name}: licence comment",
    )
    return _drop_unused_strings(source, text)


def render_variants(checkout: Checkout) -> list[tuple[str, str]]:
    """Return (filename, content) of every variant without writing."""

    rendered = []
    for variant in VARIANTS:
        path = checkout.astronomy_dir / f"{variant.source}.phyphox"
        try:
            content = derive(path.read_bytes().decode("utf-8"), variant)
        except (OSError, UnicodeDecodeError, ET.ParseError, DefusedXmlException) as error:
            raise ToolError(f"{path}: cannot derive {variant.name}: {error}") from error
        rendered.append((f"{variant.name}.phyphox", content))
    return rendered
