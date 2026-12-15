#requires -Version 5.1
<#
Personal, opt-in AI infrastructure. No global tool configuration or profile Skills writes.
Default: status/check only. See docs/ai/AI-PROJECT-MANAGER.md.
#>
[CmdletBinding(SupportsShouldProcess)]
param(
    [ValidateSet('list','enable','disable','status','update','doctor')]
    [string]$Operation = 'status',
    [string]$ProjectPath,
    [string[]]$Components,
    [switch]$Apply,
    [switch]$ReviewInstructions,
    [switch]$Recover,
    [string]$RegistryPath
)

$ErrorActionPreference = 'Stop'
if ($PSVersionTable.PSEdition -ne 'Desktop') {
    Write-Output '[BLOCKED] Windows PowerShell 5.1 Desktop is required for the validated native filesystem adapter.'
    exit 2
}
$utf8 = New-Object Text.UTF8Encoding($false, $true)
$libraryRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
# All role-driven paths, manifest requirements, hashes and transactions use this catalog.
$reviewers = @('codebase-explorer','security-reviewer','qa-auditor','ui-ux-designer')
$implementers = @('application-implementer','frontend-implementer','test-engineer')
$roles = $reviewers + $implementers
$skillNames = @('integration-reliability','data-persistence-integrity','requirements-workflow-analysis','testing-strategy','operations-release-safety')
$allComponents = @('tech-lead-codex','tech-lead-claude') + $roles + @('shared-instructions','universal-skills')
$knownPaths = @('AGENTS.md','CLAUDE.md','.ai-infra/instructions/AGENTS.md','.ai-infra/instructions/CLAUDE.md')
foreach ($role in $roles) { $knownPaths += ".codex/agents/$role.toml", ".claude/agents/$role.md" }
foreach ($skill in $skillNames) { $knownPaths += ".agents/skills/$skill/SKILL.md", ".claude/skills/$skill/SKILL.md" }
$plan = New-Object Collections.ArrayList
$locks = New-Object Collections.ArrayList
$snapshots = @{}
$pins = @{}
# Windows handles pin ancestors against rename/reparse substitution. Publication
# renames the *validated open file*, never a later path lookup, into a backup.
$nativeSource = @'
using System;
using System.IO;
using System.Text;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;
public static class AiInfraNative {
 public const string SourceHash = "__AI_INFRA_SOURCE_HASH__";
 [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
 static extern SafeFileHandle CreateFile(string p,uint a,uint s,IntPtr sa,uint c,uint f,IntPtr t);
 [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
 static extern uint GetFinalPathNameByHandle(SafeFileHandle h,StringBuilder b,uint n,uint f);
 [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
 static extern uint QueryDosDevice(string d,StringBuilder b,int n);
 [DllImport("kernel32.dll", SetLastError=true)]
 static extern bool SetFileInformationByHandle(SafeFileHandle h,int c,IntPtr b,uint n);
 [StructLayout(LayoutKind.Sequential)]
 struct AttributeTag { public uint Attributes; public uint Tag; }
 [DllImport("kernel32.dll", SetLastError=true)]
 static extern bool GetFileInformationByHandleEx(SafeFileHandle h,int c,out AttributeTag b,uint n);
 static void Error() { throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error()); }
 static void NoReparse(SafeFileHandle h) {
   AttributeTag data;
   if(!GetFileInformationByHandleEx(h,9,out data,8)) Error();
   if((data.Attributes&0x400)!=0) throw new IOException("Reparse handle refused.");
 }
 public static byte[] Read(string p) {
   using(var h=CreateFile(p,0x80000000,1,IntPtr.Zero,3,0x00200000,IntPtr.Zero)) {
     if(h.IsInvalid) Error();
     NoReparse(h);
     using(var s=new FileStream(h,FileAccess.Read))
     using(var bytes=new MemoryStream()) { s.CopyTo(bytes); return bytes.ToArray(); }
   }
 }
 public static void Drive(string d) {
   var b=new StringBuilder(4096); if(QueryDosDevice(d,b,b.Capacity)==0) Error();
   if(!b.ToString().StartsWith(@"\Device\HarddiskVolume",StringComparison.OrdinalIgnoreCase))
     throw new IOException("Drive aliases and non-volume mappings are not supported.");
 }
 public static SafeFileHandle Pin(string p) {
   var h=CreateFile(p,0x80,3,IntPtr.Zero,3,0x02200000,IntPtr.Zero);
   if(h.IsInvalid) { h.Dispose(); Error(); }
   try { NoReparse(h); return h; } catch { h.Dispose(); throw; }
 }
 public static string Identity(SafeFileHandle h) {
   var b=new StringBuilder(32768);
   if(GetFinalPathNameByHandle(h,b,(uint)b.Capacity,1)==0) Error();
   return b.ToString().TrimEnd('\\').ToLowerInvariant();
 }
 public static string Canonical(SafeFileHandle h) {
   var b=new StringBuilder(32768);
   if(GetFinalPathNameByHandle(h,b,(uint)b.Capacity,0)==0) Error();
   string p=b.ToString();
   if(!p.StartsWith(@"\\?\") || p.StartsWith(@"\\?\UNC\")) throw new IOException("Non-local final path.");
   return p.Substring(4).TrimEnd('\\');
 }
 public static SafeFileHandle Guard(string p,byte[] expected) {
   var h=CreateFile(p,0x80000000,1,IntPtr.Zero,3,0x00200000,IntPtr.Zero);
   if(h.IsInvalid) { h.Dispose(); Error(); }
   try {
     NoReparse(h);
     // A separate non-owning wrapper permits FileStream disposal without
     // releasing the original guard, held through manifest publication.
     using(var view=new SafeFileHandle(h.DangerousGetHandle(),false))
     using(var s=new FileStream(view,FileAccess.Read)) {
       if(s.Length!=expected.Length) throw new IOException("Concurrent edit; preserved.");
       for(int i=0;i<expected.Length;i++)
         if(s.ReadByte()!=expected[i]) throw new IOException("Concurrent edit; preserved.");
     }
     return h;
   } catch { h.Dispose(); throw; }
 }
 static void Rename(SafeFileHandle h,string to) {
   byte[] name=Encoding.Unicode.GetBytes(Path.GetFullPath(to));
   int offset=IntPtr.Size==8 ? 20 : 12;
   IntPtr data=Marshal.AllocHGlobal(offset+name.Length+2);
   try {
     for(int i=0;i<offset;i++) Marshal.WriteByte(data,i,0);
     Marshal.WriteInt32(data,offset-4,name.Length);
     Marshal.Copy(name,0,IntPtr.Add(data,offset),name.Length);
     Marshal.WriteInt16(data,offset+name.Length,0);
     if(!SetFileInformationByHandle(h,3,data,(uint)(offset+name.Length+2))) Error();
   } finally { Marshal.FreeHGlobal(data); }
 }
 public static void Publish(string path,string temp,byte[] before,string backup) {
   if(before==null) { if(!String.IsNullOrEmpty(temp)) File.Move(temp,path); return; }
   if((File.GetAttributes(path)&(FileAttributes.ReadOnly|FileAttributes.ReparsePoint))!=0)
     throw new IOException("Read-only or reparse destination refused.");
   // DELETE access is for our handle rename. Sharing excludes outside writers
   // and deleters, including atomic-save editors, until the rename completes.
   using(var h=CreateFile(path,0x80010000,1,IntPtr.Zero,3,0x00200000,IntPtr.Zero)) {
     if(h.IsInvalid) Error();
     NoReparse(h);
     using(var stream=new FileStream(h,FileAccess.Read)) {
       if(stream.Length!=before.Length) throw new IOException("Concurrent edit; preserved.");
       for(int i=0;i<before.Length;i++)
         if(stream.ReadByte()!=before[i]) throw new IOException("Concurrent edit; preserved.");
       if(!String.IsNullOrEmpty(temp)) {
         var sections=System.Security.AccessControl.AccessControlSections.Access |
           System.Security.AccessControl.AccessControlSections.Owner |
           System.Security.AccessControl.AccessControlSections.Group;
         string original=File.GetAccessControl(path).GetSecurityDescriptorSddlForm(sections);
         string staged=File.GetAccessControl(temp).GetSecurityDescriptorSddlForm(sections);
         if(!String.Equals(original,staged,StringComparison.Ordinal))
           throw new IOException("Security descriptor differs; refused without changing permissions.");
         File.SetAttributes(temp,File.GetAttributes(path));
       }
       Rename(h,backup);
     }
   }
   // No replacement: if an outsider creates a destination in the rename gap,
   // fail and retain both that file and the original backup for reconciliation.
   if(!String.IsNullOrEmpty(temp)) File.Move(temp,path);
 }
}
'@
$nativeSha = [Security.Cryptography.SHA256]::Create()
try { $nativeHash = [BitConverter]::ToString($nativeSha.ComputeHash($utf8.GetBytes($nativeSource))).Replace('-','').ToLowerInvariant() }
finally { $nativeSha.Dispose() }
$nativeType = 'AiInfraNative' -as [type]
if ($nativeType) {
    $sourceField = $nativeType.GetField('SourceHash')
    if (-not $sourceField -or $sourceField.GetRawConstantValue() -cne $nativeHash) {
        Write-Output '[BLOCKED] Native adapter changed; start a fresh Windows PowerShell session.'
        exit 2
    }
} else { Add-Type -TypeDefinition $nativeSource.Replace('__AI_INFRA_SOURCE_HASH__',$nativeHash) }

function Assert-LocalPath([string]$Path) {
    # Validate before any filesystem access, including U:, UNC and device paths.
    if (-not $Path -or $Path -notmatch '^[A-Za-z]:[\\/]' -or
        $Path -match '^[Uu]:' -or $Path.Substring(2).Contains(':') -or
        $Path -match '[*?"<>|\x00-\x1f]' -or $Path -match '[ .]([\\/]|$)' -or
        $Path -match '(^|[\\/])\.\.?([\\/]|$)' -or
        $Path -match '(^|[\\/])(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\.|[\\/]|$)') {
        throw 'Expected an absolute local Windows path; U:, network, device, traversal and ambiguous paths are forbidden.'
    }
    $full = [IO.Path]::GetFullPath($Path).TrimEnd('\','/')
    if ($full.Length -le 2) { throw 'A drive root is not a project or registry path.' }
    [AiInfraNative]::Drive($full.Substring(0,2))
    # Reject network mapped drives before accessing the target.
    $drive = New-Object IO.DriveInfo($full.Substring(0,3))
    if ($drive.DriveType -ne [IO.DriveType]::Fixed -and $drive.DriveType -ne [IO.DriveType]::Ram) {
        throw 'Only fixed local drives are supported.'
    }
    $psDrive = Get-PSDrive -Name $full.Substring(0,1) -ErrorAction SilentlyContinue
    if ($psDrive -and $psDrive.DisplayRoot) { throw 'Mapped drives are not supported.' }
    Assert-NoLink $full
    $cursor = $full
    $suffix = ''
    while (-not $pins.ContainsKey($cursor)) {
        $suffix = '\' + (Split-Path -Leaf $cursor) + $suffix
        $cursor = Split-Path -Parent $cursor
    }
    $canonical = [AiInfraNative]::Canonical($pins[$cursor]) + $suffix
    if ($canonical -match '^[Uu]:') { throw 'Canonical U: path refused.' }
    return $canonical
}

function Assert-NoLink([string]$Path) {
    $cursor = $Path
    while ($cursor) {
        if (Test-Path -LiteralPath $cursor) {
            $item = Get-Item -Force -LiteralPath $cursor
            if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Link/junction refused: $cursor" }
            if ($item.LinkType) { throw "Filesystem link refused: $cursor" }
            if ($cursor -ne $Path -and -not $item.PSIsContainer) { throw "Parent is not a directory: $cursor" }
            if ($item.PSIsContainer -and -not $pins.ContainsKey($cursor)) {
                $pins[$cursor] = [AiInfraNative]::Pin($cursor)
                # Recheck after opening; the directory is now pinned.
                if ((Get-Item -Force -LiteralPath $cursor).Attributes -band [IO.FileAttributes]::ReparsePoint) {
                    throw "Reparse ancestor refused: $cursor"
                }
            }
        }
        $parent = Split-Path -Parent $cursor
        if ($parent -eq $cursor) { break }
        $cursor = $parent
    }
}

function Get-Hash([byte[]]$Bytes) {
    $sha = [Security.Cryptography.SHA256]::Create()
    try { return [BitConverter]::ToString($sha.ComputeHash($Bytes)).Replace('-','').ToLowerInvariant() }
    finally { $sha.Dispose() }
}

function Read-Bytes([string]$Path, [switch]$Fresh) {
    if (-not $Fresh -and $snapshots.ContainsKey($Path)) { return ,$snapshots[$Path] }
    Assert-NoLink $Path
    if (Test-Path -LiteralPath $Path) {
        if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { throw "Expected file: $Path" }
        $bytes = [AiInfraNative]::Read($Path)
        if (-not $Fresh) { $snapshots[$Path] = $bytes }
        return ,$bytes
    }
    if (-not $Fresh) { $snapshots[$Path] = $null }
    return $null
}

function Read-Json([string]$Path) {
    $bytes = Read-Bytes $Path
    if ($null -eq $bytes) { return $null }
    $value = $utf8.GetString($bytes).TrimStart([char]0xfeff) | ConvertFrom-Json
    if ($null -eq $value -or $value -is [array] -or $value -is [string]) { throw "Invalid JSON object: $Path" }
    return $value
}

function Json-Bytes($Value) { return ,($utf8.GetBytes(($Value | ConvertTo-Json -Depth 12) + "`n")) }

function Assert-Metadata($Value, [bool]$IsManifest) {
    $expected = @('id','enabled','version','components','files','updatedAt')
    if ($IsManifest) { $expected += 'schemaVersion' } else { $expected += 'path' }
    $actual = @($Value.PSObject.Properties.Name)
    if ($actual.Count -ne $expected.Count -or @($actual | Where-Object { $_ -cnotin $expected }).Count) {
        throw 'Unexpected metadata fields; only infrastructure metadata is permitted.'
    }
    $parsedDate = [DateTimeOffset]::MinValue
    if ($Value.id -isnot [string] -or $Value.id -cnotmatch '^[0-9a-f]{32}$' -or $Value.enabled -isnot [bool] -or
        $Value.version -isnot [string] -or $Value.version -notmatch '^\d+\.\d+\.\d+$' -or
        $Value.updatedAt -isnot [string] -or -not [DateTimeOffset]::TryParseExact($Value.updatedAt,'o',
            [Globalization.CultureInfo]::InvariantCulture,[Globalization.DateTimeStyles]::None,[ref]$parsedDate) -or
        $Value.components -isnot [array] -or $Value.files -isnot [array] -or
        -not $Value.components.Count -or -not $Value.files.Count) { throw 'Invalid infrastructure metadata.' }
    $componentSeen = @{}
    foreach ($component in $Value.components) {
        if ($component -isnot [string] -or $component -cnotin $allComponents -or $componentSeen.ContainsKey($component)) {
            throw 'Unknown or duplicate component in metadata.'
        }
        $componentSeen[$component] = $true
    }
    $fileSeen = @{}
    foreach ($file in $Value.files) {
        if (@($file.PSObject.Properties).Count -ne 2 -or $file.path -isnot [string] -or $file.path -cnotin $knownPaths -or
            $file.hash -isnot [string] -or $file.hash -cnotmatch '^[0-9a-f]{64}$' -or $fileSeen.ContainsKey([string]$file.path)) {
            throw 'Invalid managed file path/hash or duplicate in metadata.'
        }
        $fileSeen[[string]$file.path] = $true
    }
    $required = @('AGENTS.md','CLAUDE.md','.ai-infra/instructions/AGENTS.md','.ai-infra/instructions/CLAUDE.md')
    foreach ($role in $roles) {
        if ($Value.components -contains $role) {
            if ($Value.components -contains 'tech-lead-codex') { $required += ".codex/agents/$role.toml" }
            if ($Value.components -contains 'tech-lead-claude') { $required += ".claude/agents/$role.md" }
        }
    }
    if ($Value.components -contains 'universal-skills') {
        foreach ($skill in $skillNames) {
            if ($Value.components -contains 'tech-lead-codex') { $required += ".agents/skills/$skill/SKILL.md" }
            if ($Value.components -contains 'tech-lead-claude') { $required += ".claude/skills/$skill/SKILL.md" }
        }
    }
    foreach ($path in $required) {
        if (-not $fileSeen.ContainsKey($path)) { throw "Metadata omits required managed file: $path" }
    }
}

function Acquire-Lock([string]$Key) {
    $mutex = New-Object Threading.Mutex($false, ('Global\ai-infra-' + (Get-Hash $utf8.GetBytes((Get-Identity $Key)))))
    try { $acquired = $mutex.WaitOne(0) } catch [Threading.AbandonedMutexException] { $acquired = $true }
    if (-not $acquired) { $mutex.Dispose(); throw 'Another manager operation is active; retry after it finishes.' }
    $null = $locks.Add($mutex)
}

function Get-Identity([string]$Path) {
    Assert-NoLink $Path
    $cursor = $Path
    $suffix = ''
    while (-not $pins.ContainsKey($cursor)) {
        $suffix = '\' + (Split-Path -Leaf $cursor).ToLowerInvariant() + $suffix
        $cursor = Split-Path -Parent $cursor
        if (-not $cursor) { throw 'Cannot establish physical path identity.' }
    }
    return ([AiInfraNative]::Identity($pins[$cursor])) + $suffix
}

function Show-Diff([string]$Name, [byte[]]$Before, [byte[]]$After) {
    Write-Output "--- existing/$Name"
    Write-Output "+++ planned/$Name"
    try {
        if (($Before -contains 0) -or ($After -contains 0)) { throw 'Non-text bytes.' }
        $old = if ($null -eq $Before) { @() } else { @($utf8.GetString($Before) -split "\r?\n") }
        $new = @($utf8.GetString($After) -split "\r?\n")
    } catch { Write-Output '[DIFF UNAVAILABLE] Non-UTF-8 or binary content; original bytes preserved.'; return }
    $prefix = 0
    while ($prefix -lt $old.Count -and $prefix -lt $new.Count -and $old[$prefix] -ceq $new[$prefix]) { $prefix++ }
    if ($prefix -gt 0) { Write-Output "@@ after $prefix unchanged lines @@" }
    for ($i=$prefix; $i -lt $old.Count; $i++) { Write-Output ('-' + $old[$i]) }
    for ($i=$prefix; $i -lt $new.Count; $i++) { Write-Output ('+' + $new[$i]) }
}

function Add-Plan([string]$Path, [byte[]]$After, [string]$Label) {
    $before = Read-Bytes $Path
    if ($null -ne $before -and (Get-Hash $before) -eq (Get-Hash $After)) { return }
    Show-Diff $Label $before $After
    $null = $plan.Add([pscustomobject]@{ Path=$Path; Before=$before; After=$After })
}

function Write-Atomic([string]$Path, [AllowNull()][byte[]]$Bytes, [AllowNull()][byte[]]$Before, [string]$Backup) {
    Assert-NoLink $Path
    $parent = Split-Path -Parent $Path
    $null = [IO.Directory]::CreateDirectory($parent)
    Assert-NoLink $Path
    $temporary = Join-Path $parent ('.ai-infra-' + [guid]::NewGuid().ToString('N') + '.tmp')
    try {
        if ($null -ne $Bytes) { Save-New $temporary $Bytes }
        else { $temporary = $null }
        if ($null -ne $Before) {
            Assert-NoLink $Backup
            $null = [IO.Directory]::CreateDirectory((Split-Path -Parent $Backup))
            Assert-NoLink $Backup
        }
        [AiInfraNative]::Publish($Path,$temporary,$Before,$Backup)
    } finally { if ([IO.File]::Exists($temporary)) { [IO.File]::Delete($temporary) } }
}

function Save-New([string]$Path, [byte[]]$Bytes) {
    Assert-NoLink $Path
    $null = [IO.Directory]::CreateDirectory((Split-Path -Parent $Path))
    Assert-NoLink $Path
    $stream = [IO.File]::Open($Path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
    try { $stream.Write($Bytes,0,$Bytes.Length); $stream.Flush($true) } finally { $stream.Dispose() }
}

function Same-Bytes($Left, $Right) {
    return (($null -eq $Left) -eq ($null -eq $Right)) -and
        ($null -eq $Left -or (Get-Hash $Left) -ceq (Get-Hash $Right))
}

function Backup-Path([int]$Index, [string]$Id, [string]$Target) {
    $root = if ($Target -eq $registryFile) { Split-Path -Parent $registryFile } else { Join-Path $project '.ai-infra' }
    return Join-Path $root ("recovery/$Id-$Index.bak")
}

function Start-Journal {
    $script:transactionId = [guid]::NewGuid().ToString('N')
    $script:transactionDir = Join-Path $registryParent ("transactions/$transactionId")
    $entries = @()
    for ($i=0; $i -lt $plan.Count; $i++) {
        $item = $plan[$i]
        $beforeHash = $null
        if ($null -ne $item.Before) {
            Save-New (Join-Path $transactionDir "$i.before") $item.Before
            $beforeHash = Get-Hash $item.Before
        }
        Save-New (Join-Path $transactionDir "$i.after") $item.After
        $entries += [pscustomobject]@{ path=$item.Path; before=$beforeHash; after=(Get-Hash $item.After) }
    }
    Save-New (Join-Path $transactionDir 'journal.json') (Json-Bytes ([pscustomobject]@{
        schemaVersion=1; project=$project; registry=$registryFile; id=$transactionId; entries=@($entries)
    }))
    # Pointer is published only after all snapshots and the journal were flushed.
    Save-New $pendingFile ($utf8.GetBytes($transactionId))
}

function Read-Journal {
    $pointer = Read-Bytes $pendingFile -Fresh
    if ($null -eq $pointer) { return $null }
    $id = $utf8.GetString($pointer)
    if ($id -cnotmatch '^[0-9a-f]{32}$') { throw 'Invalid recovery pointer; preserved.' }
    $dir = Join-Path $registryParent "transactions/$id"
    $journal = Read-Json (Join-Path $dir 'journal.json')
    if (-not $journal -or $journal.schemaVersion -ne 1 -or $journal.id -cne $id -or
        $journal.project -cne $project -or $journal.registry -cne $registryFile -or
        $journal.entries -isnot [array] -or -not $journal.entries.Count -or
        $journal.entries.Count -gt ($knownPaths.Count + 2)) { throw 'Invalid journal identity/schema; preserved.' }
    $seenPaths = @{}
    $items = @()
    for ($i=0; $i -lt $journal.entries.Count; $i++) {
        $entry = $journal.entries[$i]
        $allowed = @($registryFile, (Join-Path $project '.ai-infra/project.json'))
        $allowed += @($knownPaths | ForEach-Object { Join-Path $project $_ })
        if (@($entry.PSObject.Properties).Count -ne 3 -or $entry.path -cnotin $allowed -or
            $seenPaths.ContainsKey([string]$entry.path) -or $entry.after -cnotmatch '^[0-9a-f]{64}$' -or
            ($null -ne $entry.before -and $entry.before -cnotmatch '^[0-9a-f]{64}$')) { throw 'Invalid journal entry; preserved.' }
        $seenPaths[$entry.path] = $true
        $after = Read-Bytes (Join-Path $dir "$i.after") -Fresh
        $before = $null
        if ($null -eq $after -or (Get-Hash $after) -cne $entry.after) { throw 'Invalid recovery snapshot hash.' }
        if ($null -ne $entry.before) {
            $before = Read-Bytes (Join-Path $dir "$i.before") -Fresh
            if ($null -eq $before -or (Get-Hash $before) -cne $entry.before) { throw 'Invalid recovery backup hash.' }
        }
        $backup = Backup-Path $i $id $entry.path
        $actualBackup = Read-Bytes $backup -Fresh
        if ($null -ne $actualBackup -and -not (Same-Bytes $actualBackup $before)) {
            throw 'Invalid replaced-file backup; manual reconciliation required.'
        }
        $items += [pscustomobject]@{ Path=$entry.path; Before=$before; After=$after; Backup=$backup }
    }
    return [pscustomobject]@{ Id=$id; Dir=$dir; Items=@($items) }
}

function Recover-Journal($Journal) {
    # Validate all conflicts before touching anything. Never adopt external edits.
    foreach ($item in $Journal.Items) {
        $current = Read-Bytes $item.Path -Fresh
        if (-not (Same-Bytes $current $item.Before) -and -not (Same-Bytes $current $item.After) -and
            -not ($null -eq $current -and $null -ne (Read-Bytes $item.Backup -Fresh))) {
            throw "Recovery conflict; user content preserved: $($item.Path)"
        }
        if ($null -ne $item.Before -and -not (Same-Bytes $current $item.Before) -and
            $null -eq (Read-Bytes $item.Backup -Fresh)) {
            throw 'Original file backup missing; recovery has not changed any target.'
        }
        $item | Add-Member -NotePropertyName RecoveryCurrent -NotePropertyValue $current -Force
    }
    for ($i=$Journal.Items.Count-1; $i -ge 0; $i--) {
        $item = $Journal.Items[$i]
        $current = $item.RecoveryCurrent
        if (Same-Bytes $current $item.Before) { continue }
        # Restoring by renaming the original preserves its attributes/timestamps.
        # A second backup keeps the removed installed version as evidence.
        if ($null -ne $current) {
            Write-Atomic $item.Path $null $current ($item.Backup + '.undo-' + [guid]::NewGuid().ToString('N'))
        }
        if ($null -ne $item.Before) {
            $backup = Read-Bytes $item.Backup -Fresh
            if ($null -eq $backup) { throw 'Original file backup missing; no unverified restoration.' }
            Write-Atomic $item.Backup $null $item.Before $item.Path
        }
    }
    # Keep immutable journal/snapshots, but close the pending operation.
    [IO.File]::Delete($pendingFile)
    Write-Output 'RECOVERED: prior state restored; snapshots retained.'
}

try {
    if ($Recover -and $Operation -ne 'doctor') { throw '-Recover is only valid with doctor.' }
    if ($Apply -and ($Operation -in @('list','status') -or ($Operation -eq 'doctor' -and -not $Recover))) { throw '-Apply requires a write operation or doctor -Recover.' }
    if ($Components -and $Operation -ne 'enable') { throw '-Components is only valid for enable.' }
    if (-not $RegistryPath) { $RegistryPath = Join-Path $env:USERPROFILE '.ai-infra/projects.json' }
    $registryFile = Assert-LocalPath $RegistryPath
    if ((Split-Path -Leaf $registryFile) -cne 'projects.json' -or
        (Split-Path -Leaf (Split-Path -Parent $registryFile)) -cne '.ai-infra') {
        throw 'Registry must be a projects.json file inside a .ai-infra directory.'
    }
    Assert-NoLink $registryFile
    Acquire-Lock $registryFile
    $registryParent = Split-Path -Parent $registryFile
    if ($ProjectPath -and $Operation -ne 'list') {
        $project = Assert-LocalPath $ProjectPath
        Assert-NoLink $project
        if (-not (Test-Path -LiteralPath $project -PathType Container)) { throw 'Project directory does not exist.' }
        $physicalProject = Get-Identity $project
        $physicalLibrary = Get-Identity $libraryRoot
        if ($physicalProject -eq $physicalLibrary -or $physicalProject.StartsWith($physicalLibrary + '\') -or
            $physicalLibrary.StartsWith($physicalProject + '\')) { throw 'Distribution workspace identity is protected.' }
        if ((Get-Identity $registryFile).StartsWith($physicalProject + '\')) { throw 'Registry must be outside project.' }
        Acquire-Lock $project
        $pendingFile = Join-Path $registryParent ('pending-' + (Get-Hash $utf8.GetBytes($physicalProject)) + '.txt')
        $journal = Read-Journal
        if ($journal) {
            Write-Output "[RECOVERY REQUIRED] Journal: $($journal.Dir)"
            if ($Operation -eq 'doctor' -and $Recover) {
                if ($Apply -and $PSCmdlet.ShouldProcess($project,'Recover interrupted transaction by restoring prior state')) {
                    Recover-Journal $journal
                    exit 0
                }
                Write-Output 'Recovery check only; use doctor -Recover -Apply after reviewing backups.'
                exit 1
            }
            if ($Operation -ne 'doctor') { throw 'Pending transaction blocks writes and status; use doctor -Recover.' }
        } elseif ($Recover) { Write-Output 'No pending transaction.'; exit 0 }
    }
    $registryError = $null
    try { $registry = Read-Json $registryFile } catch {
        if ($Operation -ne 'doctor') { throw }
        $registryError = $_.Exception.Message
        Write-Output "[REGISTRY DAMAGED] $registryError - original preserved; no empty replacement."
        $registry = $null
    }
    if ($null -eq $registry) { $registry = [pscustomobject]@{ schemaVersion=1; projects=@() } }
    if ($registry.schemaVersion -ne 1 -or $registry.projects -isnot [array] -or
        @($registry.PSObject.Properties).Count -ne 2) {
        if ($Operation -eq 'doctor') {
            $registryError = 'Unsupported registry schema.'
            Write-Output "[REGISTRY DAMAGED] $registryError"
            $registry = [pscustomobject]@{ schemaVersion=1; projects=@() }
        } else { throw 'Unsupported registry schema.' }
    }
    $seen = @{}
    $seenIds = @{}
    foreach ($entry in $registry.projects) {
        # Registry paths are metadata, never followed by list.
        try {
            Assert-Metadata $entry $false
            if ($entry.path -isnot [string] -or -not $entry.path -or $seenIds.ContainsKey($entry.id) -or
                $seen.ContainsKey([string]$entry.path)) {
                throw 'Invalid or duplicate registry entry.'
            }
        } catch {
            if ($Operation -ne 'doctor') { throw }
            $registryError = $_.Exception.Message
            Write-Output "[REGISTRY DAMAGED] $registryError"
            continue
        }
        $seen[[string]$entry.path] = $true
        $seenIds[$entry.id] = $true
    }
    $foreignPending = @()
    if (Test-Path -LiteralPath $registryParent -PathType Container) {
        $foreignPending = @(Get-ChildItem -Force -LiteralPath $registryParent -Filter 'pending-*.txt' |
            Where-Object { $_.FullName -ne $pendingFile })
        if ($foreignPending.Count) {
            Write-Output '[REGISTRY RECOVERY REQUIRED] Another project has an unfinished transaction.'
            if ($Operation -in @('enable','update','disable')) { throw 'Reconcile pending transactions before any registry write.' }
        }
    }
    if ($Operation -eq 'list') {
        $registry.projects | Select-Object path,id,enabled,version,components,updatedAt | ConvertTo-Json -Depth 6
        Write-Output 'Registry only; no project paths were accessed.'
        exit 0
    }
    if (-not $ProjectPath) { throw '-ProjectPath is required; no project is selected automatically.' }
    $project = Assert-LocalPath $ProjectPath
    if ($project -eq $libraryRoot -or $project.StartsWith($libraryRoot + '\',[StringComparison]::OrdinalIgnoreCase) -or
        $libraryRoot.StartsWith($project + '\',[StringComparison]::OrdinalIgnoreCase)) {
        throw 'The distribution workspace and its ancestors/descendants cannot be managed. Use a separate synthetic project for testing.'
    }
    if ($registryFile.StartsWith($project + '\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Personal registry must be outside the managed project.' }
    Assert-NoLink $project
    if (-not (Test-Path -LiteralPath $project -PathType Container)) { throw 'Project directory does not exist.' }
    $manifestFile = Join-Path $project '.ai-infra/project.json'
    $manifest = Read-Json $manifestFile
    if ($manifest) {
        if ($manifest.schemaVersion -ne 1) { throw 'Unsupported manifest schema.' }
        Assert-Metadata $manifest $true
    }
    $registered = @($registry.projects | Where-Object { $_.path -eq $project })
    if ($registered.Count -and (-not $manifest -or $registered[0].id -ne $manifest.id)) { throw 'Registry/manifest identity conflict.' }
    $problems = New-Object Collections.ArrayList
    if ($manifest) {
        foreach ($file in $manifest.files) {
            $bytes = Read-Bytes (Join-Path $project $file.path)
            if ($null -eq $bytes -or (Get-Hash $bytes) -cne $file.hash) {
                $null = $problems.Add($file.path)
                Write-Output "[DIVERGED/MISSING] $($file.path) - preserved; manual reconciliation required."
                $templateRelative = $null
                if ($file.path.StartsWith('.ai-infra/instructions/')) { $templateRelative = $file.path.Substring(10) }
                elseif ($file.path.StartsWith('.agents/skills/')) { $templateRelative = $file.path.Substring(8) }
                elseif ($file.path.StartsWith('.claude/skills/')) { $templateRelative = $file.path.Substring(8) }
                elseif ($file.path.StartsWith('.codex/')) { $templateRelative = $file.path.Substring(1) }
                elseif ($file.path.StartsWith('.claude/')) { $templateRelative = $file.path.Substring(1) }
                if ($templateRelative) {
                    $candidate = Read-Bytes (Join-Path $libraryRoot ('ai-infra/templates/' + $templateRelative))
                    if ($null -ne $candidate) { Show-Diff $file.path $bytes $candidate }
                } elseif ($null -ne $bytes) {
                    try {
                        if ($bytes -contains 0) { throw 'Non-text bytes.' }
                        $null = $utf8.GetString($bytes)
                    } catch { Write-Output '[DIFF UNAVAILABLE] Non-UTF-8 or binary instructions; original bytes preserved.' }
                }
            }
        }
    }
    if ($Operation -in @('status','doctor')) {
        if (-not $manifest) { Write-Output 'UNMANAGED: no manifest.'; exit 1 }
        Write-Output ($manifest | ConvertTo-Json -Depth 8)
        if ($registryError -or $journal -or $foreignPending.Count) { exit 1 }
        if ($Operation -eq 'doctor') {
            $libraryVersion = Read-Bytes (Join-Path $libraryRoot 'ai-infra/version.txt')
            if ($null -eq $libraryVersion) { throw 'Missing library version.' }
            if ($manifest.version -cne $utf8.GetString($libraryVersion).Trim()) {
                Write-Output '[UPDATE AVAILABLE] Installed version differs from library; run update without -Apply to review.'
                exit 1
            }
        }
        if (-not $registered.Count) { Write-Output '[REGISTRY MISSING] Re-run enable/update after reviewing the plan.' }
        elseif (($registered[0] | ConvertTo-Json -Depth 8 -Compress) -cne
            ([pscustomobject]@{ path=$project; id=$manifest.id; enabled=$manifest.enabled; version=$manifest.version; components=@($manifest.components); files=@($manifest.files); updatedAt=$manifest.updatedAt } | ConvertTo-Json -Depth 8 -Compress)) {
            Write-Output '[REGISTRY STALE] Re-run enable/update after reviewing the plan.'
            if ($Operation -eq 'doctor') { exit 1 }
        }
        Write-Output 'Runtime discovery, permission isolation and manifest compliance are not verified by this command.'
        if ($problems.Count -or ($Operation -eq 'doctor' -and -not $registered.Count)) { exit 1 }
        exit 0
    }
    if ($Operation -in @('disable','update') -and -not $manifest) { throw 'No managed installation; use enable first.' }
    if ($problems.Count -and $Operation -ne 'disable') { throw 'Managed files diverged. No writes; preserve personalizations and reconcile manually.' }
    $selected = if ($Components) { @($Components | Sort-Object -Unique) } elseif ($manifest) { @($manifest.components) } else { @($allComponents | Sort-Object) }
    foreach ($component in $selected) { if ($component -cnotin $allComponents) { throw "Unknown component: $component" } }
    if (-not $selected.Count) { throw 'Select at least one component.' }
    $version = if ($Operation -eq 'disable') { $manifest.version } else {
        $v = Read-Bytes (Join-Path $libraryRoot 'ai-infra/version.txt')
        if ($null -eq $v) { throw 'Missing library version.' }
        $utf8.GetString($v).Trim()
    }
    if ($version -notmatch '^\d+\.\d+\.\d+$') { throw 'Invalid library version.' }
    $files = @()
    if ($Operation -ne 'disable') {
        $sources = [ordered]@{
            '.ai-infra/instructions/AGENTS.md'='instructions/AGENTS.md'
            '.ai-infra/instructions/CLAUDE.md'='instructions/CLAUDE.md'
        }
        foreach ($role in $roles) {
            if ($selected -contains $role) {
                if ($selected -contains 'tech-lead-codex') { $sources[".codex/agents/$role.toml"]="codex/agents/$role.toml" }
                if ($selected -contains 'tech-lead-claude') { $sources[".claude/agents/$role.md"]="claude/agents/$role.md" }
            }
        }
        if ($selected -contains 'universal-skills') {
            foreach ($skill in $skillNames) {
                if ($selected -contains 'tech-lead-codex') { $sources[".agents/skills/$skill/SKILL.md"]="skills/$skill/SKILL.md" }
                if ($selected -contains 'tech-lead-claude') { $sources[".claude/skills/$skill/SKILL.md"]="skills/$skill/SKILL.md" }
            }
        }
        foreach ($relative in $sources.Keys) {
            $target = Join-Path $project $relative
            $source = Join-Path $libraryRoot ('ai-infra/templates/' + $sources[$relative])
            $content = Read-Bytes $source
            if ($null -eq $content) { throw "Missing template: $source" }
            $existing = Read-Bytes $target
            $owned = $manifest -and $relative -cin @($manifest.files.path)
            if (-not $owned -and $null -ne $existing) { throw "Unmanaged name conflict, preserved: $relative" }
            Add-Plan $target $content $relative
            $files += [pscustomobject]@{ path=$relative; hash=(Get-Hash $content) }
        }
        foreach ($name in @('AGENTS.md','CLAUDE.md')) {
            $target = Join-Path $project $name
            $existing = Read-Bytes $target
            $start = '<!-- ai-infra:begin -->'
            $bridge = "`n$start`nRead .ai-infra/project.json first. Only when enabled and the relevant component is selected,`nread .ai-infra/instructions/AGENTS.md. Otherwise ignore this infrastructure.`nExisting project instructions remain authoritative within their scope.`n"
            if ($name -eq 'CLAUDE.md') { $bridge += "When tech-lead-claude is enabled, also read .ai-infra/instructions/CLAUDE.md.`n" }
            $bridge += "<!-- ai-infra:end -->`n"
            if ($manifest) {
                if ($name -cnotin @($manifest.files.path) -or $null -eq $existing -or
                    -not $utf8.GetString($existing).Contains($start)) { throw "Invalid instruction integration: $name" }
                # Preserve the entire original document and reviewed integration.
                $content = $existing
            } else {
                if ($null -ne $existing -and $utf8.GetString($existing).Contains('ai-infra:')) { throw "Existing integration marker conflict: $name" }
                $prefix = if ($null -eq $existing) { [byte[]]@() } else { $existing }
                $content = [byte[]]$prefix + $utf8.GetBytes($bridge)
                Add-Plan $target $content $name
                if ($null -ne $existing -and $Apply -and -not $WhatIfPreference -and -not $ReviewInstructions) {
                    throw 'Existing instructions require diff review and explicit -ReviewInstructions with -Apply. Nothing written.'
                }
            }
            $files += [pscustomobject]@{ path=$name; hash=(Get-Hash $content) }
        }
        # Components can be deselected without deleting their files. Their guards
        # check both the specialist and tool components on every invocation.
        if ($manifest) {
            foreach ($previous in $manifest.files) {
                if ($previous.path -cnotin @($files.path)) { $files += $previous }
            }
        }
    } else { $files = @($manifest.files) }
    $enabled = if ($Operation -eq 'update') { $manifest.enabled } else { $Operation -ne 'disable' }
    $id = if ($manifest) { $manifest.id } else { [guid]::NewGuid().ToString('N') }
    $next = [pscustomobject][ordered]@{ schemaVersion=1; id=$id; enabled=$enabled; version=$version; components=@($selected); files=@($files); updatedAt='' }
    $unchanged = $manifest -and $manifest.enabled -eq $enabled -and $manifest.version -ceq $version -and $plan.Count -eq 0 -and
        (($selected | Sort-Object) -join ',') -ceq (($manifest.components | Sort-Object) -join ',')
    $next.updatedAt = if ($unchanged) { $manifest.updatedAt } else { [DateTime]::UtcNow.ToString('o') }
    Add-Plan $manifestFile (Json-Bytes $next) '.ai-infra/project.json'
    $record = [pscustomobject][ordered]@{ path=$project; id=$id; enabled=$enabled; version=$version; components=@($selected); files=@($files); updatedAt=$next.updatedAt }
    $records = @($registry.projects | Where-Object { $_.path -ne $project }) + @($record)
    $nextRegistry = [pscustomobject]@{ schemaVersion=1; projects=@($records | Sort-Object path) }
    Add-Plan $registryFile (Json-Bytes $nextRegistry) 'personal registry (metadata only)'
    Write-Output "Project: $project | Operation: $Operation | Planned writes: $($plan.Count)"
    if (-not $Apply) { Write-Output 'CHECK ONLY. Review diff; use -Apply explicitly. No files written.'; exit 0 }
    if (-not $plan.Count) { Write-Output 'Already in requested state; no writes.'; exit 0 }
    if (-not $PSCmdlet.ShouldProcess($project, "$Operation infrastructure and synchronize personal registry ($($plan.Count) files)")) { exit 0 }
    # Check the whole plan before the first mutation; manager operations are serialized.
    foreach ($item in $plan) {
        $current = Read-Bytes $item.Path -Fresh
        if (($null -eq $current) -ne ($null -eq $item.Before) -or
            ($null -ne $current -and (Get-Hash $current) -cne (Get-Hash $item.Before))) { throw 'File changed after planning; no writes.' }
    }
    # Unchanged managed files must remain validated until the manifest commits.
    # Changed destinations are locked by Publish itself, using the same snapshot.
    $guards = New-Object Collections.ArrayList
    if ($manifest -and $Operation -ne 'disable') {
        foreach ($file in $manifest.files) {
            $target = Join-Path $project $file.path
            if ($target -notin @($plan.Path)) {
                $null = $guards.Add([AiInfraNative]::Guard($target, $snapshots[$target]))
            }
        }
    }
    Start-Journal
    try {
        for ($i=0; $i -lt $plan.Count; $i++) {
            $item = $plan[$i]
            Write-Atomic $item.Path $item.After $item.Before (Backup-Path $i $transactionId $item.Path)
            $null = $guards.Add([AiInfraNative]::Guard($item.Path, $item.After))
        }
        [IO.File]::Delete($pendingFile)
    } catch {
        $failure = $_
        foreach ($handle in $guards) { $handle.Dispose() }
        try { Recover-Journal (Read-Journal) }
        catch { Write-Output "[RECOVERY REQUIRED] $($_.Exception.Message)" }
        throw $failure
    }
    Write-Output 'APPLIED. Native discovery and compliance must be verified in a fresh tool session.'
    exit 0
} catch {
    Write-Output "[BLOCKED] $($_.Exception.Message)"
    exit 2
} finally {
    for ($i=$locks.Count-1; $i -ge 0; $i--) { $locks[$i].ReleaseMutex(); $locks[$i].Dispose() }
    foreach ($handle in $pins.Values) { $handle.Dispose() }
    foreach ($handle in $guards) { $handle.Dispose() }
}
