# SQLite payment reconciliation

Inspect a local payment ledger for SQLite integrity errors, unbalanced journal postings and discrepancies between settlement and simulated provider records. Output is JSON and the command exits 1 when a control fails. Python 3.11+ with SQLite is sufficient.

```sh
python -m unittest -v
python test_reconcile.py --example
python reconcile.py --db example-ledger.sqlite --bank-db example-provider.sqlite
```

The supplied example uses generated records. The command opens existing databases read-only. It expects the payment, journal and optional provider schemas in the example. It is intended for a stable pair of database snapshots because app and provider reads can otherwise observe different moments. It assumes the parent schema's unique journal accounts and instruction IDs. The output includes local record identifiers, so keep real outputs within their existing access boundary.

Extracted from a synthetic finance operations reference implementation by 106git.
