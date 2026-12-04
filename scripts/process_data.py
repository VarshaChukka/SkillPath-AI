"""Generate validated, versioned SkillPath dataset metadata."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from skillpath.data.loader import load_dataset_bundle, write_metadata, write_processed_datasets


def main() -> None:
    bundle = load_dataset_bundle(ROOT)
    metadata_path = write_metadata(ROOT, bundle.metadata)
    processed = write_processed_datasets(ROOT, bundle)
    print(
        f"Validated {bundle.metadata['job_role_count']} jobs, "
        f"{bundle.metadata['learner_count']} learners, "
        f"{bundle.metadata['course_count']} courses, "
        f"and {bundle.metadata['skill_count']} skills"
    )
    print(f"Metadata written to {metadata_path}")
    for name, path in processed.items():
        print(f"Processed {name} written to {path}")


if __name__ == "__main__":
    main()
