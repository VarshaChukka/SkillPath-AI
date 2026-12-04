# Dataset Quality Report

## Verified source statistics

| Dataset | Rows | Columns | Missing cells | Duplicate rows |
|---|---:|---:|---:|---:|
| Job roles | 250 | 107 | 0 | 0 |
| Learners | 500 | 108 | 0 | 0 |
| Courses | 60 | 5 | 0 | 0 |

## Schema and consistency

- Shared skill dimensions: 106.
- Unique job-role names: 250.
- Unique learner IDs: 500.
- Learner target roles: 214 unique names.
- Learners with unknown target roles: 0.
- Learner proficiency range: 0.0 to 0.935.
- Job requirement range: 0.0 to 1.0.
- All course skill-index/improvement pairs have matching lengths.
- All course skill indices are in the valid 0-105 range.
- All course durations are positive.

## Provenance

The learner profiles and role/course records originate from the audited offline workbook datasets.
No evidence in the source files establishes whether learner profiles are synthetic or collected from
real individuals. The application therefore labels the learner dataset as having unverified
synthetic/observational status and does not claim real-world provenance.

## Data engineering decisions

- Missing or out-of-range values are rejected rather than silently synthesized.
- Stable normalized skill IDs replace display-name-only matching.
- Course numeric indices are validated and converted to canonical skill IDs.
- Dataset SHA-256 checksums are written to `data/processed/dataset_metadata.json`.
