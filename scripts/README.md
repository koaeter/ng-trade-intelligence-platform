# Development Scripts

Reusable project maintenance and development scripts will live here as implementation grows.

## Nigerian source registry seed

Run `python scripts/seed_nigerian_source_registry.py` after applying migrations to seed the initial Nigerian jurisdiction, authorities, official endpoints, source registrations, and document metadata.

The seed is repeatable and refuses to silently overwrite an existing record that differs from the controlled seed. It does not download source content, verify endpoints, or publish regulatory knowledge. New endpoints start as `UNVERIFIED`; sources start as `DISCOVERED`.
