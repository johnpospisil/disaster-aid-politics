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
