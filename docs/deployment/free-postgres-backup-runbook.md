# Free Render Postgres export and recovery runbook

This runbook applies to the short-lived staging database
`ng-trade-intelligence-staging-db`. Its current Render resource ID and expiry
are tracked in the deployment handover, not in this reusable procedure.

## Why this is required

Render Free Postgres expires 30 days after creation. It has no managed backups
or point-in-time recovery. After expiry, it becomes inaccessible; Render's
documented grace period is 14 days to upgrade before deletion. Do not rely on
the grace period as a backup plan.

The staging database is currently small (approximately 10 MB) and contains
registry/catalogue metadata. It has no persisted source artifacts, document
versions or extraction runs at the time this runbook was written. Export it
anyway so the schema, migrations and seeded catalogue can be recovered.

## Before exporting

1. Open the database in the Render Dashboard.
2. Open **Connect** and copy the **External Database URL**. Do not use the
   internal URL from a local computer.
3. Do not paste the URL into chat, GitHub, a ticket, a shared document, or a
   command committed to the repository. It contains the database password.
4. Install PostgreSQL 18 client tools on the computer performing the export.
   The database currently runs PostgreSQL 18. Use the matching major version
   of `pg_dump`.
5. Create a private local backup folder with sufficient free space. Prefer a
   device or volume protected by BitLocker/device encryption.

External connections require TLS. The commands below force
`sslmode=require`.

## Export from Windows PowerShell

The following commands prompt for the external URL using a hidden secure
input, keep its password out of the command-line arguments, and create a
PostgreSQL custom-format dump.

```powershell
$backupDir = Join-Path $HOME "Documents\TradeIntelligenceBackups"
New-Item -ItemType Directory -Force -Path $backupDir | Out-Null
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$backupFile = Join-Path $backupDir "ng-trade-intelligence-staging-$stamp.dump"

$secureUrl = Read-Host "Paste the Render EXTERNAL database URL" -AsSecureString
$connectionUrl = [System.Net.NetworkCredential]::new("", $secureUrl).Password
$dbUri = [Uri]$connectionUrl
$credentials = $dbUri.UserInfo.Split(":", 2)

if ($dbUri.Scheme -notin @("postgres", "postgresql") -or $credentials.Count -ne 2) {
    throw "The supplied value is not a valid PostgreSQL connection URL."
}

$env:PGHOST = $dbUri.Host
$env:PGPORT = [string]$dbUri.Port
$env:PGUSER = [Uri]::UnescapeDataString($credentials[0])
$env:PGPASSWORD = [Uri]::UnescapeDataString($credentials[1])
$env:PGDATABASE = [Uri]::UnescapeDataString($dbUri.AbsolutePath.TrimStart("/"))
$env:PGSSLMODE = "require"

try {
    pg_dump --format=custom --no-owner --no-acl --file="$backupFile"
    if ($LASTEXITCODE -ne 0) {
        throw "pg_dump failed with exit code $LASTEXITCODE"
    }

    if (!(Test-Path $backupFile) -or (Get-Item $backupFile).Length -eq 0) {
        throw "The backup file is missing or empty."
    }

    pg_restore --list "$backupFile" | Out-File "$backupFile.toc.txt"
    if ($LASTEXITCODE -ne 0) {
        throw "pg_restore could not read the dump archive."
    }

    Get-FileHash -Algorithm SHA256 "$backupFile"
    Get-Item "$backupFile" | Select-Object FullName, Length, LastWriteTime
}
finally {
    Remove-Item Env:PGHOST, Env:PGPORT, Env:PGUSER, Env:PGPASSWORD, Env:PGDATABASE, Env:PGSSLMODE -ErrorAction SilentlyContinue
    $connectionUrl = $null
    $secureUrl = $null
    $dbUri = $null
    $credentials = $null
}
```

If PowerShell reports that `pg_dump` or `pg_restore` is not recognized,
install PostgreSQL 18 command-line tools or add their `bin` directory to the
current PowerShell process's PATH. Do not downgrade the client to an older
major version.

## Protect and retain the export

1. Keep the dump on a private, encrypted device or volume.
2. Prefer an AES-256 encrypted 7-Zip archive with file-name encryption. Use a
   strong, unique archive password and keep that password separately from the
   archive.
3. Verify that the encrypted archive opens and contains the dump before
   deleting any unencrypted copy.
4. Keep the SHA-256 hash and table-of-contents text beside the protected backup.
   Do not publish the dump, connection URL, or archive password.
5. Keep at least two protected copies in separate locations if the data becomes
   important. Do not use a public GitHub repository or an unencrypted object
   bucket as a backup destination.

## Restore rehearsal

A successful `pg_dump` and `pg_restore --list` prove that the archive can be
read, but they do not prove that it can be restored. Before treating this as a
recovery-ready backup:

1. Create an isolated PostgreSQL 18 database that contains no important data.
2. Restore the archive into that empty database with `pg_restore`, using
   `--no-owner --no-acl`. Never test with `--clean` against a database that
   contains data you need.
3. Verify the Alembic revision, key table counts and application read-only
   endpoints against the restored copy.
4. Record the restore result and the dump's SHA-256 hash.

Do not restore into the live staging database as a test. A future migration or
recovery should use a separate target and an explicit cutover plan.

## Current staging snapshot (2026-12-21)

A read-only inspection found:

- PostgreSQL: 18.7
- Alembic revision: `0047`
- Database size: approximately 10 MB
- Source registry rows: 10
- Document registry rows: 10
- Source artifacts: 0
- Document versions: 0
- Extraction runs: 0

These are point-in-time observations, not guarantees about later database
contents. Recheck before exporting and record the actual result.

## Completion criteria

The backup task is complete only when all of the following are true:

- [ ] A non-empty custom-format dump exists outside Render.
- [ ] `pg_restore --list` successfully reads the dump.
- [ ] The SHA-256 hash is recorded.
- [ ] An encrypted copy has been verified.
- [ ] A restore rehearsal into an isolated PostgreSQL 18 database succeeds.
- [ ] The restored schema and expected data have been checked.

Keep the Render database until the export is verified and the replacement or
recovery plan is confirmed. Do not upgrade, delete, or otherwise change the
database as part of this procedure without an explicit decision.
