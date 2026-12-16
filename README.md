# USM Snippets

Helpers for USU Service Manager (USM / Valuemation) workflow scripts in Jython 2.7. They are collected from real imports and integrations, not a library: copy what you need into your own script library and adapt it.

The imports between the files (`from dates import calc_date`) assume the files lie side by side; change them to wherever you deploy the modules in USM.

## Contents

| File | What it contains |
|---|---|
| [`dates.py`](dates.py) | `calc_date()`: add years, months, days, minutes or seconds to a date. `is_valid()`: is a BO within `validfrom`/`validto`? `set_validto()`: deactivate a BO by setting `validto` (yesterday by default, as `Date` or `Timestamp` depending on the field type) and move `validfrom` back if it would be later. |
| [`json_convert.py`](json_convert.py) | Recursively converts `org.json.JSONArray` / `JSONObject` into Python lists and dicts. |
| [`mutex.py`](mutex.py) | `Mutex`: a lock shared between workflows, stored in a BO type. `managed_spinlock()`: waits for the lock up to a timeout. |
| [`stage_importer/processors.py`](stage_importer/processors.py) | Building blocks for imports with [usm_stage_importer](https://github.com/rupa108/usm_stage_importer): field functions (`only_on_create`, `only_on_reactivate`), reconcilers that deactivate by `validto`, relationship processors that link systems and components via usages, `validate_valueset()`. |

## Requirements

* **`mutex.py`** needs a BO type `XMutexLock` with the attributes `mutexName`, `uuid`, `dateAcquired`, `dateReleased` and `dateTimeout`. The timeout in seconds comes from the main parameters `xconcurrency/Mutex{name}Timeout` or `xconcurrency/GlobalMutexTimeout`, default 300.
* **`stage_importer/processors.py`** uses attributes of one particular data model (`xInterface`, `xForHistory`, status `INACT`, usage type `Service-Usage`). Take it as an example and adapt the names.

## Caveats

* **`Mutex` is not atomic.** `acquire()` reads the lock and writes it in a second step. Two workflows that call it at the same moment can both get the lock. It is good enough to keep a scheduled job from overlapping with itself, not for strict mutual exclusion.
* **`set_validto()` needs `validfrom` to be filled.** With an empty `validfrom` the comparison fails.
* **`stage_importer/processors.py` computes `yesterday` once, when the module is loaded.** If USM keeps the module loaded, the date gets old; compute it in `deactivate_record()` instead.

## License

MIT, see [LICENSE](LICENSE).
