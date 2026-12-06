# Results: gemini-3.5-flash-lite

Tasks: 150 | Overall accuracy: **88.0%** | Unparseable answers: 0

| Family | easy | medium | hard | All |
|---|---|---|---|---|
| bar_compare | 100.0 | 90.0 | 100.0 | 96.7 |
| bar_max | 100.0 | 100.0 | 100.0 | 100.0 |
| line_peak | 100.0 | 100.0 | 100.0 | 100.0 |
| pie_largest | 100.0 | 100.0 | 70.0 | 90.0 |
| shape_count | 60.0 | 80.0 | 20.0 | 53.3 |

## Sample failures

| id | truth | model said |
|---|---|---|
| shape_count-hard-00014 | 12 | 11 |
| shape_count-hard-00029 | 9 | 7 |
| shape_count-easy-00034 | 3 | 4 |
| shape_count-medium-00039 | 5 | 6 |
| shape_count-hard-00044 | 9 | 10 |
| pie_largest-hard-00058 | Garnet | Harbor |
| shape_count-hard-00059 | 12 | 10 |
| shape_count-easy-00064 | 3 | 4 |
| shape_count-hard-00089 | 14 | 13 |
| shape_count-easy-00094 | 4 | 5 |
