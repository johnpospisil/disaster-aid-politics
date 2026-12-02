import importlib

MODULES = [
    "dap.ingest.openfema", "dap.ingest.noaa_storms", "dap.ingest.thresholds",
    "dap.ingest.elections", "dap.ingest.population",
    "dap.build.requests", "dap.build.damage", "dap.build.politics",
    "dap.models.approval", "dap.models.aid_ppml", "dap.models.timing", "dap.models.threshold_rd",
    "dap.viz.theme", "dap.viz.figures", "dap.viz.maps",
]


def test_package_modules_import():
    for name in MODULES:
        importlib.import_module(name)


def test_theme_minus():
    from dap.viz import theme

    assert theme.minus("gap -5.2 pts (CI -12.2 to +1.8)") == "gap −5.2 pts (CI −12.2 to +1.8)"
    assert theme.minus("1996–2026, two-party, x-1") == "1996–2026, two-party, x-1"
