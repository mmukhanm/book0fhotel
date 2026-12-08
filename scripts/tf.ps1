<#
Terraform wrapper: authenticates as sa-terraform and keeps keys outside the repository.
  .\scripts\tf.ps1 bootstrap apply          # once: creates the state bucket
  .\scripts\tf.ps1 prod plan
  .\scripts\tf.ps1 prod apply
  .\scripts\tf.ps1 prod destroy
#>
param(
  [Parameter(Mandatory)][ValidateSet('bootstrap', 'dev', 'prod')][string]$Env,
  [Parameter(Mandatory, ValueFromRemainingArguments)][string[]]$TfArgs
)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$keys = Join-Path $env:USERPROFILE '.yc-keys'
$yc = Join-Path $env:USERPROFILE 'yandex-cloud\bin\yc.exe'

$env:TF_CLI_CONFIG_FILE = Join-Path $root 'terraform\terraform.rc'
$env:YC_SERVICE_ACCOUNT_KEY_FILE = Join-Path $keys 'sa-terraform.json'
$env:TF_VAR_cloud_id = (& $yc config get cloud-id)
$env:TF_VAR_folder_id = (& $yc config get folder-id)

$dir = if ($Env -eq 'bootstrap') { "$root\terraform\bootstrap" } else { "$root\terraform\environments\$Env" }
$stateFile = Join-Path $keys 'tf-backend.json'

if ($Env -ne 'bootstrap') {
  $s = Get-Content $stateFile -Raw | ConvertFrom-Json
  $env:AWS_ACCESS_KEY_ID = $s.access_key
  $env:AWS_SECRET_ACCESS_KEY = $s.secret_key
  $env:TF_VAR_storage_access_key = $s.access_key
  $env:TF_VAR_storage_secret_key = $s.secret_key
  terraform "-chdir=$dir" init -input=false "-backend-config=bucket=$($s.bucket)"
} else {
  terraform "-chdir=$dir" init -input=false
}
if ($LASTEXITCODE) { exit $LASTEXITCODE }

terraform "-chdir=$dir" @TfArgs
if ($LASTEXITCODE) { exit $LASTEXITCODE }

if ($Env -eq 'bootstrap' -and $TfArgs[0] -eq 'apply') {
  @{
    bucket     = (terraform "-chdir=$dir" output -raw state_bucket)
    access_key = (terraform "-chdir=$dir" output -raw access_key)
    secret_key = (terraform "-chdir=$dir" output -raw secret_key)
  } | ConvertTo-Json | Set-Content -Encoding ascii $stateFile
}
