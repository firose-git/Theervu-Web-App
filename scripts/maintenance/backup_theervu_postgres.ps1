<#
.SYNOPSIS
    Safe, non-destructive PostgreSQL logical backup script template for THEERVU.
    Never overwrites existing backups, never touches mehfil-db, never commits dumps.

.USAGE (Windows PowerShell 5.1)
    .\scripts\maintenance\backup_theervu_postgres.ps1 -DatabaseName theervu_dev -DbUser theervu_app -BackupDir C:\THEERVU_Backups
#>
param(
    [string]$DbHost = "127.0.0.1",
    [int]$DbPort = 5432,
    [string]$DatabaseName = "theervu_dev",
    [string]$DbUser = "theervu_app",
    [string]$BackupDir = ".\backups"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if ($DatabaseName -eq "mehfil-db") {
    throw "Refusing to access unrelated database 'mehfil-db'."
}

if (-not (Get-Command pg_dump -ErrorAction SilentlyContinue)) {
    throw "pg_dump is not installed or not on PATH."
}

New-Item -ItemType Directory -Force -Path $BackupDir | Out-Null
$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$outFile = Join-Path $BackupDir "$DatabaseName-backup-$timestamp.dump"

if (Test-Path $outFile) {
    throw "Backup file already exists; refusing to overwrite: $outFile"
}

Write-Host "Creating logical backup of '$DatabaseName' -> $outFile"
pg_dump -h $DbHost -p $DbPort -U $DbUser -F c -f $outFile $DatabaseName

if ($LASTEXITCODE -ne 0) {
    throw "pg_dump failed with exit code $LASTEXITCODE"
}

Write-Host "Backup completed successfully: $outFile"
