import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from reconcile import inspect


def make_example(ledger, provider):
    if ledger.exists() or provider.exists():
        raise FileExistsError("Example requires two new database paths")
    with closing(sqlite3.connect(ledger)) as db, db:
        db.executescript('''
            CREATE TABLE payments(id TEXT PRIMARY KEY, digest TEXT, entity TEXT,
                                  amount INTEGER, beneficiary TEXT, state TEXT, revision INTEGER);
            CREATE TABLE journal(payment_id TEXT, account TEXT, amount INTEGER,
                                 PRIMARY KEY(payment_id, account));
            INSERT INTO payments VALUES ('example-1', 'example-digest', 'Example',
                                         12500, 'Synthetic beneficiary', 'Settled', 1);
            INSERT INTO journal VALUES ('example-1', 'payables', 12500),
                                       ('example-1', 'cash', -12500);
        ''')
    with closing(sqlite3.connect(provider)) as db, db:
        db.executescript('''
            CREATE TABLE instructions(id TEXT PRIMARY KEY, digest TEXT, entity TEXT,
                                      amount INTEGER, beneficiary TEXT);
            INSERT INTO instructions VALUES ('example-1', 'example-digest', 'Example',
                                             12500, 'Synthetic beneficiary');
        ''')


class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.ledger, self.provider = root / 'ledger.sqlite', root / 'provider.sqlite'
        make_example(self.ledger, self.provider)

    def test_read_only_and_reconciled(self):
        before = self.ledger.read_bytes(), self.provider.read_bytes()
        report = inspect(self.ledger, self.provider)
        self.assertTrue(report['controls_pass'])
        self.assertEqual(report['states'], {'Settled': 1})
        self.assertEqual(before, (self.ledger.read_bytes(), self.provider.read_bytes()))

    def test_detects_posting_imbalance(self):
        with closing(sqlite3.connect(self.ledger)) as db, db:
            db.execute("UPDATE journal SET amount=amount+1 WHERE account='cash'")
        report = inspect(self.ledger, self.provider)
        self.assertFalse(report['controls_pass'])
        self.assertEqual(report['imbalanced_journal_ids'], ['example-1'])

    def test_provider_mismatch(self):
        with closing(sqlite3.connect(self.provider)) as db, db:
            db.execute("UPDATE instructions SET amount=amount+1")
        report = inspect(self.ledger, self.provider)
        self.assertFalse(report['controls_pass'])
        self.assertFalse(report['provider_matches_all_settled_instructions'])


if __name__ == '__main__':
    if sys.argv[1:] == ['--example']:
        make_example(Path('example-ledger.sqlite'), Path('example-provider.sqlite'))
    else:
        unittest.main()
