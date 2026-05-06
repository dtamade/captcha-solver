unit fafafa.core.simd.cpuinfo.unix;

{$mode objfpc}
{$I fafafa.core.settings.inc}

interface

uses
  fafafa.core.simd.cpuinfo.base;

// Detect physical and logical core counts on generic Unix/Linux
function DetectCoreCounts(out Physical, Logical: LongInt): Boolean;
function TryReadLinuxSysfsCacheInfo(out aCache: TCacheInfo): Boolean;
function TryReadLinuxSysfsCacheInfoAtBase(const aCpuBase: string; out aCache: TCacheInfo): Boolean;

implementation

uses
  SysUtils
  {$IFDEF LINUX}
  , Unix
  {$ENDIF}
  ;

{$IFNDEF FPC_HAS_SYSCONF}
const
  _SC_NPROCESSORS_ONLN = 84; // Linux x86_64 value

function fpSysConf(name: cint): clong; cdecl; external 'c' name 'sysconf';
{$ENDIF}

{$IFDEF LINUX}
function ReadFirstLineTrimmedUnix(const aPath: string): string;
var
  LFile: Text;
  LLine: string;
begin
  Result := '';
  Assign(LFile, aPath);
  {$I-} Reset(LFile); {$I+}
  if IOResult <> 0 then
    Exit;
  try
    if not EOF(LFile) then
    begin
      ReadLn(LFile, LLine);
      Result := Trim(LLine);
    end;
  finally
    Close(LFile);
  end;
end;

function IsLinuxCpuDirectoryNameUnix(const aName: string): Boolean;
var
  LIndex: Integer;
begin
  Result := (Length(aName) > 3) and (Copy(aName, 1, 3) = 'cpu');
  if not Result then
    Exit;

  for LIndex := 4 to Length(aName) do
    if not (aName[LIndex] in ['0'..'9']) then
      Exit(False);
end;

// Linux core count detection
// Note: parsing /proc/cpuinfo for physical/core ids is x86 specific; for non-x86 we use sysconf directly
function DetectLinuxCores(out Physical, Logical: LongInt): Boolean;
{$if defined(CPUX86_64) or defined(CPUI386)}
var
  F: TextFile;
  Line: string;
  PhysicalIds, CoreIds: array of Integer;
  CurPhysId, CurCoreId: Integer;
  i: Integer;
  Found: Boolean;
{$endif}
begin
  {$if defined(CPUX86_64) or defined(CPUI386)}
  Physical := 0;
  Logical := 0;
  CurPhysId := -1;
  CurCoreId := -1;
  PhysicalIds := nil;
  CoreIds := nil;
  try
    AssignFile(F, '/proc/cpuinfo');
    Reset(F);
    try
      while not EOF(F) do
      begin
        ReadLn(F, Line);
        if Pos('processor', Line) = 1 then
          Inc(Logical);
        if Pos('physical id', Line) = 1 then
        begin
          i := Pos(':', Line);
          if i > 0 then
            CurPhysId := StrToIntDef(Trim(Copy(Line, i+1, Length(Line))), -1);
        end;
        if Pos('core id', Line) = 1 then
        begin
          i := Pos(':', Line);
          if i > 0 then
            CurCoreId := StrToIntDef(Trim(Copy(Line, i+1, Length(Line))), -1);
          if (CurPhysId >= 0) and (CurCoreId >= 0) then
          begin
            Found := False;
            for i := 0 to High(PhysicalIds) do
            begin
              if (PhysicalIds[i] = CurPhysId) and (CoreIds[i] = CurCoreId) then
              begin
                Found := True;
                Break;
              end;
            end;
            if not Found then
            begin
              SetLength(PhysicalIds, Length(PhysicalIds) + 1);
              SetLength(CoreIds, Length(CoreIds) + 1);
              PhysicalIds[High(PhysicalIds)] := CurPhysId;
              CoreIds[High(CoreIds)] := CurCoreId;
              Inc(Physical);
            end;
          end;
        end;
      end;
    finally
      CloseFile(F);
    end;
    if Logical = 0 then
      Logical := fpSysConf(_SC_NPROCESSORS_ONLN);
    if Physical = 0 then
      Physical := Logical;
    Result := (Physical > 0) and (Logical > 0);
  except
    Logical := fpSysConf(_SC_NPROCESSORS_ONLN);
    Physical := Logical;
    Result := Logical > 0;
  end;
  {$else}
  // Non-x86: prefer sysconf and treat physical = logical
  Logical := fpSysConf(_SC_NPROCESSORS_ONLN);
  if Logical < 1 then Logical := 1;
  Physical := Logical;
  Result := True;
  {$endif}
end;

function TryReadLinuxSysfsCacheInfoAtBase(const aCpuBase: string; out aCache: TCacheInfo): Boolean;
var
  LCpuBaseWithSep: string;
  LCpuCacheBase: string;
  LDir: string;
  LCpuRec: TSearchRec;
  LIndexRec: TSearchRec;
  LTypeText: string;
  LLevelText: string;
  LSizeText: string;
  LLineSizeText: string;
  LHasAnyValue: Boolean;
  LLevel: Integer;
  LSizeKB: Integer;
  LLineSize: Integer;
begin
  FillChar(aCache, SizeOf(aCache), 0);
  Result := False;
  LHasAnyValue := False;
  if aCpuBase = '' then
    Exit;
  if not DirectoryExists(aCpuBase) then
    Exit;

  LCpuBaseWithSep := IncludeTrailingPathDelimiter(aCpuBase);
  if FindFirst(LCpuBaseWithSep + 'cpu*', faDirectory, LCpuRec) <> 0 then
    Exit;
  try
    repeat
      if (LCpuRec.Name = '.') or (LCpuRec.Name = '..') then
        Continue;
      if (LCpuRec.Attr and faDirectory) = 0 then
        Continue;
      if not IsLinuxCpuDirectoryNameUnix(LCpuRec.Name) then
        Continue;

      LCpuCacheBase := LCpuBaseWithSep + LCpuRec.Name + '/cache';
      if not DirectoryExists(LCpuCacheBase) then
        Continue;
      if FindFirst(LCpuCacheBase + '/index*', faDirectory, LIndexRec) <> 0 then
        Continue;
      try
        repeat
          if (LIndexRec.Name = '.') or (LIndexRec.Name = '..') then
            Continue;
          if (LIndexRec.Attr and faDirectory) = 0 then
            Continue;

          LDir := LCpuCacheBase + '/' + LIndexRec.Name;
          LTypeText := LowerCase(ReadFirstLineTrimmedUnix(LDir + '/type'));
          LLevelText := ReadFirstLineTrimmedUnix(LDir + '/level');
          LSizeText := ReadFirstLineTrimmedUnix(LDir + '/size');
          LLineSizeText := ReadFirstLineTrimmedUnix(LDir + '/coherency_line_size');

          LLevel := StrToIntDef(LLevelText, 0);
          LSizeKB := ParseCacheSizeTextToKB(LSizeText);
          LLineSize := StrToIntDef(LLineSizeText, 0);

          if LLineSize > aCache.LineSize then
            aCache.LineSize := LLineSize;

          if (LLevel <= 0) or (LSizeKB <= 0) then
            Continue;

          LHasAnyValue := True;
          case LLevel of
            1:
              begin
                if LTypeText = 'instruction' then
                begin
                  if LSizeKB > aCache.L1InstrKB then
                    aCache.L1InstrKB := LSizeKB;
                end
                else if LTypeText = 'unified' then
                begin
                  if LSizeKB > aCache.L1DataKB then
                    aCache.L1DataKB := LSizeKB;
                  if LSizeKB > aCache.L1InstrKB then
                    aCache.L1InstrKB := LSizeKB;
                end
                else
                begin
                  if LSizeKB > aCache.L1DataKB then
                    aCache.L1DataKB := LSizeKB;
                end;
              end;
            2:
              begin
                if LSizeKB > aCache.L2KB then
                  aCache.L2KB := LSizeKB;
              end;
            3:
              begin
                if LSizeKB > aCache.L3KB then
                  aCache.L3KB := LSizeKB;
              end;
          end;
        until FindNext(LIndexRec) <> 0;
      finally
        FindClose(LIndexRec);
      end;
    until FindNext(LCpuRec) <> 0;
  finally
    FindClose(LCpuRec);
  end;

  Result := LHasAnyValue or (aCache.LineSize > 0);
end;

function TryReadLinuxSysfsCacheInfo(out aCache: TCacheInfo): Boolean;
begin
  Result := TryReadLinuxSysfsCacheInfoAtBase('/sys/devices/system/cpu', aCache);
end;
{$ENDIF}

{$IFNDEF LINUX}
function TryReadLinuxSysfsCacheInfoAtBase(const aCpuBase: string; out aCache: TCacheInfo): Boolean;
begin
  FillChar(aCache, SizeOf(aCache), 0);
  Result := False;
end;

function TryReadLinuxSysfsCacheInfo(out aCache: TCacheInfo): Boolean;
begin
  FillChar(aCache, SizeOf(aCache), 0);
  Result := False;
end;
{$ENDIF}

function DetectCoreCounts(out Physical, Logical: LongInt): Boolean;
begin
  {$IFDEF LINUX}
  Result := DetectLinuxCores(Physical, Logical);
  if not Result then
  begin
    Logical := fpSysConf(_SC_NPROCESSORS_ONLN);
    if Logical < 1 then Logical := 1;
    Physical := Logical;
    Result := True;
  end;
  {$ELSE}
  Logical := fpSysConf(_SC_NPROCESSORS_ONLN);
  if Logical < 1 then Logical := 1;
  Physical := Logical;
  Result := True;
  {$ENDIF}
end;

end.
