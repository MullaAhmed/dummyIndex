# Scoped maintenance — limits

- The `append_ack` docstring says entries are never pruned (`drift_acks.py:73`). A verify prunes them with `drop_feature_acks` (`drift_acks.py:103`).
- `drift-ack --clear` removes the acknowledgements of every feature (`drift_ack.py:53`). It takes no feature filter.
