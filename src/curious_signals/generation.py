"""XInclude expansion, generated-artifact parity, and deterministic bundling."""

from __future__ import annotations

import os
import tempfile
import zipfile
from collections.abc import Iterable
from pathlib import Path

from . import ToolError
from .checkout import Checkout
from .phyphox_xml import check_astronomy_experiment, check_core_experiment
from .protocol import Protocol, load_protocol
from .variants import render_variants
from .xinclude import validate_xinclude_paths
from .xmllint import expand_xincludes, find_xmllint

BUNDLE_DATE_TIME = (1980, 1, 1, 0, 0, 0)
# Collection name to default archive name.
BUNDLES = {
    "core": "phyphox-experiments.zip",
    "astronomy": "astronomy-experiments.zip",
    "drafts": "curious-signals-draft-experiments.zip",
}
# Shipped in every bundle. Astronomy and draft files name their terms in the file header.
LICENCE_FILES = ("LICENSE", "COPYING.LESSER")
CORE_ATTRIBUTION = ("ATTRIBUTION.md", "src/phyphox/README.md")


def source_inventory_errors(checkout: Checkout, protocol: Protocol) -> list[str]:
    sources = checkout.core_sources()
    if not sources:
        return [f"No source files found at {checkout.core_source_dir}/*.phyphox.xml."]
    expected = set(protocol.experiments)
    actual = {source.name.removesuffix(".xml") for source in sources}
    if actual != expected:
        return [
            f"{checkout.core_source_dir}: source inventory does not match protocol contract "
            f"(missing={sorted(expected - actual)}, extra={sorted(actual - expected)})"
        ]
    return []


def xml_safety_errors(paths: Iterable[Path], include_root: Path) -> list[str]:
    return [
        error
        for path in paths
        for error in validate_xinclude_paths(path, allowed_root=include_root)
    ]


def render_core_experiments(checkout: Checkout, protocol: Protocol) -> list[tuple[str, str]]:
    """Validate every core input and render all outputs before any destination write."""

    sources = checkout.core_sources()
    errors = source_inventory_errors(checkout, protocol)
    errors.extend(xml_safety_errors([*sources, *checkout.includes()], checkout.include_dir))
    if errors:
        raise ToolError("\n".join(errors))
    xmllint = find_xmllint()
    rendered = [
        (source.name.removesuffix(".xml"), expand_xincludes(source, xmllint)) for source in sources
    ]
    with tempfile.TemporaryDirectory(prefix="curious-signals-prewrite-") as temporary:
        temporary_dir = Path(temporary)
        for name, content in rendered:
            candidate = temporary_dir / name
            candidate.write_text(content, encoding="utf-8")
            source = checkout.core_source_dir / f"{name}.xml"
            # Report the source file, not its temporary expansion.
            errors.extend(
                error.replace(str(candidate), str(source))
                for error in check_core_experiment(
                    candidate, protocol, expected_mode=protocol.mode_id_for(name)
                )
            )
    if errors:
        raise ToolError("\n".join(errors))
    return rendered


def render_checked_variants(checkout: Checkout) -> list[tuple[str, str]]:
    """Derive the single-source variants and validate them before any destination write."""

    rendered = render_variants(checkout)
    errors: list[str] = []
    with tempfile.TemporaryDirectory(prefix="curious-signals-variants-") as temporary:
        for name, content in rendered:
            candidate = Path(temporary) / name
            candidate.write_text(content, encoding="utf-8")
            errors.extend(
                error.replace(str(candidate), str(checkout.variants_dir / name))
                for error in check_astronomy_experiment(candidate)
            )
    if errors:
        raise ToolError("\n".join(errors))
    return rendered


def _atomic_write_text(output: Path, content: str) -> None:
    descriptor, temporary_name = tempfile.mkstemp(
        dir=output.parent, prefix=f".{output.name}.", suffix=".tmp"
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(content)
        temporary.chmod(0o644)
        os.replace(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)


def _prepare(rendered: list[tuple[str, str]], destination: Path) -> list[Path]:
    if destination.is_symlink():
        raise ToolError(f"{destination}: generated experiment destination must not be a symlink")
    try:
        destination.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise ToolError(f"{destination}: cannot write generated experiments: {error}") from error
    outputs = [destination / name for name, _content in rendered]
    if symlink := next((output for output in outputs if output.is_symlink()), None):
        raise ToolError(f"{symlink}: generated experiment output must not be a symlink")
    return outputs


def _write(outputs: list[Path], rendered: list[tuple[str, str]]) -> None:
    for output, (_name, content) in zip(outputs, rendered, strict=True):
        try:
            _atomic_write_text(output, content)
        except OSError as error:
            raise ToolError(f"{output}: cannot write generated experiment: {error}") from error


def build(checkout: Checkout, output_dir: Path | None = None) -> list[Path]:
    """Expand safe XIncludes into core experiments and derive the single-source variants."""

    core = render_core_experiments(checkout, load_protocol(checkout.contract))
    variants = render_checked_variants(checkout)
    variants_dir = output_dir / "single-source" if output_dir else checkout.variants_dir
    # Check both destinations before the first file is replaced.
    outputs = _prepare(core, output_dir or checkout.experiments_dir)
    outputs += _prepare(variants, variants_dir)
    _write(outputs, core + variants)
    return outputs


def _drift(rendered: list[tuple[str, str]], tracked: list[Path]) -> list[str]:
    expected = {name: content.encode("utf-8") for name, content in rendered}
    actual = {path.name: path.read_bytes() for path in tracked}
    return [
        f"Out-of-date generated artifact: {name}"
        for name in sorted(expected.keys() | actual.keys())
        if expected.get(name) != actual.get(name)
    ]


def check_generated(checkout: Checkout) -> list[str]:
    """Return generated-artifact parity errors without changing repository files."""

    core = render_core_experiments(checkout, load_protocol(checkout.contract))
    return _drift(core, checkout.generated_experiments()) + _drift(
        render_checked_variants(checkout), checkout.variant_experiments()
    )


def _bundle_entries(checkout: Checkout, collection: str) -> list[tuple[str, bytes]]:
    if collection == "core":
        rendered = render_core_experiments(checkout, load_protocol(checkout.contract))
        files = []
    elif collection == "astronomy":
        rendered = render_checked_variants(checkout)
        files = checkout.astronomy_experiments()
    else:
        rendered = []
        files = checkout.draft_experiments()
    if not rendered and not files:
        raise ToolError(f"No {collection} experiments to bundle")
    entries = [(name, content.encode("utf-8")) for name, content in rendered]
    entries += [(path.name, path.read_bytes()) for path in files]
    documents = [(name, name) for name in LICENCE_FILES]
    if collection == "core":
        documents.append(CORE_ATTRIBUTION)
    entries += [(name, (checkout.root / path).read_bytes()) for name, path in documents]
    return sorted(entries)


def bundle(checkout: Checkout, output_path: Path, collection: str = "core") -> Path:
    """Write a byte-stable, licensed ZIP without changing tracked artifacts."""

    try:
        entries = _bundle_entries(checkout, collection)
        with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for name, content in entries:
                entry = zipfile.ZipInfo(name, date_time=BUNDLE_DATE_TIME)
                entry.compress_type = zipfile.ZIP_DEFLATED
                entry.external_attr = 0o100644 << 16
                archive.writestr(entry, content)
    except OSError as error:
        raise ToolError(f"{output_path}: cannot write bundle: {error}") from error
    return output_path
