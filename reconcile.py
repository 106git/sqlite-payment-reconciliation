"""Read-only local diagnostics for synthetic reference databases, not a staff API."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3


def inspect(path, bank_path=None):
    path = Path(path).resolve()
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as db:
        db.row_factory = sqlite3.Row
        integrity = db.execute('PRAGMA integrity_check').fetchone()[0]
        states = dict(db.execute('SELECT state,count(*) FROM payments GROUP BY state'))
        unsettled = [dict(row) for row in db.execute("SELECT id,entity,state,revision FROM payments WHERE state!='Settled' ORDER BY id")]
        imbalanced = [row[0] for row in db.execute('SELECT payment_id FROM journal GROUP BY payment_id HAVING sum(amount)!=0 OR count(*)!=2')]
        journal = {row['payment_id']: row['amount'] for row in db.execute("SELECT payment_id,amount FROM journal WHERE account='payables'")}
        settled = {row['id']: (row['digest'], row['entity'], row['amount'], row['beneficiary']) for row in db.execute("SELECT * FROM payments WHERE state='Settled'")}
        journal_matches = journal == {key: value[2] for key, value in settled.items()}
        summary = {'integrity': integrity, 'states': states, 'unsettled': unsettled,
                   'imbalanced_journal_ids': imbalanced, 'journal_matches_settled_payments': journal_matches}
    if bank_path is not None:
        with closing(sqlite3.connect(Path(bank_path).resolve().as_uri() + '?mode=ro', uri=True)) as db:
            external = {r[0]: r[1:] for r in db.execute('SELECT id,digest,entity,amount,beneficiary FROM instructions')}
        summary['provider_matches_all_settled_instructions'] = external == settled
        summary['provider_unmatched_ids'] = sorted(set(external) ^ set(settled))
    summary['controls_pass'] = integrity == 'ok' and not imbalanced and journal_matches and summary.get('provider_matches_all_settled_instructions', True)
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--db', type=Path, required=True)
    parser.add_argument('--bank-db', type=Path)
    args = parser.parse_args()
    result = inspect(args.db, args.bank_db)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['controls_pass'] else 1)


if __name__ == '__main__':
    main()
