# Scoped maintenance

Resume feature maintenance and record explicit drift acknowledgements.

`dummyindex/context/cli/maintain.py` plans, starts, advances and resumes the maintenance units from `dummyindex/context/domains/fleet.py`. Its `stamp` verb verifies one feature. A finished unit does not move the index anchor.

`dummyindex/context/cli/drift_ack.py` records, lists and clears acknowledgements. `dummyindex/context/domains/drift_acks.py` keeps each one in the committed `.context/drift-acks.json`. An edit to the file ends its acknowledgement. A verify of the feature drops them. Tests: `test_drift_ack_clear_cli.py`, `test_first_verify_ack_exit.py`, `test_drift_acks_committed.py`.

The Stop gate links maintenance to the paths changed in the session. See `dummyindex/context/reconcile_gate.py`.
