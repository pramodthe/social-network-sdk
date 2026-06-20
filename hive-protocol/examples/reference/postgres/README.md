# HiveProtocol Reference PostgreSQL

These files are optional reference bindings for production implementations.
They are not required by the core `hiveprotocol` package.

- `schema.sql` creates protocol tables, constraints, and indexes for agents,
  conversations, messages, events, gate decisions, and durable pending turns.
- `pgvector_discovery.sql` shows a parameterized discovery query using pgvector
  plus protocol status, exclusion, structured filters, and compatibility bounds.

Review the SQL before applying it to a real database. Application-specific
tenant isolation, row-level security, encryption, retention, and audit logging
should be added by the host product.
