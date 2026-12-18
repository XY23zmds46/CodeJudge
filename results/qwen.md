# Qwen local inference

Exact = reference text restored, or a clean control accepted. Invalid includes malformed output and edits without a unique anchor. No generated C++ is executed. These are not functional pass rates.

|Model|Condition|N|Exact|Invalid|Accepted|Truncated turns|Turns|Input tokens|Output tokens|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
|0.5B|agent|25|0|0|25|0|25|10834|158|
|0.5B|controls|5|5|0|5|0|5|2017|30|
|0.5B|direct|25|0|0|25|0|25|10134|150|
|0.5B|raw|25|0|0|25|0|25|13204|150|
|0.5B|small|25|0|0|25|0|25|10887|150|
|0.5B|verdict|25|0|20|0|7|25|10359|6975|
|1.5B|agent|25|0|0|25|0|25|10834|150|
|1.5B|controls|5|5|0|5|0|5|2017|30|
|1.5B|direct|25|0|0|25|0|25|10134|150|
|1.5B|raw|25|0|0|25|0|25|13204|150|
|1.5B|small|25|0|0|25|0|25|10887|150|
|1.5B|verdict|25|0|3|18|0|25|10359|297|
|3B|agent|25|0|25|0|0|25|10834|428|
|3B|controls|5|0|5|0|0|5|2017|86|
|3B|direct|25|0|25|0|0|25|10134|426|
|3B|raw|25|0|16|0|0|25|13204|508|
|3B|small|25|0|17|0|0|25|10887|616|
|3B|verdict|25|1|19|0|0|25|10359|505|
|7B|agent|25|13|1|6|0|25|10834|720|
|7B|controls|5|5|0|5|0|5|2017|38|
|7B|direct|25|14|0|6|0|25|10134|734|
|7B|raw|25|12|4|0|0|25|13204|937|
|7B|small|25|13|2|0|0|25|10887|954|
|7B|verdict|25|14|3|0|0|25|10359|862|
|14B|agent|25|11|1|8|0|25|10834|545|
|14B|controls|5|5|0|5|0|5|2017|30|
|14B|direct|25|12|1|7|0|25|10134|565|
|14B|raw|25|16|1|0|0|25|13204|755|
|14B|small|25|14|1|0|0|25|10887|767|
|14B|verdict|25|15|0|1|0|25|10359|715|

## Allowlisted test replay

Skipped patches are not executed. Only exact matches to trusted local code can pass.

|Model|Condition|Passed|Failed|Invalid|Skipped|
|---|---|---:|---:|---:|---:|
|0.5B|agent|0|25|0|0|
|0.5B|controls|5|0|0|0|
|0.5B|direct|0|25|0|0|
|0.5B|raw|0|25|0|0|
|0.5B|small|0|25|0|0|
|0.5B|verdict|0|0|20|5|
|1.5B|agent|0|25|0|0|
|1.5B|controls|5|0|0|0|
|1.5B|direct|0|25|0|0|
|1.5B|raw|0|25|0|0|
|1.5B|small|0|25|0|0|
|1.5B|verdict|0|18|3|4|
|14B|agent|12|8|1|4|
|14B|controls|5|0|0|0|
|14B|direct|13|7|1|4|
|14B|raw|17|0|1|7|
|14B|small|15|0|1|9|
|14B|verdict|16|1|0|8|
|3B|agent|0|0|25|0|
|3B|controls|0|0|5|0|
|3B|direct|0|0|25|0|
|3B|raw|0|0|16|9|
|3B|small|0|0|17|8|
|3B|verdict|1|0|19|5|
|7B|agent|15|6|1|3|
|7B|controls|5|0|0|0|
|7B|direct|16|6|0|3|
|7B|raw|15|0|4|6|
|7B|small|16|0|2|7|
|7B|verdict|17|0|3|5|
