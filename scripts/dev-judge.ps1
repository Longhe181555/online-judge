<#
Build and run the judge for local development.

Usage (PowerShell):
  # If you have the judge-server repo checked out next to this repo:
  .\scripts\dev-judge.ps1

  # If you don't have the judge-server checkout, the script will skip building
  # the judge image and just run `docker compose up` using the prebuilt image.

This script will:
  - If ../judge-server exists: build a local image tagged `dmoj/judge-tier2:latest`
    from ../judge-server/.docker/tier2/Dockerfile (so the main compose can use
    the same image name and pick it up locally).
  - Bring up the compose stack (with `--build` to be safe).

Notes:
  - Building the judge image can be slow (it downloads big runtime images).
  - On Windows, file-mounting performance can be poor; prefer building an image
    if you plan on running many tests.
#>

Param()

Write-Host "Starting dev judge helper..."

$base = Split-Path -Parent $MyInvocation.MyCommand.Path
$judgePath = Join-Path $base "..\judge-server"

if (Test-Path $judgePath) {
    Write-Host "Found ../judge-server at $judgePath — building local judge image..."
    $dockerfile = Join-Path $judgePath ".docker\tier2\Dockerfile"
    if (-Not (Test-Path $dockerfile)) {
        Write-Warning "Dockerfile not found at $dockerfile — skipping build"
    } else {
        # Build image with the same tag used by compose so docker-compose will
        # pick the local image instead of pulling.
        $tag = "dmoj/judge-tier2:latest"
        Write-Host "Running: docker build -f $dockerfile -t $tag $judgePath"
        docker build -f $dockerfile -t $tag $judgePath
        if ($LASTEXITCODE -ne 0) {
            Write-Error "docker build failed (exit $LASTEXITCODE). Aborting."
            exit $LASTEXITCODE
        }
    }
} else {
    Write-Host "No ../judge-server found — using prebuilt judge image from registry."
}

Write-Host "Bringing up the docker-compose stack (this may build images)..."
docker compose up -d --build

if ($LASTEXITCODE -ne 0) {
    Write-Error "docker compose up failed (exit $LASTEXITCODE)."
    exit $LASTEXITCODE
}

Write-Host "Done. Use 'docker compose ps' and 'docker compose logs -f judge-server' to inspect." 
