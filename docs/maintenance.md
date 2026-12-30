# Local maintenance and accounting

## Back up before upgrades

Stop incompatible/older agents before migrating a database. Back up with the SQLite online backup API rather than copying the main database file while writes may be occurring:

```sh
agentbridge-admin backup coordination.db backup.db
```

This creates a new file, refuses to overwrite any existing destination, and verifies it using SQLite quick_check. Backups contain the same potentially sensitive content as the original. On POSIX the destination is created owner-only; on other systems use local ACLs. Work in trusted directories. To restore, stop all agents, preserve the original database and sidecar files, and point all clients to a verified backup copy. A restored database may contain expired leases and must not be used concurrently with the original. Reconcile any external side effects manually.

## Usage imports

Record actual token counts obtained from provider exports or local model telemetry. Normalize them to a JSON array of records with `id`, `agent`, `source`, `input_tokens`, and `output_tokens`. IDs identify individual events within a stable source namespace. Source labels distinguish observed provider exports from synthetic samples.

```sh
agentbridge-admin import-usage --db coordination.db < usage.json
agentbridge --db coordination.db usage
```

Import is transactional and deduplicated on source + event ID; conflicting counts for the same ID roll back the full import. The input limit is 1 MiB / 1000 records. The example in the repository is fictional. There is no automatic provider metering, inferred cache accounting or cost calculation. Do not duplicate previously manually recorded usage. Keep exports local, review for sensitive content and import only normalized counts, not prompts.

## Diagnostics

`agentbridge-admin doctor` reports basic Python/SQLite versions and executable presence, not provider configuration or compatibility. No provider is invoked. Use the local regression suite and a disposable, explicitly authorized environment to test real provider interactions.
