"""Cross-check Figures 1–3 against the bundled snapshots and example.
Requires the application's Python packages. No network calls are made.
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from backend.guides import compare_rule_sets, extract_submission_rules, fetch_official_guideline


def check():
    trace = json.loads((HERE / 'fig2_evidence.json').read_text(encoding='utf8'))
    rules = {}
    for venue, recorded in trace['source_snapshots'].items():
        snap = fetch_official_guideline(venue, refresh=False)
        for key in ('retrieved_at', 'url', 'sha256'):
            assert snap[key] == recorded[key], (venue, key, 'Snapshot updated; review figure.')
        rules[venue] = extract_submission_rules(snap, trace['stage'], trace['paper_type'])
        assert all(rule['status'] != 'UNKNOWN' for rule in rules[venue]), venue
    for pair, reference in trace['pairs'].items():
        source, target = pair.split(' -> ')
        rows = compare_rule_sets(rules[source], rules[target], 'main.tex')
        actual = [{key: row[key] for key in ('rule_id', 'kind', 'from', 'to', 'files')} for row in rows]
        assert actual == reference, (pair, 'Rule comparison changed; review Figure 2.')
        print(pair, [(r['rule_id'], r['kind']) for r in actual])
    for venue in ('plosone', 'ploscomp'):
        assert any(rule['parameters'].get('max_words') == 300 for rule in rules[venue])
    evr = json.loads((HERE / 'fig3_evidence.json').read_text(encoding='utf8'))
    example = (HERE.parent / 'templates' / 'main.tex').read_bytes()
    # Git checkouts can convert LF to CRLF on Windows.
    normalized = example.replace(b'\r\n', b'\n')
    assert evr['input_sha256'] in {
        hashlib.sha256(data).hexdigest()
        for data in (normalized, normalized.replace(b'\n', b'\r\n'))
    }, 'Example changed; review Figure 3.'
    assert evr['command'].encode() in example
    print('Figure sources agree with the packaged snapshots and example. No compilation performed.')


if __name__ == '__main__':
    check()

