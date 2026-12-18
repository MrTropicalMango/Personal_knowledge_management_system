# Multi-source integration — v0.4.0-alpha candidate

The existing SQLite/FTS5 catalog, GUI and local adapters remain authoritative. New API adapters are standalone read-only acquisition tools; their snapshots are not yet wired into the catalog. Do not import the entire Zotero snapshot envelope into the existing list importer without normalization and filtering.

## Validation and roadmap

- Zotero connection and full inventory: successful owner-side smoke test.
- Google Drive: dependencies installed; desktop OAuth and live inventory pending.
- Instapaper: manual token authentication and seven unit tests passed on macOS; automatic Keychain lookup pending.
- Next: validate Drive OAuth and Instapaper Keychain, inventory articles and annotations, normalize snapshots into existing catalog, reconcile identities, then design MCP access.

Keep all snapshots, account IDs, tokens and OAuth files local. Use the macOS login Keychain, generic password service PKM-Zotero-Integration with the Zotero user ID as account, or PKM-Instapaper-Integration with account personal-access-token. Enter credentials using Keychain Access, not shell arguments. No DRM bypass or upstream mutations.

Run from repository root:
```sh
python -m unittest discover -s integrations -v
python integrations/pkm_zotero.py test --user YOUR_NUMERIC_ID
python integrations/inventory.py zotero --user YOUR_NUMERIC_ID --out data/raw/zotero_inventory.json
python integrations/pkm_instapaper.py test
python integrations/pkm_instapaper.py check-token
python -m pip install -r integrations/requirements.txt
python integrations/inventory.py drive --root YOUR_FOLDER_ID --client secrets/google_drive_client.json --out data/raw/drive_inventory.json
```
Drive uses metadata-only OAuth and requests consent per run. Shortcuts are recorded, not followed. Drive is not a transactional snapshot. Zotero checks library versions and pagination. API tests use synthetic data. No live credentials are needed for CI.
