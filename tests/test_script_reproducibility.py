"""Tests verifying reproduction scope and honesty in generated scripts for all 13 intents."""

import ast
import importlib
import inspect

import pytest

from siqva.card import UNSUPPORTED_SCRIPT_PLOT_INTENTS, build_card, generate_script
from siqva.floatindex import FloatIndex
from siqva.spec import (
    BoundingBox,
    DataMode,
    DateRange,
    DepthRange,
    Intent,
    QuerySpec,
    Variable,
)


@pytest.mark.parametrize("intent", list(Intent))
def test_generate_script_reproducibility_honesty_for_all_intents(intent, sample_fetch_result):
    """Verify that script header explicitly declares reproduction scope for every intent."""
    spec = QuerySpec(
        region=BoundingBox(lon_min=60.0, lon_max=65.0, lat_min=10.0, lat_max=15.0),
        date_range=DateRange(start="2022-01-01", end="2022-01-05"),
        variables=[Variable.TEMP, Variable.PSAL],
        depth_range=DepthRange(min_depth=0.0, max_depth=500.0),
        mode=DataMode.RESEARCH,
        intent=intent,
    )

    card = build_card(spec, sample_fetch_result, None)
    script = generate_script(card)

    assert f"Intent: {intent.value}" in script

    if intent in UNSUPPORTED_SCRIPT_PLOT_INTENTS:
        # Must contain exact honest disclaimer
        assert "data fetch and counts only; plots for this intent are not included" in script
    else:
        # Core intents state reproduction scope without claiming full UI plotting
        assert f"data fetch, QC filtering, and profile counts for {intent.value} analysis" in script

    # Verify script compiles syntactically
    compile(script, f"<script_{intent.value}>", "exec")


@pytest.mark.parametrize("intent", list(Intent))
def test_generate_script_chunked_reproducibility_honesty(intent, sample_fetch_result):
    """Verify that chunked script also contains explicit reproduction scope for every intent."""
    spec = QuerySpec(
        region=BoundingBox(lon_min=60.0, lon_max=65.0, lat_min=10.0, lat_max=15.0),
        date_range=DateRange(start="2022-01-01", end="2022-03-31"),
        variables=[Variable.TEMP],
        depth_range=DepthRange(min_depth=0.0, max_depth=500.0),
        mode=DataMode.STANDARD,
        intent=intent,
    )

    card = build_card(spec, sample_fetch_result, None, chunks=[("2022-01-01", "2022-01-31"), ("2022-02-01", "2022-02-28")])
    script = generate_script(card)

    assert f"Intent: {intent.value}" in script
    if intent in UNSUPPORTED_SCRIPT_PLOT_INTENTS:
        assert "data fetch and counts only; plots for this intent are not included" in script
    else:
        assert f"data fetch, QC filtering, and profile counts for {intent.value} analysis" in script

    compile(script, f"<script_chunked_{intent.value}>", "exec")


def test_generate_script_basin_query_compiles_and_resolves_real_symbols(sample_fetch_result):
    """Basin reproduction scripts must parse cleanly and import/call only real SIQVA symbols."""
    spec = QuerySpec(
        basin="Indian Ocean",
        date_range=DateRange(start="2022-01-01", end="2022-01-31"),
        variables=[Variable.TEMP, Variable.PSAL],
        depth_range=DepthRange(min_depth=0.0, max_depth=500.0),
        mode=DataMode.RESEARCH,
        intent=Intent.PROFILE,
    )
    card = build_card(spec, sample_fetch_result, None)
    script = generate_script(card)

    assert "siqva.sampler" not in script
    assert "sample_profiles" not in script

    tree = ast.parse(script)
    compile(tree, "<script_basin>", "exec")

    imported_symbols = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            assert node.module is not None
            mod = importlib.import_module(node.module)
            for alias in node.names:
                assert hasattr(mod, alias.name), f"{node.module} missing symbol {alias.name}"
                imported_symbols[alias.asname or alias.name] = getattr(mod, alias.name)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                importlib.import_module(alias.name)

    assert "fetch_sample" in imported_symbols
    assert "load_float_index" in imported_symbols
    assert "QuerySpec" in imported_symbols
    assert hasattr(FloatIndex, "select_sample")

    # Verify calls to select_sample and fetch_sample match real signatures
    select_sig = inspect.signature(FloatIndex.select_sample)
    fetch_sig = inspect.signature(imported_symbols["fetch_sample"])
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "select_sample":
            for kw in node.keywords:
                assert kw.arg in select_sig.parameters
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "fetch_sample":
            for kw in node.keywords:
                assert kw.arg in fetch_sig.parameters

