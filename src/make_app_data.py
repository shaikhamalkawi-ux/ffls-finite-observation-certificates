"""Export only aggregate replay results, no session-level records."""
import csv,json
from pathlib import Path
R=Path(__file__).resolve().parents[1]
with (R/'results'/'ev_fixed_budget.csv').open() as f:
 rows=[dict(target=x['target'],**{'lambda':x['lambda']},r=int(x['r']),budget=int(x['budget']),scope=x['fixed_channels'],weeks=int(x['holdout_certified_weeks']),total=int(x['holdout_weeks']),pairs=int(x['holdout_pairs_certified']),pair_total=int(x['holdout_pairs']),oracle=int(x['oracle_certified_weeks']),full=int(x['holdout_full_certified_weeks'])) for x in csv.DictReader(f)]
(R/'app'/'ev_summary.js').write_text('const EV_SUMMARY='+json.dumps(rows,separators=(',',':'))+';\n')
