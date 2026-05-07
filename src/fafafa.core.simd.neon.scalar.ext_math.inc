// === Extended Math Operations ===

function NEONFmaF32x4(const a, b, c: TVecF32x4): TVecF32x4;
var i: Integer;
begin
  for i := 0 to 3 do
    Result.f[i] := a.f[i] * b.f[i] + c.f[i];
end;

function NEONRcpF32x4(const a: TVecF32x4): TVecF32x4;
var i: Integer;
begin
  for i := 0 to 3 do
    Result.f[i] := 1.0 / a.f[i];
end;

function NEONRsqrtF32x4(const a: TVecF32x4): TVecF32x4;
var i: Integer;
begin
  for i := 0 to 3 do
    Result.f[i] := 1.0 / Sqrt(a.f[i]);
end;

function NEONFloorF32x4(const a: TVecF32x4): TVecF32x4;
begin
  // Keep the no-asm NEON lane bit-for-bit aligned with the canonical scalar
  // semantics for special values and signed-zero handling.
  Result := ScalarFloorF32x4(a);
end;

function NEONCeilF32x4(const a: TVecF32x4): TVecF32x4;
begin
  Result := ScalarCeilF32x4(a);
end;

function NEONRoundF32x4(const a: TVecF32x4): TVecF32x4;
begin
  Result := ScalarRoundF32x4(a);
end;

function NEONTruncF32x4(const a: TVecF32x4): TVecF32x4;
begin
  Result := ScalarTruncF32x4(a);
end;

function NEONClampF32x4(const a, minVal, maxVal: TVecF32x4): TVecF32x4;
var i: Integer;
begin
  for i := 0 to 3 do
  begin
    if a.f[i] < minVal.f[i] then
      Result.f[i] := minVal.f[i]
    else if a.f[i] > maxVal.f[i] then
      Result.f[i] := maxVal.f[i]
    else
      Result.f[i] := a.f[i];
  end;
end;
