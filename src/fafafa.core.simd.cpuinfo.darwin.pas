unit fafafa.core.simd.cpuinfo.darwin;

{$mode objfpc}
{$I fafafa.core.settings.inc}

interface

// Detect physical and logical core counts on macOS/BSD via sysctl
function DetectCoreCounts(out Physical, Logical: LongInt): Boolean;

implementation

uses
  unixtype,
  sysctl;

function TryReadSysCtlInt(aName: PAnsiChar; out aValue: LongInt): Boolean;
var
  LValue: LongInt;
  LLen: size_t;
begin
  LValue := 0;
  LLen := SizeOf(LValue);
  Result := FPsysctlbyname(aName, @LValue, @LLen, nil, 0) = 0;
  if Result and (LLen = SizeOf(LValue)) then
    aValue := LValue
  else
    Result := False;
end;

function DetectCoreCounts(out Physical, Logical: LongInt): Boolean;
begin
  Physical := 0;
  Logical := 0;

  // Darwin exposes these selectors via sysctlbyname. They are more stable
  // than relying on numeric HW_* constants that are not uniformly surfaced by
  // FPC's BSD/Darwin RTL headers.
  if not TryReadSysCtlInt('hw.physicalcpu', Physical) then
    Physical := 0;

  if not TryReadSysCtlInt('hw.logicalcpu', Logical) then
    if not TryReadSysCtlInt('hw.activecpu', Logical) then
      if not TryReadSysCtlInt('hw.ncpu', Logical) then
        Logical := 0;

  if Physical = 0 then
    Physical := Logical;

  if Physical < 1 then Physical := 1;
  if Logical < 1 then Logical := 1;
  Result := (Physical > 0) and (Logical > 0);
end;

end.
