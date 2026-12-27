# Run od19_sc_core tests on the private test DB (update + test-enable).
$ErrorActionPreference = 'Stop'
$env:PYTHONDONTWRITEBYTECODE = '1'
$Root    = 'C:\odoo-dev\odoo19'
$Python  = Join-Path $Root 'venv19\Scripts\python.exe'
$OdooBin = Join-Path $Root 'odoo-bin'
$Conf    = Join-Path $Root 'odoo.conf'
$DataDir = Join-Path $Root 'data'
$DB      = 'odoo19_t_trae_sc3'
$Module  = $env:SC_MODULE
if (-not $Module) { $Module = 'od19_sc_core' }
$Port    = 8091
$Log     = Join-Path $Root '_sc_test_run.log'

$addons = @(
    'C:\odoo-dev\odoo19\custom_addons',
    "$Root\addons",
    "$Root\odoo\addons",
    'C:\odoo-dev\odoo19\third_party\oca\contract',
    'C:\odoo-dev\odoo19\third_party\oca\account-financial-tools',
    'C:\odoo-dev\odoo19\third_party\oca\helpdesk',
    'C:\odoo-dev\odoo19\third_party\oca\server-backend',
    'C:\odoo-dev\odoo19\third_party\oca\server-tools',
    'C:\odoo-dev\odoo19\third_party\oca\server-ux',
    'C:\odoo-dev\odoo19\third_party\oca\product-attribute',
    'C:\odoo-dev\odoo19\third_party\oca\purchase-workflow',
    'C:\odoo-dev\odoo19\third_party\oca\stock-logistics-request',
    'C:\odoo-dev\odoo19\third_party\oca\reporting-engine',
    'C:\odoo-dev\odoo19\third_party\oca\knowledge',
    'C:\odoo-dev\odoo19\third_party\oca\website',
    'C:\odoo-dev\odoo19\third_party\oca\currency',
    'C:\odoo-dev\odoo19\third_party\oca\account-invoicing',
    'C:\odoo-dev\odoo19\third_party\oca\account-financial-reporting',
    'C:\odoo-dev\odoo19\third_party\oca\account-reconcile',
    'C:\odoo-dev\odoo19\third_party\oca\account-analytic',
    'C:\odoo-dev\odoo19\third_party\oca\mis-builder',
    'C:\odoo-dev\odoo19\third_party\oca\tier-validation',
    'C:\odoo-dev\odoo19\third_party\oca\sale-blanket',
    'C:\odoo-dev\odoo19\third_party\oca\sale-workflow',
    'C:\odoo-dev\odoo19\third_party\oca\l10n-thailand',
    'C:\odoo-dev\odoo19\third_party\oca\server-env'
) -join ','

$args = @(
    $OdooBin, '-c', $Conf,
    '-d', $DB,
    '--db-filter', "^$DB$",
    '--data-dir', $DataDir,
    '--http-port', $Port,
    '--addons-path', $addons,
    '-u', $Module,
    '--test-enable',
    '--test-tags', "/$Module",
    '--stop-after-init',
    '--logfile', $Log,
    '--no-http'
)
Write-Host ("> " + $Python + " " + ($args -join ' '))
& $Python @args
$code = $LASTEXITCODE
Write-Host ("exit code = " + $code)
exit $code
