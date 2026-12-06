# Results: random-baseline

Tasks: 150 | Overall accuracy: **20.0%** | Unparseable answers: 0

| Family | easy | medium | hard | All |
|---|---|---|---|---|
| bar_compare | 30.0 | 60.0 | 20.0 | 36.7 |
| bar_max | 18.2 | 20.0 | 10.0 | 16.1 |
| line_peak | 30.0 | 10.0 | 11.1 | 17.2 |
| pie_largest | 30.0 | 20.0 | 10.0 | 20.0 |
| shape_count | 10.0 | 0.0 | 20.0 | 10.0 |

## Sample failures

| id | truth | model said |
|---|---|---|
| bar_max-easy-00000 | Kestrel | Delta |
| line_peak-easy-00002 | Mar | Jan |
| pie_largest-easy-00003 | Quartz | Kestrel |
| shape_count-easy-00004 | 1 | 8 |
| bar_max-medium-00005 | Maple | Raven |
| bar_compare-medium-00006 | yes | no |
| line_peak-medium-00007 | Apr | May |
| shape_count-medium-00009 | 4 | 5 |
| bar_max-hard-00010 | Fjord | Maple |
| bar_compare-hard-00011 | no | yes |
