$ErrorActionPreference = 'Stop'
$container = 'kursach-v11-local'
$image = 'mcr.microsoft.com/mssql/server:2022-latest'
$project = $PSScriptRoot
$settingsFile = Join-Path $project '.env'
$deps = Join-Path $project '.venv/linux'

if (!(Test-Path -LiteralPath (Join-Path $deps 'django'))) {
    throw 'The prepared Linux Python dependencies are missing from .venv/linux.'
}

docker info --format '{{.OSType}}' 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) {
    $dockerDesktop = Join-Path $env:LOCALAPPDATA 'Programs/DockerDesktop/Docker Desktop.exe'
    if (Test-Path -LiteralPath $dockerDesktop) {
        Start-Process -FilePath $dockerDesktop -WindowStyle Hidden
    } else {
        docker desktop start --detach
    }
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        Start-Sleep -Seconds 2
        docker info --format '{{.OSType}}' 2>$null | Out-Null
        if ($LASTEXITCODE -eq 0) { break }
    }
    if ($LASTEXITCODE -ne 0) { throw 'Docker Desktop did not become ready.' }
}

if (!(Test-Path -LiteralPath $settingsFile)) {
    [IO.File]::WriteAllLines($settingsFile, @(
        ('MSSQL_SA_PASSWORD=' + [guid]::NewGuid().ToString('N') + 'Zx7!')
        ('DJANGO_SECRET_KEY=' + [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N'))
    ))
}

docker container inspect $container *> $null
if ($LASTEXITCODE -ne 0) {
    docker network inspect kursach-v11-network *> $null
    if ($LASTEXITCODE -ne 0) {
        docker network create kursach-v11-network | Out-Null
        if ($LASTEXITCODE -ne 0) { throw 'Could not create the local network.' }
    }

    docker create --network kursach-v11-network --name $container --init --env-file $settingsFile `
        -e ACCEPT_EULA=Y -e MSSQL_PID=Developer `
        --publish 127.0.0.1:8000:8000 `
        --mount "type=bind,source=$project,target=/app,readonly" `
        --mount 'type=volume,source=kursach-v11-data,target=/var/opt/mssql' `
        --workdir /app --entrypoint /bin/bash $image /app/docker/local-start.sh | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Could not create the local container.' }
}

docker start $container | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Could not start the local container.' }

for ($attempt = 0; $attempt -lt 60; $attempt++) {
    try {
        $response = Invoke-WebRequest 'http://127.0.0.1:8000/' -UseBasicParsing -TimeoutSec 2
        if ($response.StatusCode -eq 200) {
            Write-Output 'Ready: http://127.0.0.1:8000/'
            exit 0
        }
    } catch {
        if ((docker inspect --format '{{.State.Running}}' $container) -ne 'true') { break }
    }
    Start-Sleep -Seconds 2
}

docker logs --tail 35 $container
throw 'The local application did not become ready.'
