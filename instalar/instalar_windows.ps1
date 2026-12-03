# Instala Anthropos en Windows y crea los accesos con ícono en el Escritorio y el menú Inicio.
# Usa «uv», que descarga Python por su cuenta: no hace falta Python ni permisos de administrador.
#   instalar_windows.bat          instala en %LOCALAPPDATA%\Programs\Anthropos (conserva datos\)
#   instalar_windows.bat --aqui   usa la carpeta actual sin copiarla
$ErrorActionPreference = "Stop"
$Name = "Anthropos"
$Src = $PSScriptRoot
if (-not (Test-Path (Join-Path $Src "app.py"))) { $Src = Split-Path -Parent $PSScriptRoot }
if ($args -contains "--aqui") { $App = $Src } else { $App = Join-Path $env:LOCALAPPDATA "Programs\Anthropos" }
Write-Host "== Instalador de $Name =="
Write-Host "Carpeta del programa: $App"

# 1. Copiar el programa (datos\ del usuario no se toca)
if ($App -ne $Src) {
  $py = Join-Path $App ".venv\Scripts\python.exe"
  if (Test-Path $py) { & $py (Join-Path $App "lanzador.py") --stop 2>$null | Out-Null }
  New-Item -ItemType Directory -Force -Path $App | Out-Null
  foreach ($i in "app.py","ui_protocol.py","ui_common.py","ui_reliability.py","ui_clasificacion.py","ui_normas.py","lanzador.py","pfk","marca","plantillas","instalar","README.md","requirements.txt","pyproject.toml",".streamlit") {
    $s = Join-Path $Src $i
    if (Test-Path $s) {
      $d = Join-Path $App $i
      if (Test-Path $d) { Remove-Item -Recurse -Force $d }
      Copy-Item -Recurse -Force $s $d
    }
  }
}
Set-Location $App

# 2. uv + Python + bibliotecas
$uv = (Get-Command uv -ErrorAction SilentlyContinue).Source
if (-not $uv) { $uv = Join-Path $env:USERPROFILE ".local\bin\uv.exe" }
if (-not (Test-Path $uv)) {
  Write-Host "Instalando uv (gestor de Python)..."
  powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex" | Out-Null
  $uv = Join-Path $env:USERPROFILE ".local\bin\uv.exe"
}
if (-not (Test-Path $uv)) { Write-Host "No se pudo instalar uv. Revisa la conexion a internet."; exit 1 }
Write-Host "Preparando Python y las bibliotecas (la primera vez tarda unos minutos)..."
& $uv venv --python 3.12 --allow-existing -q .venv
& $uv pip install -q --python .venv\Scripts\python.exe -r requirements.txt
if ($LASTEXITCODE -ne 0) { Write-Host "Fallo la instalacion de bibliotecas."; exit 1 }

# 3. Motor para exportar PDF y graficos
& .venv\Scripts\python.exe -c "from pfk.report import find_chrome; import sys; sys.exit(0 if find_chrome() else 1)" 2>$null
if ($LASTEXITCODE -ne 0) {
  Write-Host "Descargando el motor para exportar PDF y graficos..."
  & .venv\Scripts\plotly_get_chrome.exe -y | Out-Null
}

# 4. Accesos directos con icono
$W = New-Object -ComObject WScript.Shell
function New-Link($path, $args_, $desc) {
  $l = $W.CreateShortcut($path)
  $l.TargetPath = Join-Path $App ".venv\Scripts\pythonw.exe"
  $l.Arguments = $args_
  $l.WorkingDirectory = $App
  $l.IconLocation = (Join-Path $App "marca\icono.ico")
  $l.Description = $desc
  $l.Save()
}
$launcher = '"' + (Join-Path $App "lanzador.py") + '"'
$desk = [Environment]::GetFolderPath("Desktop")
New-Link (Join-Path $desk "Anthropos.lnk") $launcher $Name
$menu = Join-Path ([Environment]::GetFolderPath("Programs")) "Anthropos"
New-Item -ItemType Directory -Force -Path $menu | Out-Null
New-Link (Join-Path $menu "Anthropos.lnk") $launcher $Name
New-Link (Join-Path $menu "Detener el servidor de Anthropos.lnk") ($launcher + " --stop") "Detener el servidor local"

Write-Host ""
Write-Host "Listo. Abre $Name desde el icono del Escritorio o del menu Inicio."
Write-Host "Los datos se guardan en: $App\datos"
