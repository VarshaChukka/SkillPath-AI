from pathlib import Path

from skillpath.data.loader import load_dataset_bundle, write_processed_datasets


def test_processed_dataset_export(tmp_path):
    root = Path(__file__).resolve().parents[2]
    bundle = load_dataset_bundle(root)
    exported = write_processed_datasets(tmp_path, bundle)
    assert exported["jobs"].is_file()
    assert exported["learners"].is_file()
    assert exported["courses"].is_file()
    assert len(exported["jobs"].read_text().splitlines()) == 251
