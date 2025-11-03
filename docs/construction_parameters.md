# Construction & Worker Parameters (Section C)

This document summarises how the Section C design parameters are stored and how to consume them from the codebase.

## Location

- `src/config/parameters/global_parameters.json`  
  - `construction.*` entries describe build types, workload growth, cash payments, and queue limits.  
  - `workers.*` entries capture worker caps and the synergy multiplier curve.
- Loader helper: `from src.config import load_default_global_parameters`

## Access pattern

```python
from src.config import load_default_global_parameters

store = load_default_global_parameters()
catalog = store.get("construction.build_type_catalog").value
synergy = store.get("workers.synergy_function").value

warehouse = next(item for item in catalog if item["id"] == "warehouse_expansion")
base_wu = warehouse["workload"]["base_wu"]
growth = warehouse["workload"]["growth"]
```

Parameters expose metadata useful for balancing automation (e.g., `tags`, `bounds`) so reinforcement-learning or optimisation jobs can recognise which knobs they are allowed to tune.

## Gameplay rationale (quick reference)

- **Build type catalogue**: keeps the legacy project list but pairs each entry with scalable workload and cash ratios (`base`, `growth`). Benefits (capacity, slots, etc.) are encoded per type for downstream systems to consume.
- **Cash payment profile**: staged deductions (10 % upfront, 80 % progress-linked, 10 % completion) reduce sudden bankruptcies while keeping commitment meaningful.
- **Parallel limits**: base 2 queues per port plus +1 per Construction Office (max 4) prevents early overload while letting late game expand throughput.
- **Worker caps**: ensures players spread labour across multiple builds, preserving tension between projects and research.
- **Synergy function**: capped exponential with +5 % per extra worker up to +15 % total, aligning with the design specification and keeping predictive models stable.

## Editing guidelines

1. Preserve `"value_type"` hints so tooling can validate the payload.
2. When adding new build types, provide `notes`, `tags`, and reasonable `bounds` for ML safety.
3. Increment the `version` in the JSON when Section C numbers change and tag commits so playtests can reproduce balance states.

