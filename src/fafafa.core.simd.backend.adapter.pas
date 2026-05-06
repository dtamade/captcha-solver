unit fafafa.core.simd.backend.adapter;

{$mode objfpc}
{$I fafafa.core.settings.inc}

interface

uses
  fafafa.core.simd.base,
  fafafa.core.simd.backend.iface,
  fafafa.core.simd.dispatch,
  fafafa.core.simd.backend.priority;

// =============================================================================
// SIMD Backend Adapter
// =============================================================================
//
// Purpose:
//   Provides bidirectional conversion between:
//   - Legacy TSimdDispatchTable (flat, 100+ fields)
//   - New TSimdBackendOps (hierarchical, grouped)
//
// Migration Strategy:
//   1. Existing backends continue using TSimdDispatchTable (no changes needed)
//   2. New backends can implement TSimdBackendOps as a partial override surface
//   3. Adapter converts between them transparently and keeps scalar baseline for
//      every unassigned slot
//   4. Gradual migration: convert one backend at a time
//
// This allows parallel development without breaking existing code!
//
// =============================================================================

// Convert new TSimdBackendOps to legacy TSimdDispatchTable
// Use this when registering a backend implemented with new interface
procedure BackendOpsToDispatchTable(const ops: TSimdBackendOps; out table: TSimdDispatchTable);

// Convert legacy TSimdDispatchTable to new TSimdBackendOps
// Use this to access legacy backends via new interface
procedure DispatchTableToBackendOps(const table: TSimdDispatchTable; out ops: TSimdBackendOps);

// Register a backend using the new TSimdBackendOps interface.
// The explicit backend parameter is the source of truth for backend identity and
// canonical text metadata; unassigned function slots keep scalar fallback via
// BackendOpsToDispatchTable.
procedure RegisterBackendOps(backend: TSimdBackend; const ops: TSimdBackendOps);

// Get backend operations in new format (converts from internal dispatch table)
function GetBackendOps(backend: TSimdBackend): TSimdBackendOps;

// Check if a backend is registered (wrapper for compatibility)
function IsBackendOpsRegistered(backend: TSimdBackend): Boolean;

// Fill TSimdBackendOps with scalar implementations (complete version)
// Scalar adapter slots are derived from the canonical dispatch baseline so the
// adapter does not maintain a second handwritten scalar truth source.
procedure FillScalarOps(var ops: TSimdBackendOps);

implementation

function NormalizeBackendInfoForRegistration(aBackend: TSimdBackend;
  const aInfo: TSimdBackendInfo): TSimdBackendInfo;
var
  LCanonicalInfo: TSimdBackendInfo;
begin
  LCanonicalInfo := GetBackendInfo(aBackend);
  Result := aInfo;
  Result.Backend := aBackend;
  Result.Priority := LCanonicalInfo.Priority;
  if Result.Name = '' then
    Result.Name := LCanonicalInfo.Name;
  if Result.Description = '' then
    Result.Description := LCanonicalInfo.Description;
end;

procedure BackendOpsToDispatchTable(const ops: TSimdBackendOps; out table: TSimdDispatchTable);
begin
  // Safety baseline: start from complete scalar table to avoid nil slots.
  // Backend-specific mappings below selectively override accelerated paths.
  table := Default(TSimdDispatchTable);
  FillBaseDispatchTable(table);

  // Copy backend info
  table.Backend := ops.Backend;
  table.BackendInfo := ops.BackendInfo;
  {$DEFINE FAFAFA_SIMD_BACKEND_ADAPTER_FORWARD}
  {$I fafafa.core.simd.backend.adapter.map.inc}
  {$UNDEF FAFAFA_SIMD_BACKEND_ADAPTER_FORWARD}

end;

procedure DispatchTableToBackendOps(const table: TSimdDispatchTable; out ops: TSimdBackendOps);
begin
  // Explicitly initialize managed fields to keep strict zero-hint build policy.
  ops := Default(TSimdBackendOps);

  // Copy backend info
  ops.Backend := table.Backend;
  ops.BackendInfo := table.BackendInfo;
  {$DEFINE FAFAFA_SIMD_BACKEND_ADAPTER_BACKWARD}
  {$I fafafa.core.simd.backend.adapter.map.inc}
  {$UNDEF FAFAFA_SIMD_BACKEND_ADAPTER_BACKWARD}

end;

procedure RegisterBackendOps(backend: TSimdBackend; const ops: TSimdBackendOps);
var
  table: TSimdDispatchTable;
begin
  // Convert new format to legacy format
  BackendOpsToDispatchTable(ops, table);
  table.Backend := backend;
  table.BackendInfo := NormalizeBackendInfoForRegistration(backend, table.BackendInfo);
  // Register using existing system
  RegisterBackend(backend, table);
end;

function GetBackendOps(backend: TSimdBackend): TSimdBackendOps;
var
  LTable: TSimdDispatchTable;
  LCanonicalInfo: TSimdBackendInfo;
begin
  Result := Default(TSimdBackendOps);

  if TryGetRegisteredBackendDispatchTable(backend, LTable) then
  begin
    DispatchTableToBackendOps(LTable, Result);
    Result.Backend := backend;
    Result.BackendInfo.Backend := backend;
    if (Result.BackendInfo.Name = '') or (Result.BackendInfo.Description = '') then
    begin
      LCanonicalInfo := GetBackendInfo(backend);
      if Result.BackendInfo.Name = '' then
        Result.BackendInfo.Name := LCanonicalInfo.Name;
      if Result.BackendInfo.Description = '' then
        Result.BackendInfo.Description := LCanonicalInfo.Description;
    end;
  end
  else
  begin
    ClearBackendOps(Result);
    Result.Backend := backend;
    Result.BackendInfo := GetBackendInfo(backend);
  end;
end;

function IsBackendOpsRegistered(backend: TSimdBackend): Boolean;
begin
  Result := IsBackendRegistered(backend);
end;

procedure FillScalarOps(var ops: TSimdBackendOps);
var
  LScalarTable: TSimdDispatchTable;
begin
  LScalarTable := Default(TSimdDispatchTable);
  FillBaseDispatchTable(LScalarTable);
  DispatchTableToBackendOps(LScalarTable, ops);

  ops.Backend := sbScalar;
  ops.BackendInfo.Backend := sbScalar;
  ops.BackendInfo.Name := 'Scalar';
  ops.BackendInfo.Description := 'Pure scalar reference implementation';
  ops.BackendInfo.Capabilities := [scBasicArithmetic, scComparison, scMathFunctions, scReduction, scLoadStore];
  ops.BackendInfo.Available := True;
  ops.BackendInfo.Priority := GetSimdBackendPriorityValue(sbScalar);
end;

end.
