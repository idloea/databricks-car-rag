import importlib.util
import tomllib
from pathlib import Path


def load_databricks_detector():
    detector_path = (
        Path(__file__).parents[1] / "scripts" / "databricks_secret_detector.py"
    )
    spec = importlib.util.spec_from_file_location(
        "databricks_secret_detector", detector_path
    )
    assert spec and spec.loader  # nosec B101 - pytest test assertion
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.DatabricksSecretDetector


def test_project_metadata_uses_python_312():
    pyproject_path = Path(__file__).parents[1] / "pyproject.toml"

    with pyproject_path.open("rb") as pyproject_file:
        pyproject = tomllib.load(pyproject_file)

    assert pyproject["project"]["requires-python"] == ">=3.12"  # nosec B101


def test_databricks_secret_detector_is_available():
    detector = load_databricks_detector()

    assert detector.secret_type == "Databricks Secret"  # nosec B101, B105  # pragma: allowlist secret
