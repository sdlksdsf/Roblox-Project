#!/usr/bin/env python3
"""Generate the v3 local-only Windows launcher from the user's proven MCP payload.

Secrets are read from .arena/direct-bridge/config.json and written only to the
ignored output launcher. The generated PowerShell makes no outbound relay calls:
Arena access is performed by the authenticated preview browser tab.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import subprocess
import textwrap
from pathlib import Path


LOCAL_TRANSPORT = r'''
# ------------------------------------------- authenticated localhost transport
# PowerShell never calls the public relay. The Arena preview browser tab does.
$relayOrigin = ([Uri]$RelayUrl).GetLeftPart([UriPartial]::Authority)
$bridgePageUrl = "$relayOrigin/bridge"
$script:relayRegistered = $false
$script:lastBrowserContact = $null
$registration = @{
    session_id  = $sessionId
    machine     = "PowerShell-Local-v3"
    launcher    = "arena_direct_local.ps1"
    init_raw    = (@{ result = @{ serverInfo = @{ name = "ArenaDirectLocal"; version = $PIPELINE_VERSION } } } | ConvertTo-Json -Depth 8 -Compress)
    tools_raw   = (@{ result = @{ tools = $tools } } | ConvertTo-Json -Depth 10 -Compress)
    studios_raw = (@{ result = @{ structuredContent = @{ studios = @(@{ studio_id = $sessionId; name = "Windows local Studio bridge"; place_id = 0; game_id = 0 }) } } } | ConvertTo-Json -Depth 10 -Compress)
}

function Add-LocalCors {
    param($Response)
    $Response.AppendHeader("Access-Control-Allow-Origin", $relayOrigin)
    $Response.AppendHeader("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
    $Response.AppendHeader("Access-Control-Allow-Headers", "Content-Type, X-Arena-Local-Key")
    $Response.AppendHeader("Access-Control-Allow-Private-Network", "true")
    $Response.AppendHeader("Vary", "Origin")
    $Response.AppendHeader("Cache-Control", "no-store")
    $Response.AppendHeader("X-Content-Type-Options", "nosniff")
}

function Write-LocalEmpty {
    param($Context, [int]$StatusCode)
    $response = $Context.Response
    Add-LocalCors -Response $response
    $response.StatusCode = $StatusCode
    $response.ContentLength64 = 0
    $response.Close()
}

function Write-LocalJson {
    param($Context, [int]$StatusCode, $Value)
    $json = $Value | ConvertTo-Json -Depth 20 -Compress
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($json)
    $response = $Context.Response
    Add-LocalCors -Response $response
    $response.StatusCode = $StatusCode
    $response.ContentType = "application/json; charset=utf-8"
    $response.ContentLength64 = $bytes.Length
    $response.OutputStream.Write($bytes, 0, $bytes.Length)
    $response.Close()
}

function Read-LocalBody {
    param($Request)
    $reader = New-Object System.IO.StreamReader($Request.InputStream, $Request.ContentEncoding)
    try { return $reader.ReadToEnd() } finally { $reader.Dispose() }
}

function Handle-LocalRequest {
    param($Context)
    $request = $Context.Request
    $origin = [string]$request.Headers["Origin"]
    if ($origin -ne $relayOrigin) {
        Write-LocalJson -Context $Context -StatusCode 403 -Value @{ ok = $false; error = "Wrong browser origin. Open the bridge through the Arena live preview." }
        return
    }
    if ($request.HttpMethod -eq "OPTIONS") {
        Write-LocalEmpty -Context $Context -StatusCode 204
        return
    }

    $path = $request.Url.AbsolutePath.TrimEnd('/')
    if ($path -eq "/bootstrap") {
        if ($request.HttpMethod -ne "POST") {
            Write-LocalJson -Context $Context -StatusCode 405 -Value @{ ok = $false; error = "Bootstrap requires POST" }
            return
        }
        $script:lastBrowserContact = Get-Date
        Write-Log "Arena preview tab authenticated with the local launcher." "Green"
        Write-LocalJson -Context $Context -StatusCode 200 -Value @{
            ok          = $true
            bridge_key  = $BridgeKey
            local_key   = $LocalKey
            session_id  = $sessionId
            studio_id   = $script:studioId
            studio_mcp  = [bool]$script:mcpOk
            registration = $registration
        }
        return
    }

    $providedKey = [string]$request.Headers["X-Arena-Local-Key"]
    if (-not [string]::Equals($providedKey, $LocalKey, [System.StringComparison]::Ordinal)) {
        Write-LocalJson -Context $Context -StatusCode 403 -Value @{ ok = $false; error = "Invalid local bridge key" }
        return
    }
    $script:lastBrowserContact = Get-Date

    if ($path -eq "/health") {
        Write-LocalJson -Context $Context -StatusCode 200 -Value @{ ok = $true; studio_mcp = [bool]$script:mcpOk; registered = $script:relayRegistered }
        return
    }

    if ($path -eq "/status") {
        if ($request.HttpMethod -ne "POST") {
            Write-LocalJson -Context $Context -StatusCode 405 -Value @{ ok = $false; error = "Status requires POST" }
            return
        }
        $statusBody = (Read-LocalBody -Request $request) | ConvertFrom-Json
        if ($statusBody.state -eq "registered") {
            if (-not $script:relayRegistered) {
                Write-Log "Arena registration CONFIRMED. Direct Studio communication is ready." "Green"
                Write-Host ""
                Write-Host "  CONNECTED TO ARENA - keep this CMD and the browser bridge tab open." -ForegroundColor Green
                Write-Host ""
            }
            $script:relayRegistered = $true
        }
        Write-LocalJson -Context $Context -StatusCode 200 -Value @{
            ok = $true; studio_id = $script:studioId; studio_mcp = [bool]$script:mcpOk
            tool_count = @($tools).Count; registered = $script:relayRegistered
        }
        return
    }

    if ($path -ne "/call") {
        Write-LocalJson -Context $Context -StatusCode 404 -Value @{ ok = $false; error = "Unknown local endpoint" }
        return
    }
    if ($request.HttpMethod -ne "POST") {
        Write-LocalJson -Context $Context -StatusCode 405 -Value @{ ok = $false; error = "Tool calls require POST" }
        return
    }

    $call = (Read-LocalBody -Request $request) | ConvertFrom-Json
    $name = [string]$call.name
    $argsIn = $call.arguments
    if ($null -eq $argsIn) { $argsIn = @{} }
    Write-Log ("Arena -> Studio: " + $name) "DarkGray"
    $text = '{"error":"no result"}'
    switch ($name) {
        "save_bridge_file" {
            $outPath = Join-Path $BridgeOutDir "ArenaStudioBridge.lua"
            [System.IO.File]::WriteAllText($outPath, (Get-BridgeLua), (New-Object System.Text.UTF8Encoding($false)))
            $text = (@{ ok = $true; path = $outPath } | ConvertTo-Json -Compress)
        }
        "read_pipeline_log" {
            $n = 60
            if ($argsIn -and $argsIn.lines) { $n = [int]$argsIn.lines }
            $take = @($script:logLines)
            if ($take.Count -gt $n) { $take = $take[($take.Count - $n)..($take.Count - 1)] }
            $text = ($take -join "`n")
        }
        "restart_studio_mcp" {
            try { if ($script:studio -and -not $script:studio.HasExited) { $script:studio.Kill() } } catch { }
            $script:studioId = $null
            $script:studio = Start-StudioMcp
            $script:mcpOk = $false
            if ($script:studio) { $script:mcpOk = Connect-Studio }
            if ($script:mcpOk) { [void](Resolve-StudioId -Attempts 3 -DelayMs 800) }
            Write-Log ("Studio MCP restart handshake=" + $script:mcpOk) "DarkCyan"
            $text = (@{ restarted = $true; handshake = $script:mcpOk } | ConvertTo-Json -Compress)
        }
        "relay_diagnose" {
            $text = (@{
                version = $PIPELINE_VERSION; transport = "authenticated-preview-browser-plus-localhost"
                session_id = $sessionId; studio_mcp = [bool]$script:mcpOk; studio_id = $script:studioId
                mcp_bat = $mcpBat; exists = (Test-Path $mcpBat); local_port = $LocalPort
                relay_origin = $relayOrigin; registered = $script:relayRegistered
                last_browser_contact = $script:lastBrowserContact; out_dir = $BridgeOutDir
                log = $logPath; tools = @($tools).Count
            } | ConvertTo-Json -Depth 8 -Compress)
        }
        default {
            if ($script:studio -and -not $script:studioId) { [void](Resolve-StudioId -Attempts 2 -DelayMs 800) }
            $res = Invoke-StudioTool -ToolName $name -Arguments $argsIn
            $text = Get-ResultText -Result $res
        }
    }
    Write-Log ("Studio -> Arena: " + $name + " replied") "DarkGreen"
    Write-LocalJson -Context $Context -StatusCode 200 -Value @{
        ok = $true; text = $text; studio_id = $script:studioId; studio_mcp = [bool]$script:mcpOk
    }
}

$listener = New-Object System.Net.HttpListener
$prefix = "http://127.0.0.1:$LocalPort/"
$listener.Prefixes.Add($prefix)
try {
    $listener.Start()
} catch {
    Write-Log ("Could not open authenticated localhost port " + $LocalPort + ": " + $_.Exception.Message) "Red"
    Write-Log "Close any old v3 launcher, then run this file again. No firewall or admin relay is needed." "Yellow"
    throw
}

Write-Log ("Local-only Windows listener ready on port " + $LocalPort) "Green"
Write-Log "PowerShell makes NO public relay requests; the Arena preview tab handles them." "DarkGray"
Write-Host ""
Write-Host "  OPEN THIS ARENA PREVIEW PAGE AND KEEP IT OPEN:" -ForegroundColor Cyan
Write-Host ("  " + $bridgePageUrl) -ForegroundColor Cyan
Write-Host "  If direct opening is blocked, use the port-8765 LIVE PREVIEW inside Arena." -ForegroundColor Yellow
Write-Host ""
if (-not $NoOpenBrowser) {
    try { Start-Process $bridgePageUrl } catch { Write-Log "Open the bridge URL above from the Arena live preview." "Yellow" }
}
Write-Log "Waiting for the preview tab to confirm Arena registration..." "Yellow"

try {
    while ($listener.IsListening) {
        try { $context = $listener.GetContext() } catch {
            if ($listener.IsListening) { Write-Log ("Local listener: " + $_.Exception.Message) "DarkYellow"; Start-Sleep -Milliseconds 250 }
            continue
        }
        try { Handle-LocalRequest -Context $context } catch {
            Write-Log ("Local request failed: " + $_.Exception.Message) "Red"
            try { Write-LocalJson -Context $context -StatusCode 500 -Value @{ ok = $false; error = $_.Exception.Message } } catch { }
        }
    }
} finally {
    try { $listener.Stop() } catch { }
    try { $listener.Close() } catch { }
    try { if ($script:studio -and -not $script:studio.HasExited) { $script:studio.Kill() } } catch { }
}
'''


def decode_payload(batch: bytes) -> str:
    text = batch.decode("utf-8-sig")
    encoded = text.rsplit("-----BEGIN-----", 1)[1].rsplit("-----END-----", 1)[0]
    return base64.b64decode("".join(encoded.split()), validate=True).decode("utf-8-sig")


def replace_payload(batch: bytes, payload: str) -> bytes:
    text = batch.decode("utf-8-sig")
    before, remainder = text.rsplit("-----BEGIN-----", 1)
    _, after = remainder.rsplit("-----END-----", 1)
    encoded = base64.b64encode(payload.encode("utf-8")).decode("ascii")
    wrapped = "\r\n".join(encoded[index : index + 120] for index in range(0, len(encoded), 120))
    newline = "\r\n" if "\r\n" in text else "\n"
    wrapped = wrapped.replace("\r\n", newline)
    return (before + "-----BEGIN-----" + newline + wrapped + newline + "-----END-----" + after).encode("utf-8")


def render_launcher(original: bytes, public_url: str, bridge_key: str, local_key: str, local_port: int) -> bytes:
    if not public_url.startswith("https://") or not public_url.endswith("/roblox-mcp"):
        raise ValueError("public_url must be an HTTPS .../roblox-mcp URL")
    if min(len(bridge_key), len(local_key)) < 24:
        raise ValueError("Bridge and local keys must contain at least 24 characters")
    if not (1024 <= local_port <= 65535):
        raise ValueError("Invalid local port")

    payload = decode_payload(original)
    payload = re.sub(
        r'(\$RelayUrl\s*=\s*)["\'][^"\']*["\']',
        lambda match: match.group(1) + '"' + public_url + '"',
        payload,
        count=1,
    )
    payload = re.sub(
        r'(\$BridgeKey\s*=\s*)["\'][^"\']*["\']',
        lambda match: match.group(1) + '"' + bridge_key + '"',
        payload,
        count=1,
    )
    old_params = '    [string]$BridgeOutDir = ""\n)'
    new_params = (
        '    [string]$BridgeOutDir = "",\n'
        f'    [string]$LocalKey = "{local_key}",\n'
        f'    [int]$LocalPort = {local_port},\n'
        '    [switch]$NoOpenBrowser\n)'
    )
    if old_params not in payload:
        raise ValueError("Could not find the original launcher parameter block")
    payload = payload.replace(old_params, new_params, 1)
    payload = payload.replace('$PIPELINE_VERSION = "2.2.0"', '$PIPELINE_VERSION = "3.0.0"', 1)
    payload = payload.replace("$Host.UI.RawUI.WindowTitle = \"Arena pipeline - keep open\"", "$Host.UI.RawUI.WindowTitle = \"Arena DIRECT v3 - local bridge - keep open\"", 1)
    payload = payload.replace("ARENA PIPELINE  ->  Roblox Studio", "ARENA DIRECT LOCAL v3  ->  Roblox Studio")
    payload = payload.replace("run ARENA_CONNECT.bat again", "run ARENA_DIRECT_CONNECT_v3.bat again")
    payload = payload.replace(
        "$script:studio = $null\n",
        "$script:studio = $null\n$script:studioInput = $null\n$script:studioOutput = $null\n",
        1,
    )
    process_start_anchor = "        [void]$proc.Start()\n"
    process_start_fix = (
        process_start_anchor
        + "        $utf8NoBom = New-Object System.Text.UTF8Encoding($false)\n"
        + "        $script:studioInput = $proc.StandardInput.BaseStream\n"
        + "        $script:studioOutput = New-Object System.IO.StreamReader($proc.StandardOutput.BaseStream, $utf8NoBom)\n"
    )
    if process_start_anchor not in payload:
        raise ValueError("Could not find the MCP process start operation")
    payload = payload.replace(process_start_anchor, process_start_fix, 1)
    payload = payload.replace(
        "    $Proc.StandardInput.WriteLine($Json)\n    $Proc.StandardInput.Flush()",
        "    if ($Json.Length -gt 0 -and [int]$Json[0] -eq 0xFEFF) { $Json = $Json.Substring(1) }\n"
        "    $jsonBytes = [System.Text.Encoding]::UTF8.GetBytes($Json + \"`n\")\n"
        "    $inputStream = $Proc.StandardInput.BaseStream\n"
        "    if ($script:studioInput) { $inputStream = $script:studioInput }\n"
        "    $inputStream.Write($jsonBytes, 0, $jsonBytes.Length)\n"
        "    $inputStream.Flush()",
        1,
    )
    payload = payload.replace(
        "        $task = $Proc.StandardOutput.ReadLineAsync()",
        "        $outputReader = $Proc.StandardOutput\n"
        "        if ($script:studioOutput) { $outputReader = $script:studioOutput }\n"
        "        $task = $outputReader.ReadLineAsync()",
        1,
    )

    relay_start = payload.find("function Invoke-Relay {")
    relay_end = payload.find("function Get-BridgeLua {", relay_start)
    if relay_start < 0 or relay_end < 0:
        raise ValueError("Could not isolate the old public HTTP function")
    payload = payload[:relay_start] + payload[relay_end:]

    registration_marker = "$regBody = @{"
    if registration_marker not in payload:
        raise ValueError("Could not find the old relay loop")
    payload = payload.split(registration_marker, 1)[0] + textwrap.dedent(LOCAL_TRANSPORT).strip() + "\n"

    # These assertions make an accidentally retained public poller a hard failure.
    assert "Invoke-RestMethod" not in payload
    assert "action=poll" not in payload
    assert "action=register" not in payload
    assert "CONNECTED TO ARENA" in payload
    assert 'state -eq "registered"' in payload
    assert "$BridgeKey" in payload and "$LocalKey" in payload

    batch = original.decode("utf-8-sig")
    batch = batch.replace("build 2.2.0", "build 3.0.0")
    batch = batch.replace("Arena pipeline - keep this window open", "Arena DIRECT v3 - keep this window open")
    batch = batch.replace("ARENA PIPELINE - single file, nothing else needed", "ARENA DIRECT v3 - local bridge, no Supabase")
    batch = batch.replace('set "PS1=%WORKDIR%\\arena_pipeline.ps1"', 'set "PS1=%WORKDIR%\\arena_direct_local.ps1"')
    return replace_payload(batch.encode("utf-8"), payload)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path(".arena/direct-bridge/config.json"))
    parser.add_argument("--output", type=Path, default=Path(".arena/direct-bridge/ARENA_DIRECT_CONNECT_v3.bat"))
    parser.add_argument("--original", type=Path, help="Original 2.2.0 batch; default reads origin/main without switching branches")
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    original = args.original.read_bytes() if args.original else subprocess.check_output(
        ["git", "show", "origin/main:ARENA_CONNECT (1).bat"]
    )
    rendered = render_launcher(
        original,
        str(config["public_base_url"]),
        str(config["bridge_key"]),
        str(config["local_key"]),
        int(config.get("local_port", 8766)),
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(rendered)
    args.output.chmod(0o600)
    print(f"Wrote {args.output} ({len(rendered)} bytes)")
    print(f"SHA-256: {hashlib.sha256(rendered).hexdigest()}")


if __name__ == "__main__":
    main()
