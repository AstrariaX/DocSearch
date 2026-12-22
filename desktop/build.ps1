param([switch]$CompileOnly)
$ErrorActionPreference='Stop'
$src=$PSScriptRoot
$repo=Split-Path $src
$dest=Join-Path $repo 'outputs\DocSearch'
if (!$CompileOnly) {
    & "$repo\.venv\Scripts\python.exe" "$src\bundle.py"
    if ($LASTEXITCODE) {throw 'Runtime build failed'}
}
[void][IO.Directory]::CreateDirectory($dest)
$fx="$env:windir\Microsoft.NET\Framework64\v4.0.30319"
& "$fx\csc.exe" /nologo /target:winexe /platform:x64 /optimize+ /codepage:65001 "/win32icon:$src\app.ico" "/out:$dest\DocSearch.exe" "/resource:$src\shell.xaml,shell.xaml" "/r:$fx\WPF\WindowsBase.dll" "/r:$fx\WPF\PresentationCore.dll" "/r:$fx\WPF\PresentationFramework.dll" /r:System.Xaml.dll /r:System.Net.Http.dll /r:System.Web.Extensions.dll /r:System.Security.dll "$src\*.cs"
if ($LASTEXITCODE) {throw 'Compilation failed'}
