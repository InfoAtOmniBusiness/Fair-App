# Independent PostgreSQL runtime acceptance

Verified on December 10, 2026 at 9:46 p.m. Eastern against Fair base ecdd53256e5aa5f4ba18c7738882401dc05983aa.

The unchanged author harness passed all43 assertions on PostgreSQL16.16. The independent reviewer then restarted the owned PostgreSQL server and passed10 additional assertions. Account anonymization, token rejection, per-account data isolation and the other account's retained data survived that orderly server restart.

The historical author README and original receipts remain byte-for-byte intact. Their UNEXECUTED labels describe the original author checkpoint. The independent execution and cleanup receipts in independent-pg16/ establish the current result.

Complete review: [FAIR-POSTGRES-ACCEPTANCE.txt](independent-pg16/FAIR-POSTGRES-ACCEPTANCE.txt).

Machine-readable result: [independent-result.json](independent-pg16/independent-evidence/independent-result.json).

The run used synthetic data, a private Unix socket, blocked IPv4/IPv6 socket creation, pinned dependencies and bounded resources. The owned cluster was stopped and removed. No application source changed and no production deployment occurred.

Crash durability, concurrent-write behavior, production HTTP, physical-device/native validation and verified retailer ingestion remain outside this acceptance. These are not new blockers introduced by this packet.
