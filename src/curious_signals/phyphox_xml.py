"""Defused XML plausibility checks for core and astronomy phyphox experiments."""

from __future__ import annotations

import math
import re
from collections.abc import Iterator
from pathlib import Path

from defusedxml import ElementTree as ET
from defusedxml.common import DefusedXmlException

from .protocol import Protocol

TRANSLATED_ATTRIBUTES = tuple("label labelX labelY labelZ unit unitX unitY unitZ".split())
# Tab names, the link to phyphox.org and the Owon decoder fields stay as they are.
UNTRANSLATED_LABELS = {"Graph", "Multi", "Find more", "str", "dec", "unit", "18value", "18bitmask"}
# Units accepted in export headings; other parentheses there are remarks, not units.
HEADING_UNITS = set(
    "s ms min h Pa hPa kPa °C K lx cm m mm % g m/s² rad/s °/s deg/s µT mT V mV A mA ° dB counts "
    "a.u. arb. W/m² 1/m²".split()
)
SENSORTAG_UUID = "{}-0451-4000-B000-000000000000"
# Characteristic, conversion, offset, length of each TI SensorTag (CC2650) data field.
SENSORTAG_FIELDS = {
    ("F000AA01", "int16LittleEndian", "0", "2"),
    ("F000AA01", "int16LittleEndian", "2", "2"),
    ("F000AA21", "uInt16LittleEndian", "0", "2"),
    ("F000AA21", "uInt16LittleEndian", "2", "2"),
    ("F000AA41", "int24LittleEndian", "0", "3"),
    ("F000AA41", "uInt24LittleEndian", "3", "3"),
    ("F000AA71", "uInt16LittleEndian", "0", "2"),
}


def _local_name(tag: str) -> str:
    return tag.split("}", 1)[-1]


def _children(parent: ET.Element, name: str) -> list[ET.Element]:
    return [child for child in parent if _local_name(child.tag) == name]


def _child(parent: ET.Element, name: str) -> ET.Element | None:
    children = _children(parent, name)
    return children[0] if children else None


def _text(element: ET.Element | None) -> str | None:
    if element is None or element.text is None:
        return None
    return element.text.strip() or None


def _root_errors(path: str, root: ET.Element) -> tuple[list[str], bool]:
    if _local_name(root.tag) != "phyphox":
        return [f"{path}: root element must be <phyphox> (got <{_local_name(root.tag)}>)"], False
    errors: list[str] = []
    if not root.attrib.get("version"):
        errors.append(f"{path}: <phyphox> missing required attribute version")
    for name in ("title", "category", "description", "data-containers", "input", "views"):
        if _child(root, name) is None:
            errors.append(f"{path}: missing required top-level <{name}> element")
    return errors, True


def _container_errors(path: str, root: ET.Element) -> tuple[list[str], list[str]]:
    containers = _child(root, "data-containers")
    if containers is None:
        return [], []
    names: list[str] = []
    errors: list[str] = []
    for container in _children(containers, "container"):
        name = _text(container)
        if name is None:
            errors.append(f"{path}: <data-containers><container> must have non-empty text")
        else:
            names.append(name)
    duplicates = sorted({name for name in names if names.count(name) > 1})
    if duplicates:
        errors.append(f"{path}: duplicate <container> names: {', '.join(duplicates)}")
    return names, errors


def _references(root: ET.Element) -> Iterator[str]:
    input_element = _child(root, "input")
    if input_element is not None:
        for source in input_element:
            for output in _children(source, "output"):
                if target := _text(output):
                    yield target
    sections = (
        ("views", {"input", "output"}),
        ("analysis", {"input", "output"}),
        ("export", {"data"}),
        ("output", {"input"}),
    )
    for parent_name, tags in sections:
        parent = _child(root, parent_name)
        if parent is not None:
            for element in parent.iter():
                if (
                    _local_name(element.tag) in tags
                    and element.attrib.get("type", "buffer") == "buffer"
                    and (target := _text(element))
                ):
                    yield target


def _empty_reference_errors(path: str, root: ET.Element) -> list[str]:
    errors: list[str] = []
    for section in ("input", "analysis", "views", "export", "output"):
        parent = _child(root, section)
        for element in parent.iter() if parent is not None else ():
            if (
                element is not parent
                and _local_name(element.tag) in {"input", "output", "data"}
                and len(element) == 0
                and element.get("type", "buffer") == "buffer"
                and _text(element) is None
            ):
                errors.append(f"{path}: empty buffer reference in <{section}>")
    return errors


def _shown_units(root: ET.Element) -> Iterator[tuple[str | None, str | None]]:
    """Yield (buffer, unit) from graph axes, unscaled values and export headings."""

    for graph in root.findall("./views/view/graph"):
        for item in graph.findall("input"):
            attribute = {"x": "unitX", "y": "unitY"}.get(item.get("axis", ""))
            if attribute:
                yield _text(item), graph.get(attribute)
    for value in root.findall("./views/view/value"):
        if value.get("factor", "1") in {"1", "1.0"}:
            yield _text(value.find("input")), value.get("unit")
    units = HEADING_UNITS | {
        element.get(name) for element in root.iter() for name in ("unit", "unitX", "unitY")
    }
    for data in root.findall("./export/set/data"):
        heading = data.get("name", "")
        # ln(x) is a function of the value, not its unit.
        match = None if heading.startswith("ln(") else re.search(r"\(([^()]*)\)\s*$", heading)
        if match and match[1] in units:
            yield _text(data), match[1]


def _unit_errors(path: str, root: ET.Element) -> list[str]:
    units: dict[str, set[str]] = {}
    for buffer, unit in _shown_units(root):
        if buffer and unit:
            units.setdefault(buffer, set()).add(unit)
    errors = [
        f"{path}: buffer {buffer} is shown with different units {sorted(found)}"
        for buffer, found in units.items()
        if len(found) > 1
    ]
    for dataset in root.findall("./export/set"):
        buffers = [_text(column) for column in dataset.findall("data")]
        if len(set(buffers)) != len(buffers):
            errors.append(f"{path}: export {dataset.get('name')!r} lists a buffer twice")
    return errors


def _view_elements(root: ET.Element) -> Iterator[ET.Element]:
    for view in root.findall("./views/view"):
        yield from view.iter()


def translatable_originals(root: ET.Element) -> set[str]:
    """Return every string a translation's ``original`` can match."""

    shown = {
        element.get(attribute)
        for element in _view_elements(root)
        for attribute in TRANSLATED_ATTRIBUTES
    }
    named = {element.get("name") for element in root.iter()}
    return (shown | named) - {None}


def _translation_errors(path: str, root: ET.Element) -> list[str]:
    labels = {element.get("label") for element in _view_elements(root)} - {None, ""}
    known = translatable_originals(root)
    errors: list[str] = []
    for translation in root.findall("./translations/translation"):
        locale = translation.get("locale")
        originals = {string.get("original") for string in translation.findall("string")}
        if missing := labels - originals - UNTRANSLATED_LABELS:
            errors.append(f"{path}: {locale} lacks translations for {sorted(missing)}")
        if unused := originals - known:
            errors.append(f"{path}: {locale} translates unknown strings {sorted(map(str, unused))}")
    return errors


def _sensortag_errors(path: str, root: ET.Element) -> list[str]:
    # The CC2541 SensorTag and PocketLab drafts use other packet layouts.
    if Path(path).name.startswith(("cc2541", "pocketlab")):
        return []
    errors: list[str] = []
    for source in root.findall("./input/bluetooth"):
        outputs = source.findall("output")
        if source.get("name") != "SensorTag" and not any(
            output.get("char", "").upper().startswith("F000AA") for output in outputs
        ):
            continue
        if source.get("name") != "SensorTag":
            errors.append(f"{path}: SensorTag source is named {source.get('name')!r}")
        configs = {
            (c.get("char", "").upper(), c.get("conversion"), _text(c))
            for c in source.findall("config")
        }
        reads = []
        for output in outputs:
            uuid = output.get("char", "").upper()
            char = uuid[:8]
            if uuid != SENSORTAG_UUID.format(char):
                errors.append(f"{path}: {uuid} is not a SensorTag characteristic")
            # The enable characteristic of service F000AAx0 is F000AAx2.
            if (SENSORTAG_UUID.format(char[:-1] + "2"), "hexadecimal", "01") not in configs:
                errors.append(f"{path}: SensorTag service of {char} is not enabled")
            if output.get("extra") == "time":
                continue
            offset, length = output.get("offset", "0"), output.get("length", "0")
            reads.append((char, offset))
            if (char, output.get("conversion"), offset, length) not in SENSORTAG_FIELDS:
                errors.append(
                    f"{path}: packet field of {_text(output)} is not listed in SENSORTAG_FIELDS"
                )
        if len(set(reads)) != len(reads):
            errors.append(f"{path}: two SensorTag outputs read the same bytes")
    return errors


def _clock_errors(path: str, root: ET.Element) -> list[str]:
    errors: list[str] = []
    for source in root.findall("./input/bluetooth"):
        clocks = [
            output.get("char", "").lower()
            for output in source.findall("output")
            if output.get("extra") == "time"
        ]
        if len(clocks) != len(set(clocks)):
            # The Android app refuses to load such a file.
            errors.append(f'{path}: extra="time" is allowed only once per characteristic')
    return errors


def _data_errors(path: str, root: ET.Element) -> list[str]:
    names, errors = _container_errors(path, root)
    unknown = sorted(set(_references(root)) - set(names))
    if unknown:
        errors.append(f"{path}: references unknown data containers: {', '.join(unknown)}")
    for dataset in root.findall("./export/set"):
        headings = [column.get("name") for column in dataset.findall("data")]
        if len(set(headings)) != len(headings):
            errors.append(f"{path}: duplicate column names in export {dataset.get('name')!r}")
    for check in (
        _empty_reference_errors,
        _unit_errors,
        _translation_errors,
        _sensortag_errors,
        _clock_errors,
    ):
        errors.extend(check(path, root))
    return errors


def _bluetooth_errors(
    path: str, root: ET.Element, protocol: Protocol, expected_mode: int | None
) -> list[str]:
    input_element = _child(root, "input")
    if input_element is None:
        return []
    bluetooth_inputs = _children(input_element, "bluetooth")
    if len(bluetooth_inputs) != 1:
        return [
            f"{path}: expected exactly one <input><bluetooth> block (found {len(bluetooth_inputs)})"
        ]
    bluetooth = bluetooth_inputs[0]
    bluetooth_id = bluetooth.attrib.get("id")
    errors: list[str] = []
    if not bluetooth_id:
        errors.append(f"{path}: <input><bluetooth> missing required attribute id")
    outputs = _children(bluetooth, "output")
    if len(outputs) < 2:
        errors.append(f"{path}: <input><bluetooth> must contain <output> mappings")
    else:
        errors.extend(_bluetooth_input_errors(path, outputs, protocol))
    errors.extend(_bluetooth_output_errors(path, root, bluetooth_id, protocol, expected_mode))
    return errors


def _time_output_errors(path: str, outputs: list[ET.Element], data_uuid: str) -> list[str]:
    time_outputs = [output for output in outputs if output.attrib.get("extra") == "time"]
    if len(time_outputs) != 1:
        return [f'{path}: expected exactly one bluetooth <output extra="time"> mapping to CH0']
    time_output = time_outputs[0]
    errors: list[str] = []
    if _text(time_output) != "CH0":
        errors.append(f"{path}: app-managed time output must map to CH0")
    if time_output.attrib.get("char") != data_uuid:
        errors.append(f"{path}: bluetooth time output char UUID must be {data_uuid}")
    if "offset" in time_output.attrib:
        errors.append(f"{path}: app-managed time output must not have an offset")
    return errors


def _bluetooth_input_errors(path: str, outputs: list[ET.Element], protocol: Protocol) -> list[str]:
    data_uuid = protocol.data_char_uuid
    conversion = protocol.data_encoding
    errors = _time_output_errors(path, outputs, data_uuid)
    data_outputs = [output for output in outputs if output.attrib.get("extra") != "time"]
    offsets: list[int] = []
    channels: list[str] = []
    actual_mapping: dict[int, str] = {}
    for output in data_outputs:
        channel = _text(output)
        if channel:
            channels.append(channel)
        if output.attrib.get("char") != data_uuid:
            errors.append(
                f"{path}: bluetooth input char UUID for {channel or '<unnamed>'} "
                f"must be {data_uuid}"
            )
        if output.attrib.get("conversion") != conversion:
            errors.append(
                f"{path}: expected data conversion {conversion} for "
                f"{channel or '<unnamed>'} (got {output.attrib.get('conversion')!r})"
            )
        offset = output.attrib.get("offset")
        if offset is None:
            errors.append(
                f"{path}: missing required bluetooth output offset for "
                f"{_text(output) or '<unnamed>'}"
            )
            continue
        try:
            parsed_offset = int(offset)
            offsets.append(parsed_offset)
            if channel and parsed_offset not in actual_mapping:
                actual_mapping[parsed_offset] = channel
        except ValueError:
            errors.append(f"{path}: invalid bluetooth output offset: {offset!r}")
    duplicates = sorted({offset for offset in offsets if offsets.count(offset) > 1})
    if duplicates:
        errors.append(f"{path}: duplicate bluetooth output offsets: {duplicates}")
    duplicate_channels = sorted({channel for channel in channels if channels.count(channel) > 1})
    if duplicate_channels:
        errors.append(f"{path}: duplicate bluetooth output channels: {duplicate_channels}")
    expected_offsets = set(protocol.data_offsets)
    if offsets and set(offsets) != expected_offsets:
        errors.append(
            f"{path}: expected data offsets {sorted(expected_offsets)} (got {sorted(set(offsets))})"
        )
    expected_mapping = {
        offset: f"CH{index}" for index, offset in enumerate(protocol.data_offsets, start=1)
    }
    if actual_mapping != expected_mapping:
        errors.append(
            f"{path}: bluetooth offset-to-channel mapping must be "
            f"{sorted(expected_mapping.items())} (got {sorted(actual_mapping.items())})"
        )
    return errors


def _bluetooth_output_errors(
    path: str,
    root: ET.Element,
    bluetooth_id: str | None,
    protocol: Protocol,
    expected_mode: int | None,
) -> list[str]:
    output = _child(root, "output")
    if output is None:
        return [f"{path}: missing <output> (used to push config to device)"]
    bluetooth_outputs = _children(output, "bluetooth")
    if len(bluetooth_outputs) != 1:
        return [
            f"{path}: expected exactly one <output><bluetooth> block "
            f"(found {len(bluetooth_outputs)})"
        ]
    bluetooth = bluetooth_outputs[0]
    errors: list[str] = []
    if bluetooth_id and bluetooth.attrib.get("id") != bluetooth_id:
        errors.append(f"{path}: bluetooth id mismatch between <input> and <output>")
    configs = _children(bluetooth, "config")
    if len(configs) != 1:
        return errors + [
            f"{path}: expected exactly one <output><bluetooth><config> (found {len(configs)})"
        ]
    config = configs[0]
    conversion = protocol.config_encoding
    if config.attrib.get("conversion") != conversion:
        errors.append(
            f"{path}: expected config conversion {conversion} "
            f"(got {config.attrib.get('conversion')!r})"
        )
    char = config.attrib.get("char")
    if not char:
        errors.append(f"{path}: <config> missing required attribute char")
    elif char != protocol.config_char_uuid:
        errors.append(f"{path}: config char UUID must be {protocol.config_char_uuid}")
    return errors + _config_value_errors(path, _text(config), protocol, expected_mode)


def _config_value_errors(
    path: str, raw_value: str | None, protocol: Protocol, expected_mode: int | None
) -> list[str]:
    if raw_value is None:
        return [f"{path}: <config> must have a numeric value"]
    try:
        value = float(raw_value)
    except ValueError:
        return [f"{path}: <config> value is not numeric: {raw_value!r}"]
    if not math.isfinite(value):
        return [f"{path}: <config> value must be finite"]
    if not value.is_integer() or int(value) not in {mode.id for mode in protocol.modes}:
        return [f"{path}: <config> value must be an active mode ID"]
    if expected_mode is not None and int(value) != expected_mode:
        return [f"{path}: <config> value must match filename mode {expected_mode}"]
    return []


def check_core_experiment(
    path: Path, protocol: Protocol, *, expected_mode: int | None
) -> list[str]:
    """Return errors where one core phyphox file breaks the XML or protocol contract."""

    source = str(path)
    try:
        root = ET.parse(path).getroot()
    except OSError as error:
        return [f"{source}: cannot read file: {error}"]
    except DefusedXmlException as error:
        return [f"{source}: XML parse error: unsafe XML rejected: {error}"]
    except ET.ParseError as error:
        return [f"{source}: XML parse error: {error}"]
    errors, continue_validation = _root_errors(source, root)
    if not continue_validation:
        return errors
    errors.extend(_data_errors(source, root))
    errors.extend(_bluetooth_errors(source, root, protocol, expected_mode))
    return errors


def check_astronomy_experiment(path: Path) -> list[str]:
    """Check astronomy structure, data references, and English, German, French locales."""

    try:
        root = ET.parse(path).getroot()
    except OSError as error:
        return [f"{path}: cannot read XML: {error}"]
    except DefusedXmlException as error:
        return [f"{path}: unsafe XML rejected: {error}"]
    except ET.ParseError as error:
        return [f"{path}: XML parse error: {error}"]
    errors, continue_validation = _root_errors(str(path), root)
    if not continue_validation:
        return errors
    errors.extend(_data_errors(str(path), root))
    if root.attrib.get("locale") != "en":
        errors.append(f"{path}: root locale must be en")
    locales = {
        element.attrib.get("locale") for element in root.findall("./translations/translation")
    }
    missing = {"de", "fr"} - locales
    if missing:
        errors.append(f"{path}: missing translation locale(s): {', '.join(sorted(missing))}")
    return errors
