// === Auto-generated NEON Wrapper Functions (Scalar Fallback) ===
// These wrappers delegate to scalar implementations for 100% coverage

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONAbsF32x16(const a: TVecF32x16): TVecF32x16;
begin
  Result.lo.lo := NEONAbsF32x4(a.lo.lo);
  Result.lo.hi := NEONAbsF32x4(a.lo.hi);
  Result.hi.lo := NEONAbsF32x4(a.hi.lo);
  Result.hi.hi := NEONAbsF32x4(a.hi.hi);
end;

function NEONAbsF32x8(const a: TVecF32x8): TVecF32x8;
begin
  Result.lo := NEONAbsF32x4(a.lo);
  Result.hi := NEONAbsF32x4(a.hi);
end;

function NEONAbsF64x2(const a: TVecF64x2): TVecF64x2;
begin
  Result.d[0] := Abs(a.d[0]);
  Result.d[1] := Abs(a.d[1]);
end;

function NEONAbsF64x4(const a: TVecF64x4): TVecF64x4;
begin
  Result.lo := NEONAbsF64x2(a.lo);
  Result.hi := NEONAbsF64x2(a.hi);
end;

function NEONAbsF64x8(const a: TVecF64x8): TVecF64x8;
begin
  Result.lo := NEONAbsF64x4(a.lo);
  Result.hi := NEONAbsF64x4(a.hi);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONAddF32x16(const a, b: TVecF32x16): TVecF32x16;
begin
  Result.lo.lo := NEONAddF32x4(a.lo.lo, b.lo.lo);
  Result.lo.hi := NEONAddF32x4(a.lo.hi, b.lo.hi);
  Result.hi.lo := NEONAddF32x4(a.hi.lo, b.hi.lo);
  Result.hi.hi := NEONAddF32x4(a.hi.hi, b.hi.hi);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONAddF64x4(const a, b: TVecF64x4): TVecF64x4;
begin
  Result.lo := NEONAddF64x2(a.lo, b.lo);
  Result.hi := NEONAddF64x2(a.hi, b.hi);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONAddF64x8(const a, b: TVecF64x8): TVecF64x8;
begin
  Result.lo := NEONAddF64x4(a.lo, b.lo);
  Result.hi := NEONAddF64x4(a.hi, b.hi);
end;

function NEONAddI32x16(const a, b: TVecI32x16): TVecI32x16;
begin
  Result := ScalarAddI32x16(a, b);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONAddI32x8(const a, b: TVecI32x8): TVecI32x8;
begin
  Result := ScalarAddI32x8(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONAddI64x4(const a, b: TVecI64x4): TVecI64x4;
begin
  Result := ScalarAddI64x4(a, b);
end;

function NEONAddI64x8(const a, b: TVecI64x8): TVecI64x8;
begin
  Result := ScalarAddI64x8(a, b);
end;

// Wide fallback-only integer families intentionally inherit the published
// scalar slots until NEON owns real implementations for these widths.

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONAddU32x4(const a, b: TVecU32x4): TVecU32x4;
begin
  Result := ScalarAddU32x4(a, b);
end;

function NEONAddU32x8(const a, b: TVecU32x8): TVecU32x8;
begin
  Result := ScalarAddU32x8(a, b);
end;

function NEONAddU64x4(const a, b: TVecU64x4): TVecU64x4;
begin
  Result := ScalarAddU64x4(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONAndI32x16(const a, b: TVecI32x16): TVecI32x16;
begin
  Result := ScalarAndI32x16(a, b);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONAndI32x4(const a, b: TVecI32x4): TVecI32x4;
begin
  Result := ScalarAndI32x4(a, b);
end;

function NEONAndI32x8(const a, b: TVecI32x8): TVecI32x8;
begin
  Result := ScalarAndI32x8(a, b);
end;

function NEONAndI64x4(const a, b: TVecI64x4): TVecI64x4;
begin
  Result := ScalarAndI64x4(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONAndI64x8(const a, b: TVecI64x8): TVecI64x8;
begin
  Result := ScalarAndI64x8(a, b);
end;

function NEONAndNotI32x16(const a, b: TVecI32x16): TVecI32x16;
begin
  Result := ScalarAndNotI32x16(a, b);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONAndNotI32x4(const a, b: TVecI32x4): TVecI32x4;
begin
  Result := ScalarAndNotI32x4(a, b);
end;

function NEONAndNotI32x8(const a, b: TVecI32x8): TVecI32x8;
begin
  Result := ScalarAndNotI32x8(a, b);
end;

function NEONAndNotI64x4(const a, b: TVecI64x4): TVecI64x4;
begin
  Result := ScalarAndNotI64x4(a, b);
end;

function NEONAndNotU32x4(const a, b: TVecU32x4): TVecU32x4;
begin
  Result := ScalarAndNotU32x4(a, b);
end;

function NEONAndNotU32x8(const a, b: TVecU32x8): TVecU32x8;
begin
  Result := ScalarAndNotU32x8(a, b);
end;

function NEONAndU32x4(const a, b: TVecU32x4): TVecU32x4;
begin
  Result := ScalarAndU32x4(a, b);
end;

function NEONAndU32x8(const a, b: TVecU32x8): TVecU32x8;
begin
  Result := ScalarAndU32x8(a, b);
end;

function NEONAndU64x4(const a, b: TVecU64x4): TVecU64x4;
begin
  Result := ScalarAndU64x4(a, b);
end;

function NEONCeilF32x16(const a: TVecF32x16): TVecF32x16;
begin
  Result := ScalarCeilF32x16(a);
end;

function NEONCeilF32x8(const a: TVecF32x8): TVecF32x8;
begin
  Result := ScalarCeilF32x8(a);
end;

function NEONCeilF64x2(const a: TVecF64x2): TVecF64x2;
begin
  Result := ScalarCeilF64x2(a);
end;

function NEONCeilF64x4(const a: TVecF64x4): TVecF64x4;
begin
  Result := ScalarCeilF64x4(a);
end;

function NEONCeilF64x8(const a: TVecF64x8): TVecF64x8;
begin
  Result := ScalarCeilF64x8(a);
end;

function NEONClampF32x16(const a, minVal, maxVal: TVecF32x16): TVecF32x16;
begin
  Result.lo.lo := NEONClampF32x4(a.lo.lo, minVal.lo.lo, maxVal.lo.lo);
  Result.lo.hi := NEONClampF32x4(a.lo.hi, minVal.lo.hi, maxVal.lo.hi);
  Result.hi.lo := NEONClampF32x4(a.hi.lo, minVal.hi.lo, maxVal.hi.lo);
  Result.hi.hi := NEONClampF32x4(a.hi.hi, minVal.hi.hi, maxVal.hi.hi);
end;

function NEONClampF32x8(const a, minVal, maxVal: TVecF32x8): TVecF32x8;
begin
  Result.lo := NEONClampF32x4(a.lo, minVal.lo, maxVal.lo);
  Result.hi := NEONClampF32x4(a.hi, minVal.hi, maxVal.hi);
end;

function NEONClampF64x2(const a, minVal, maxVal: TVecF64x2): TVecF64x2;
var i: Integer;
begin
  for i := 0 to 1 do
  begin
    if a.d[i] < minVal.d[i] then
      Result.d[i] := minVal.d[i]
    else if a.d[i] > maxVal.d[i] then
      Result.d[i] := maxVal.d[i]
    else
      Result.d[i] := a.d[i];
  end;
end;

function NEONClampF64x4(const a, minVal, maxVal: TVecF64x4): TVecF64x4;
begin
  Result.lo := NEONClampF64x2(a.lo, minVal.lo, maxVal.lo);
  Result.hi := NEONClampF64x2(a.hi, minVal.hi, maxVal.hi);
end;

function NEONClampF64x8(const a, minVal, maxVal: TVecF64x8): TVecF64x8;
begin
  Result.lo := NEONClampF64x4(a.lo, minVal.lo, maxVal.lo);
  Result.hi := NEONClampF64x4(a.hi, minVal.hi, maxVal.hi);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCombineMask2To4(const aLo, aHi: TMask2): TMask4; inline;
begin
  Result := TMask4((Byte(aLo) and $03) or ((Byte(aHi) and $03) shl 2));
end;

function NEONCombineMask4To8(const aLo, aHi: TMask4): TMask8; inline;
begin
  Result := TMask8((Byte(aLo) and $0F) or ((Byte(aHi) and $0F) shl 4));
end;

function NEONCombineMask8To16(const aLo, aHi: TMask8): TMask16; inline;
begin
  Result := TMask16((Word(aLo) and $00FF) or ((Word(aHi) and $00FF) shl 8));
end;

function NEONCmpLeU64x2Wrapper(const a, b: TVecU64x2): TMask2; inline;
begin
  Result := TMask2(Byte(MASK2_ALL_SET) xor Byte(NEONCmpGtU64x2(a, b)));
end;

function NEONCmpGeU64x2Wrapper(const a, b: TVecU64x2): TMask2; inline;
begin
  Result := TMask2(Byte(MASK2_ALL_SET) xor Byte(NEONCmpLtU64x2(a, b)));
end;

function NEONCmpNeU64x2Wrapper(const a, b: TVecU64x2): TMask2; inline;
begin
  Result := TMask2(Byte(MASK2_ALL_SET) xor Byte(NEONCmpEqU64x2(a, b)));
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}
function NEONCmpEqU32x4(const a, b: TVecU32x4): TMask4; forward;
{$ENDIF}

function NEONCmpNeU32x4Wrapper(const a, b: TVecU32x4): TMask4; inline;
begin
  Result := TMask4(Byte(MASK4_ALL_SET) xor Byte(NEONCmpEqU32x4(a, b)));
end;

function NEONCmpEqI32x8(const a, b: TVecI32x8): TMask8; forward;
function NEONCmpGeI32x8(const a, b: TVecI32x8): TMask8; forward;
function NEONCmpGtI32x8(const a, b: TVecI32x8): TMask8; forward;
function NEONCmpLeI32x8(const a, b: TVecI32x8): TMask8; forward;
function NEONCmpLtI32x8(const a, b: TVecI32x8): TMask8; forward;
function NEONCmpNeI32x8(const a, b: TVecI32x8): TMask8; forward;

function NEONCmpEqF32x16(const a, b: TVecF32x16): TMask16;
begin
  Result := ScalarCmpEqF32x16(a, b);
end;

function NEONCmpEqF32x8(const a, b: TVecF32x8): TMask8;
begin
  Result := ScalarCmpEqF32x8(a, b);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpEqF64x2(const a, b: TVecF64x2): TMask2;
begin
  Result := 0;
  if a.d[0] = b.d[0] then Result := Result or 1;
  if a.d[1] = b.d[1] then Result := Result or 2;
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpEqF64x4(const a, b: TVecF64x4): TMask4;
begin
  Result := ScalarCmpEqF64x4(a, b);
end;

function NEONCmpEqF64x8(const a, b: TVecF64x8): TMask8;
begin
  Result := ScalarCmpEqF64x8(a, b);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpEqI16x8(const a, b: TVecI16x8): TMask8;
begin
  Result := ScalarCmpEqI16x8(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpEqI32x16(const a, b: TVecI32x16): TMask16;
begin
  Result := NEONCombineMask8To16(NEONCmpEqI32x8(a.lo, b.lo), NEONCmpEqI32x8(a.hi, b.hi));
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpEqI32x4(const a, b: TVecI32x4): TMask4;
begin
  Result := ScalarCmpEqI32x4(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpEqI32x8(const a, b: TVecI32x8): TMask8;
begin
  Result := NEONCombineMask4To8(NEONCmpEqI32x4(a.lo, b.lo), NEONCmpEqI32x4(a.hi, b.hi));
end;

function NEONCmpEqI64x4(const a, b: TVecI64x4): TMask4;
begin
  Result := NEONCombineMask2To4(NEONCmpEqI64x2(a.lo, b.lo), NEONCmpEqI64x2(a.hi, b.hi));
end;

function NEONCmpEqI64x8(const a, b: TVecI64x8): TMask8;
begin
  Result := NEONCombineMask4To8(NEONCmpEqI64x4(a.lo, b.lo), NEONCmpEqI64x4(a.hi, b.hi));
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpEqI8x16(const a, b: TVecI8x16): TMask16;
begin
  Result := ScalarCmpEqI8x16(a, b);
end;

function NEONCmpEqU16x8(const a, b: TVecU16x8): TMask8;
begin
  Result := ScalarCmpEqU16x8(a, b);
end;

function NEONCmpEqU32x4(const a, b: TVecU32x4): TMask4;
begin
  Result := ScalarCmpEqU32x4(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpEqU32x8(const a, b: TVecU32x8): TMask8;
begin
  Result := NEONCombineMask4To8(NEONCmpEqU32x4(a.lo, b.lo), NEONCmpEqU32x4(a.hi, b.hi));
end;

function NEONCmpEqU64x4(const a, b: TVecU64x4): TMask4;
begin
  Result := NEONCombineMask2To4(NEONCmpEqU64x2(a.lo, b.lo), NEONCmpEqU64x2(a.hi, b.hi));
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpEqU8x16(const a, b: TVecU8x16): TMask16;
begin
  Result := ScalarCmpEqU8x16(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpGeF32x16(const a, b: TVecF32x16): TMask16;
begin
  Result := ScalarCmpGeF32x16(a, b);
end;

function NEONCmpGeF32x8(const a, b: TVecF32x8): TMask8;
begin
  Result := ScalarCmpGeF32x8(a, b);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpGeF64x2(const a, b: TVecF64x2): TMask2;
begin
  Result := 0;
  if a.d[0] >= b.d[0] then Result := Result or 1;
  if a.d[1] >= b.d[1] then Result := Result or 2;
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpGeF64x4(const a, b: TVecF64x4): TMask4;
begin
  Result := ScalarCmpGeF64x4(a, b);
end;

function NEONCmpGeF64x8(const a, b: TVecF64x8): TMask8;
begin
  Result := ScalarCmpGeF64x8(a, b);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpGeI16x8(const a, b: TVecI16x8): TMask8;
begin
  Result := ScalarCmpGeI16x8(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpGeI32x16(const a, b: TVecI32x16): TMask16;
begin
  Result := NEONCombineMask8To16(NEONCmpGeI32x8(a.lo, b.lo), NEONCmpGeI32x8(a.hi, b.hi));
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpGeI32x4(const a, b: TVecI32x4): TMask4;
begin
  Result := ScalarCmpGeI32x4(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpGeI32x8(const a, b: TVecI32x8): TMask8;
begin
  Result := NEONCombineMask4To8(NEONCmpGeI32x4(a.lo, b.lo), NEONCmpGeI32x4(a.hi, b.hi));
end;

function NEONCmpGeI64x4(const a, b: TVecI64x4): TMask4;
begin
  Result := NEONCombineMask2To4(NEONCmpGeI64x2(a.lo, b.lo), NEONCmpGeI64x2(a.hi, b.hi));
end;

function NEONCmpGeI64x8(const a, b: TVecI64x8): TMask8;
begin
  Result := NEONCombineMask4To8(NEONCmpGeI64x4(a.lo, b.lo), NEONCmpGeI64x4(a.hi, b.hi));
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpGeI8x16(const a, b: TVecI8x16): TMask16;
begin
  Result := ScalarCmpGeI8x16(a, b);
end;

function NEONCmpGeU16x8(const a, b: TVecU16x8): TMask8;
begin
  Result := ScalarCmpGeU16x8(a, b);
end;

function NEONCmpGeU32x4(const a, b: TVecU32x4): TMask4;
begin
  Result := ScalarCmpGeU32x4(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpGeU32x8(const a, b: TVecU32x8): TMask8;
begin
  Result := NEONCombineMask4To8(NEONCmpGeU32x4(a.lo, b.lo), NEONCmpGeU32x4(a.hi, b.hi));
end;

function NEONCmpGeU64x4(const a, b: TVecU64x4): TMask4;
begin
  Result := NEONCombineMask2To4(NEONCmpGeU64x2Wrapper(a.lo, b.lo), NEONCmpGeU64x2Wrapper(a.hi, b.hi));
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpGeU8x16(const a, b: TVecU8x16): TMask16;
begin
  Result := ScalarCmpGeU8x16(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpGtF32x16(const a, b: TVecF32x16): TMask16;
begin
  Result := ScalarCmpGtF32x16(a, b);
end;

function NEONCmpGtF32x8(const a, b: TVecF32x8): TMask8;
begin
  Result := ScalarCmpGtF32x8(a, b);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpGtF64x2(const a, b: TVecF64x2): TMask2;
begin
  Result := 0;
  if a.d[0] > b.d[0] then Result := Result or 1;
  if a.d[1] > b.d[1] then Result := Result or 2;
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpGtF64x4(const a, b: TVecF64x4): TMask4;
begin
  Result := ScalarCmpGtF64x4(a, b);
end;

function NEONCmpGtF64x8(const a, b: TVecF64x8): TMask8;
begin
  Result := ScalarCmpGtF64x8(a, b);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpGtI16x8(const a, b: TVecI16x8): TMask8;
begin
  Result := ScalarCmpGtI16x8(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpGtI32x16(const a, b: TVecI32x16): TMask16;
begin
  Result := NEONCombineMask8To16(NEONCmpGtI32x8(a.lo, b.lo), NEONCmpGtI32x8(a.hi, b.hi));
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpGtI32x4(const a, b: TVecI32x4): TMask4;
begin
  Result := ScalarCmpGtI32x4(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpGtI32x8(const a, b: TVecI32x8): TMask8;
begin
  Result := NEONCombineMask4To8(NEONCmpGtI32x4(a.lo, b.lo), NEONCmpGtI32x4(a.hi, b.hi));
end;

function NEONCmpGtI64x4(const a, b: TVecI64x4): TMask4;
begin
  Result := NEONCombineMask2To4(NEONCmpGtI64x2(a.lo, b.lo), NEONCmpGtI64x2(a.hi, b.hi));
end;

function NEONCmpGtI64x8(const a, b: TVecI64x8): TMask8;
begin
  Result := NEONCombineMask4To8(NEONCmpGtI64x4(a.lo, b.lo), NEONCmpGtI64x4(a.hi, b.hi));
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpGtI8x16(const a, b: TVecI8x16): TMask16;
begin
  Result := ScalarCmpGtI8x16(a, b);
end;

function NEONCmpGtU16x8(const a, b: TVecU16x8): TMask8;
begin
  Result := ScalarCmpGtU16x8(a, b);
end;

function NEONCmpGtU32x4(const a, b: TVecU32x4): TMask4;
begin
  Result := ScalarCmpGtU32x4(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpGtU32x8(const a, b: TVecU32x8): TMask8;
begin
  Result := NEONCombineMask4To8(NEONCmpGtU32x4(a.lo, b.lo), NEONCmpGtU32x4(a.hi, b.hi));
end;

function NEONCmpGtU64x4(const a, b: TVecU64x4): TMask4;
begin
  Result := NEONCombineMask2To4(NEONCmpGtU64x2(a.lo, b.lo), NEONCmpGtU64x2(a.hi, b.hi));
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpGtU8x16(const a, b: TVecU8x16): TMask16;
begin
  Result := ScalarCmpGtU8x16(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpLeF32x16(const a, b: TVecF32x16): TMask16;
begin
  Result := ScalarCmpLeF32x16(a, b);
end;

function NEONCmpLeF32x8(const a, b: TVecF32x8): TMask8;
begin
  Result := ScalarCmpLeF32x8(a, b);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpLeF64x2(const a, b: TVecF64x2): TMask2;
begin
  Result := 0;
  if a.d[0] <= b.d[0] then Result := Result or 1;
  if a.d[1] <= b.d[1] then Result := Result or 2;
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpLeF64x4(const a, b: TVecF64x4): TMask4;
begin
  Result := ScalarCmpLeF64x4(a, b);
end;

function NEONCmpLeF64x8(const a, b: TVecF64x8): TMask8;
begin
  Result := ScalarCmpLeF64x8(a, b);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpLeI16x8(const a, b: TVecI16x8): TMask8;
begin
  Result := ScalarCmpLeI16x8(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpLeI32x16(const a, b: TVecI32x16): TMask16;
begin
  Result := NEONCombineMask8To16(NEONCmpLeI32x8(a.lo, b.lo), NEONCmpLeI32x8(a.hi, b.hi));
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpLeI32x4(const a, b: TVecI32x4): TMask4;
begin
  Result := ScalarCmpLeI32x4(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpLeI32x8(const a, b: TVecI32x8): TMask8;
begin
  Result := NEONCombineMask4To8(NEONCmpLeI32x4(a.lo, b.lo), NEONCmpLeI32x4(a.hi, b.hi));
end;

function NEONCmpLeI64x4(const a, b: TVecI64x4): TMask4;
begin
  Result := NEONCombineMask2To4(NEONCmpLeI64x2(a.lo, b.lo), NEONCmpLeI64x2(a.hi, b.hi));
end;

function NEONCmpLeI64x8(const a, b: TVecI64x8): TMask8;
begin
  Result := NEONCombineMask4To8(NEONCmpLeI64x4(a.lo, b.lo), NEONCmpLeI64x4(a.hi, b.hi));
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpLeI8x16(const a, b: TVecI8x16): TMask16;
begin
  Result := ScalarCmpLeI8x16(a, b);
end;

function NEONCmpLeU16x8(const a, b: TVecU16x8): TMask8;
begin
  Result := ScalarCmpLeU16x8(a, b);
end;

function NEONCmpLeU32x4(const a, b: TVecU32x4): TMask4;
begin
  Result := ScalarCmpLeU32x4(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpLeU32x8(const a, b: TVecU32x8): TMask8;
begin
  Result := NEONCombineMask4To8(NEONCmpLeU32x4(a.lo, b.lo), NEONCmpLeU32x4(a.hi, b.hi));
end;

function NEONCmpLeU64x4(const a, b: TVecU64x4): TMask4;
begin
  Result := NEONCombineMask2To4(NEONCmpLeU64x2Wrapper(a.lo, b.lo), NEONCmpLeU64x2Wrapper(a.hi, b.hi));
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpLeU8x16(const a, b: TVecU8x16): TMask16;
begin
  Result := ScalarCmpLeU8x16(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpLtF32x16(const a, b: TVecF32x16): TMask16;
begin
  Result := ScalarCmpLtF32x16(a, b);
end;

function NEONCmpLtF32x8(const a, b: TVecF32x8): TMask8;
begin
  Result := ScalarCmpLtF32x8(a, b);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpLtF64x2(const a, b: TVecF64x2): TMask2;
begin
  Result := 0;
  if a.d[0] < b.d[0] then Result := Result or 1;
  if a.d[1] < b.d[1] then Result := Result or 2;
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpLtF64x4(const a, b: TVecF64x4): TMask4;
begin
  Result := ScalarCmpLtF64x4(a, b);
end;

function NEONCmpLtF64x8(const a, b: TVecF64x8): TMask8;
begin
  Result := ScalarCmpLtF64x8(a, b);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpLtI16x8(const a, b: TVecI16x8): TMask8;
begin
  Result := ScalarCmpLtI16x8(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpLtI32x16(const a, b: TVecI32x16): TMask16;
begin
  Result := NEONCombineMask8To16(NEONCmpLtI32x8(a.lo, b.lo), NEONCmpLtI32x8(a.hi, b.hi));
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpLtI32x4(const a, b: TVecI32x4): TMask4;
begin
  Result := ScalarCmpLtI32x4(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpLtI32x8(const a, b: TVecI32x8): TMask8;
begin
  Result := NEONCombineMask4To8(NEONCmpLtI32x4(a.lo, b.lo), NEONCmpLtI32x4(a.hi, b.hi));
end;

function NEONCmpLtI64x4(const a, b: TVecI64x4): TMask4;
begin
  Result := NEONCombineMask2To4(NEONCmpLtI64x2(a.lo, b.lo), NEONCmpLtI64x2(a.hi, b.hi));
end;

function NEONCmpLtI64x8(const a, b: TVecI64x8): TMask8;
begin
  Result := NEONCombineMask4To8(NEONCmpLtI64x4(a.lo, b.lo), NEONCmpLtI64x4(a.hi, b.hi));
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpLtI8x16(const a, b: TVecI8x16): TMask16;
begin
  Result := ScalarCmpLtI8x16(a, b);
end;

function NEONCmpLtU16x8(const a, b: TVecU16x8): TMask8;
begin
  Result := ScalarCmpLtU16x8(a, b);
end;

function NEONCmpLtU32x4(const a, b: TVecU32x4): TMask4;
begin
  Result := ScalarCmpLtU32x4(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpLtU32x8(const a, b: TVecU32x8): TMask8;
begin
  Result := NEONCombineMask4To8(NEONCmpLtU32x4(a.lo, b.lo), NEONCmpLtU32x4(a.hi, b.hi));
end;

function NEONCmpLtU64x4(const a, b: TVecU64x4): TMask4;
begin
  Result := NEONCombineMask2To4(NEONCmpLtU64x2(a.lo, b.lo), NEONCmpLtU64x2(a.hi, b.hi));
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpLtU8x16(const a, b: TVecU8x16): TMask16;
begin
  Result := ScalarCmpLtU8x16(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpNeF32x16(const a, b: TVecF32x16): TMask16;
begin
  Result := ScalarCmpNeF32x16(a, b);
end;

function NEONCmpNeF32x8(const a, b: TVecF32x8): TMask8;
begin
  Result := ScalarCmpNeF32x8(a, b);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpNeF64x2(const a, b: TVecF64x2): TMask2;
begin
  Result := 0;
  if a.d[0] <> b.d[0] then Result := Result or 1;
  if a.d[1] <> b.d[1] then Result := Result or 2;
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpNeF64x4(const a, b: TVecF64x4): TMask4;
begin
  Result := ScalarCmpNeF64x4(a, b);
end;

function NEONCmpNeF64x8(const a, b: TVecF64x8): TMask8;
begin
  Result := ScalarCmpNeF64x8(a, b);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpNeI16x8(const a, b: TVecI16x8): TMask8;
begin
  Result := ScalarCmpNeI16x8(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpNeI32x16(const a, b: TVecI32x16): TMask16;
begin
  Result := NEONCombineMask8To16(NEONCmpNeI32x8(a.lo, b.lo), NEONCmpNeI32x8(a.hi, b.hi));
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpNeI32x4(const a, b: TVecI32x4): TMask4;
begin
  Result := ScalarCmpNeI32x4(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpNeI32x8(const a, b: TVecI32x8): TMask8;
begin
  Result := NEONCombineMask4To8(NEONCmpNeI32x4(a.lo, b.lo), NEONCmpNeI32x4(a.hi, b.hi));
end;

function NEONCmpNeI64x4(const a, b: TVecI64x4): TMask4;
begin
  Result := NEONCombineMask2To4(NEONCmpNeI64x2(a.lo, b.lo), NEONCmpNeI64x2(a.hi, b.hi));
end;

function NEONCmpNeI64x8(const a, b: TVecI64x8): TMask8;
begin
  Result := NEONCombineMask4To8(NEONCmpNeI64x4(a.lo, b.lo), NEONCmpNeI64x4(a.hi, b.hi));
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpNeI8x16(const a, b: TVecI8x16): TMask16;
begin
  Result := ScalarCmpNeI8x16(a, b);
end;

function NEONCmpNeU16x8(const a, b: TVecU16x8): TMask8;
begin
  Result := ScalarCmpNeU16x8(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONCmpNeU32x8(const a, b: TVecU32x8): TMask8;
begin
  Result := NEONCombineMask4To8(NEONCmpNeU32x4Wrapper(a.lo, b.lo), NEONCmpNeU32x4Wrapper(a.hi, b.hi));
end;

function NEONCmpNeU64x4(const a, b: TVecU64x4): TMask4;
begin
  Result := NEONCombineMask2To4(NEONCmpNeU64x2Wrapper(a.lo, b.lo), NEONCmpNeU64x2Wrapper(a.hi, b.hi));
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONCmpNeU8x16(const a, b: TVecU8x16): TMask16;
begin
  Result := ScalarCmpNeU8x16(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONDivF32x16(const a, b: TVecF32x16): TVecF32x16;
begin
  Result.lo.lo := NEONDivF32x4(a.lo.lo, b.lo.lo);
  Result.lo.hi := NEONDivF32x4(a.lo.hi, b.lo.hi);
  Result.hi.lo := NEONDivF32x4(a.hi.lo, b.hi.lo);
  Result.hi.hi := NEONDivF32x4(a.hi.hi, b.hi.hi);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONDivF64x4(const a, b: TVecF64x4): TVecF64x4;
begin
  Result.lo := NEONDivF64x2(a.lo, b.lo);
  Result.hi := NEONDivF64x2(a.hi, b.hi);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONDivF64x8(const a, b: TVecF64x8): TVecF64x8;
begin
  Result.lo := NEONDivF64x4(a.lo, b.lo);
  Result.hi := NEONDivF64x4(a.hi, b.hi);
end;

function NEONExtractF32x16(const a: TVecF32x16; index: Integer): Single;
begin
  Result := ScalarExtractF32x16(a, index);
end;

function NEONExtractF32x8(const a: TVecF32x8; index: Integer): Single;
begin
  Result := ScalarExtractF32x8(a, index);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONExtractF64x2(const a: TVecF64x2; index: Integer): Double;
var idx: Integer;
begin
  if index < 0 then idx := 0
  else if index > 1 then idx := 1
  else idx := index;
  Result := a.d[idx];
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONExtractF64x4(const a: TVecF64x4; index: Integer): Double;
begin
  Result := ScalarExtractF64x4(a, index);
end;

function NEONExtractI32x16(const a: TVecI32x16; index: Integer): Int32;
begin
  Result := ScalarExtractI32x16(a, index);
end;

function NEONExtractI32x4(const a: TVecI32x4; index: Integer): Int32;
begin
  Result := ScalarExtractI32x4(a, index);
end;

function NEONExtractI32x8(const a: TVecI32x8; index: Integer): Int32;
begin
  Result := ScalarExtractI32x8(a, index);
end;

function NEONExtractI64x2(const a: TVecI64x2; index: Integer): Int64;
begin
  Result := ScalarExtractI64x2(a, index);
end;

function NEONExtractI64x4(const a: TVecI64x4; index: Integer): Int64;
begin
  Result := ScalarExtractI64x4(a, index);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONFloorF32x16(const a: TVecF32x16): TVecF32x16;
begin
  Result := ScalarFloorF32x16(a);
end;

function NEONFloorF32x8(const a: TVecF32x8): TVecF32x8;
begin
  Result := ScalarFloorF32x8(a);
end;

function NEONFloorF64x2(const a: TVecF64x2): TVecF64x2;
begin
  Result := ScalarFloorF64x2(a);
end;

function NEONFloorF64x4(const a: TVecF64x4): TVecF64x4;
begin
  Result := ScalarFloorF64x4(a);
end;

function NEONFloorF64x8(const a: TVecF64x8): TVecF64x8;
begin
  Result := ScalarFloorF64x8(a);
end;

function NEONFmaF32x16(const a, b, c: TVecF32x16): TVecF32x16;
begin
  Result.lo.lo := NEONFmaF32x4(a.lo.lo, b.lo.lo, c.lo.lo);
  Result.lo.hi := NEONFmaF32x4(a.lo.hi, b.lo.hi, c.lo.hi);
  Result.hi.lo := NEONFmaF32x4(a.hi.lo, b.hi.lo, c.hi.lo);
  Result.hi.hi := NEONFmaF32x4(a.hi.hi, b.hi.hi, c.hi.hi);
end;

function NEONFmaF32x8(const a, b, c: TVecF32x8): TVecF32x8;
begin
  Result.lo := NEONFmaF32x4(a.lo, b.lo, c.lo);
  Result.hi := NEONFmaF32x4(a.hi, b.hi, c.hi);
end;

function NEONFmaF64x2(const a, b, c: TVecF64x2): TVecF64x2;
begin
  // Result = a * b + c
  Result.d[0] := a.d[0] * b.d[0] + c.d[0];
  Result.d[1] := a.d[1] * b.d[1] + c.d[1];
end;

function NEONFmaF64x4(const a, b, c: TVecF64x4): TVecF64x4;
begin
  Result.lo := NEONFmaF64x2(a.lo, b.lo, c.lo);
  Result.hi := NEONFmaF64x2(a.hi, b.hi, c.hi);
end;

function NEONFmaF64x8(const a, b, c: TVecF64x8): TVecF64x8;
begin
  Result.lo := NEONFmaF64x4(a.lo, b.lo, c.lo);
  Result.hi := NEONFmaF64x4(a.hi, b.hi, c.hi);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONInsertF32x16(const a: TVecF32x16; value: Single; index: Integer): TVecF32x16;
begin
  Result := ScalarInsertF32x16(a, value, index);
end;

function NEONInsertF32x8(const a: TVecF32x8; value: Single; index: Integer): TVecF32x8;
begin
  Result := ScalarInsertF32x8(a, value, index);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONInsertF64x2(const a: TVecF64x2; value: Double; index: Integer): TVecF64x2;
var idx: Integer;
begin
  if index < 0 then idx := 0
  else if index > 1 then idx := 1
  else idx := index;
  Result := a;
  Result.d[idx] := value;
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONInsertF64x4(const a: TVecF64x4; value: Double; index: Integer): TVecF64x4;
begin
  Result := ScalarInsertF64x4(a, value, index);
end;

function NEONInsertI32x16(const a: TVecI32x16; value: Int32; index: Integer): TVecI32x16;
begin
  Result := ScalarInsertI32x16(a, value, index);
end;

function NEONInsertI32x4(const a: TVecI32x4; value: Int32; index: Integer): TVecI32x4;
begin
  Result := ScalarInsertI32x4(a, value, index);
end;

function NEONInsertI32x8(const a: TVecI32x8; value: Int32; index: Integer): TVecI32x8;
begin
  Result := ScalarInsertI32x8(a, value, index);
end;

function NEONInsertI64x2(const a: TVecI64x2; value: Int64; index: Integer): TVecI64x2;
begin
  Result := ScalarInsertI64x2(a, value, index);
end;

function NEONInsertI64x4(const a: TVecI64x4; value: Int64; index: Integer): TVecI64x4;
begin
  Result := ScalarInsertI64x4(a, value, index);
end;

function NEONLoadF32x16(p: PSingle): TVecF32x16;
begin
  Result := ScalarLoadF32x16(p);
end;

function NEONLoadF32x8(p: PSingle): TVecF32x8;
begin
  Result := ScalarLoadF32x8(p);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONLoadF64x2(p: PDouble): TVecF64x2;
type
  TDoubleLanes = array[0..1] of Double;
  PDoubleLanes = ^TDoubleLanes;
begin
  Result.d[0] := PDoubleLanes(p)^[0];
  Result.d[1] := PDoubleLanes(p)^[1];
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONLoadF64x4(p: PDouble): TVecF64x4;
begin
  Result := ScalarLoadF64x4(p);
end;

function NEONLoadF64x8(p: PDouble): TVecF64x8;
begin
  Result := ScalarLoadF64x8(p);
end;

function NEONLoadI64x4(p: PInt64): TVecI64x4;
begin
  Result := ScalarLoadI64x4(p);
end;

function NEONMaxF32x16(const a, b: TVecF32x16): TVecF32x16;
begin
  Result.lo.lo := NEONMaxF32x4(a.lo.lo, b.lo.lo);
  Result.lo.hi := NEONMaxF32x4(a.lo.hi, b.lo.hi);
  Result.hi.lo := NEONMaxF32x4(a.hi.lo, b.hi.lo);
  Result.hi.hi := NEONMaxF32x4(a.hi.hi, b.hi.hi);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONMaxF32x8(const a, b: TVecF32x8): TVecF32x8;
begin
  Result.lo := NEONMaxF32x4(a.lo, b.lo);
  Result.hi := NEONMaxF32x4(a.hi, b.hi);
end;

function NEONMaxF64x2(const a, b: TVecF64x2): TVecF64x2;
begin
  if a.d[0] > b.d[0] then Result.d[0] := a.d[0] else Result.d[0] := b.d[0];
  if a.d[1] > b.d[1] then Result.d[1] := a.d[1] else Result.d[1] := b.d[1];
end;

function NEONMaxF64x4(const a, b: TVecF64x4): TVecF64x4;
begin
  Result.lo := NEONMaxF64x2(a.lo, b.lo);
  Result.hi := NEONMaxF64x2(a.hi, b.hi);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONMaxF64x8(const a, b: TVecF64x8): TVecF64x8;
begin
  Result.lo := NEONMaxF64x4(a.lo, b.lo);
  Result.hi := NEONMaxF64x4(a.hi, b.hi);
end;

function NEONMaxI32x16(const a, b: TVecI32x16): TVecI32x16;
begin
  Result := ScalarMaxI32x16(a, b);
end;

function NEONMaxI32x4(const a, b: TVecI32x4): TVecI32x4;
begin
  Result := ScalarMaxI32x4(a, b);
end;

function NEONMaxI32x8(const a, b: TVecI32x8): TVecI32x8;
begin
  Result := ScalarMaxI32x8(a, b);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONMaxU32x4(const a, b: TVecU32x4): TVecU32x4;
begin
  Result := ScalarMaxU32x4(a, b);
end;

function NEONMaxU32x8(const a, b: TVecU32x8): TVecU32x8;
begin
  Result := ScalarMaxU32x8(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONMinF32x16(const a, b: TVecF32x16): TVecF32x16;
begin
  Result.lo.lo := NEONMinF32x4(a.lo.lo, b.lo.lo);
  Result.lo.hi := NEONMinF32x4(a.lo.hi, b.lo.hi);
  Result.hi.lo := NEONMinF32x4(a.hi.lo, b.hi.lo);
  Result.hi.hi := NEONMinF32x4(a.hi.hi, b.hi.hi);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONMinF32x8(const a, b: TVecF32x8): TVecF32x8;
begin
  Result.lo := NEONMinF32x4(a.lo, b.lo);
  Result.hi := NEONMinF32x4(a.hi, b.hi);
end;

function NEONMinF64x2(const a, b: TVecF64x2): TVecF64x2;
begin
  if a.d[0] < b.d[0] then Result.d[0] := a.d[0] else Result.d[0] := b.d[0];
  if a.d[1] < b.d[1] then Result.d[1] := a.d[1] else Result.d[1] := b.d[1];
end;

function NEONMinF64x4(const a, b: TVecF64x4): TVecF64x4;
begin
  Result.lo := NEONMinF64x2(a.lo, b.lo);
  Result.hi := NEONMinF64x2(a.hi, b.hi);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONMinF64x8(const a, b: TVecF64x8): TVecF64x8;
begin
  Result.lo := NEONMinF64x4(a.lo, b.lo);
  Result.hi := NEONMinF64x4(a.hi, b.hi);
end;

function NEONMinI32x16(const a, b: TVecI32x16): TVecI32x16;
begin
  Result := ScalarMinI32x16(a, b);
end;

function NEONMinI32x4(const a, b: TVecI32x4): TVecI32x4;
begin
  Result := ScalarMinI32x4(a, b);
end;

function NEONMinI32x8(const a, b: TVecI32x8): TVecI32x8;
begin
  Result := ScalarMinI32x8(a, b);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONMinU32x4(const a, b: TVecU32x4): TVecU32x4;
begin
  Result := ScalarMinU32x4(a, b);
end;

function NEONMinU32x8(const a, b: TVecU32x8): TVecU32x8;
begin
  Result := ScalarMinU32x8(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONMulF32x16(const a, b: TVecF32x16): TVecF32x16;
begin
  Result.lo.lo := NEONMulF32x4(a.lo.lo, b.lo.lo);
  Result.lo.hi := NEONMulF32x4(a.lo.hi, b.lo.hi);
  Result.hi.lo := NEONMulF32x4(a.hi.lo, b.hi.lo);
  Result.hi.hi := NEONMulF32x4(a.hi.hi, b.hi.hi);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONMulF64x4(const a, b: TVecF64x4): TVecF64x4;
begin
  Result.lo := NEONMulF64x2(a.lo, b.lo);
  Result.hi := NEONMulF64x2(a.hi, b.hi);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONMulF64x8(const a, b: TVecF64x8): TVecF64x8;
begin
  Result.lo := NEONMulF64x4(a.lo, b.lo);
  Result.hi := NEONMulF64x4(a.hi, b.hi);
end;

function NEONMulI32x16(const a, b: TVecI32x16): TVecI32x16;
begin
  Result := ScalarMulI32x16(a, b);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONMulI32x8(const a, b: TVecI32x8): TVecI32x8;
begin
  Result := ScalarMulI32x8(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONMulU32x4(const a, b: TVecU32x4): TVecU32x4;
begin
  Result := ScalarMulU32x4(a, b);
end;

function NEONMulU32x8(const a, b: TVecU32x8): TVecU32x8;
begin
  Result := ScalarMulU32x8(a, b);
end;

function NEONNotI32x16(const a: TVecI32x16): TVecI32x16;
begin
  Result := ScalarNotI32x16(a);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONNotI32x4(const a: TVecI32x4): TVecI32x4;
begin
  Result := ScalarNotI32x4(a);
end;

function NEONNotI32x8(const a: TVecI32x8): TVecI32x8;
begin
  Result := ScalarNotI32x8(a);
end;

function NEONNotI64x4(const a: TVecI64x4): TVecI64x4;
begin
  Result := ScalarNotI64x4(a);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONNotI64x8(const a: TVecI64x8): TVecI64x8;
begin
  Result := ScalarNotI64x8(a);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONNotU32x4(const a: TVecU32x4): TVecU32x4;
begin
  Result := ScalarNotU32x4(a);
end;

function NEONNotU32x8(const a: TVecU32x8): TVecU32x8;
begin
  Result := ScalarNotU32x8(a);
end;

function NEONNotU64x4(const a: TVecU64x4): TVecU64x4;
begin
  Result := ScalarNotU64x4(a);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONOrI32x16(const a, b: TVecI32x16): TVecI32x16;
begin
  Result := ScalarOrI32x16(a, b);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONOrI32x4(const a, b: TVecI32x4): TVecI32x4;
begin
  Result := ScalarOrI32x4(a, b);
end;

function NEONOrI32x8(const a, b: TVecI32x8): TVecI32x8;
begin
  Result := ScalarOrI32x8(a, b);
end;

function NEONOrI64x4(const a, b: TVecI64x4): TVecI64x4;
begin
  Result := ScalarOrI64x4(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONOrI64x8(const a, b: TVecI64x8): TVecI64x8;
begin
  Result := ScalarOrI64x8(a, b);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONOrU32x4(const a, b: TVecU32x4): TVecU32x4;
begin
  Result := ScalarOrU32x4(a, b);
end;

function NEONOrU32x8(const a, b: TVecU32x8): TVecU32x8;
begin
  Result := ScalarOrU32x8(a, b);
end;

function NEONOrU64x4(const a, b: TVecU64x4): TVecU64x4;
begin
  Result := ScalarOrU64x4(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONRcpF64x4(const a: TVecF64x4): TVecF64x4;
begin
  Result := ScalarRcpF64x4(a);
end;

function NEONReduceAddF32x16(const a: TVecF32x16): Single;
begin
  Result := ScalarReduceAddF32x16(a);
end;

function NEONReduceAddF32x8(const a: TVecF32x8): Single;
begin
  Result := ScalarReduceAddF32x8(a);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONReduceAddF64x2(const a: TVecF64x2): Double;
begin
  Result := a.d[0] + a.d[1];
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONReduceAddF64x4(const a: TVecF64x4): Double;
begin
  Result := ScalarReduceAddF64x4(a);
end;

function NEONReduceAddF64x8(const a: TVecF64x8): Double;
begin
  Result := ScalarReduceAddF64x8(a);
end;

function NEONReduceMaxF32x16(const a: TVecF32x16): Single;
begin
  Result := ScalarReduceMaxF32x16(a);
end;

function NEONReduceMaxF32x8(const a: TVecF32x8): Single;
begin
  Result := ScalarReduceMaxF32x8(a);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONReduceMaxF64x2(const a: TVecF64x2): Double;
begin
  if a.d[0] > a.d[1] then Result := a.d[0] else Result := a.d[1];
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONReduceMaxF64x4(const a: TVecF64x4): Double;
begin
  Result := ScalarReduceMaxF64x4(a);
end;

function NEONReduceMaxF64x8(const a: TVecF64x8): Double;
begin
  Result := ScalarReduceMaxF64x8(a);
end;

function NEONReduceMinF32x16(const a: TVecF32x16): Single;
begin
  Result := ScalarReduceMinF32x16(a);
end;

function NEONReduceMinF32x8(const a: TVecF32x8): Single;
begin
  Result := ScalarReduceMinF32x8(a);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONReduceMinF64x2(const a: TVecF64x2): Double;
begin
  if a.d[0] < a.d[1] then Result := a.d[0] else Result := a.d[1];
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONReduceMinF64x4(const a: TVecF64x4): Double;
begin
  Result := ScalarReduceMinF64x4(a);
end;

function NEONReduceMinF64x8(const a: TVecF64x8): Double;
begin
  Result := ScalarReduceMinF64x8(a);
end;

function NEONReduceMulF32x16(const a: TVecF32x16): Single;
begin
  Result := ScalarReduceMulF32x16(a);
end;

function NEONReduceMulF32x8(const a: TVecF32x8): Single;
begin
  Result := ScalarReduceMulF32x8(a);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONReduceMulF64x2(const a: TVecF64x2): Double;
begin
  Result := a.d[0] * a.d[1];
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONReduceMulF64x4(const a: TVecF64x4): Double;
begin
  Result := ScalarReduceMulF64x4(a);
end;

function NEONReduceMulF64x8(const a: TVecF64x8): Double;
begin
  Result := ScalarReduceMulF64x8(a);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONRoundF32x16(const a: TVecF32x16): TVecF32x16;
begin
  Result := ScalarRoundF32x16(a);
end;

function NEONRoundF32x8(const a: TVecF32x8): TVecF32x8;
begin
  Result := ScalarRoundF32x8(a);
end;

function NEONRoundF64x2(const a: TVecF64x2): TVecF64x2;
begin
  Result := ScalarRoundF64x2(a);
end;

function NEONRoundF64x4(const a: TVecF64x4): TVecF64x4;
begin
  Result := ScalarRoundF64x4(a);
end;

function NEONRoundF64x8(const a: TVecF64x8): TVecF64x8;
begin
  Result := ScalarRoundF64x8(a);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONSelectF32x16(const mask: TMask16; const a, b: TVecF32x16): TVecF32x16;
begin
  Result := ScalarSelectF32x16(mask, a, b);
end;

function NEONSelectF32x8(const mask: TVecU32x8; const a, b: TVecF32x8): TVecF32x8;
begin
  Result := ScalarSelectF32x8(mask, a, b);
end;

function NEONSelectF64x4(const mask: TVecU64x4; const a, b: TVecF64x4): TVecF64x4;
begin
  Result := ScalarSelectF64x4(mask, a, b);
end;

function NEONSelectF64x8(const mask: TMask8; const a, b: TVecF64x8): TVecF64x8;
begin
  Result := ScalarSelectF64x8(mask, a, b);
end;

function NEONSelectI32x4(const mask: TVecI32x4; const a, b: TVecI32x4): TVecI32x4;
begin
  Result := ScalarSelectI32x4(mask, a, b);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONShiftLeftI16x8(const a: TVecI16x8; count: Integer): TVecI16x8;
begin
  Result := ScalarShiftLeftI16x8(a, count);
end;

function NEONShiftLeftI32x16(const a: TVecI32x16; count: Integer): TVecI32x16;
begin
  Result := ScalarShiftLeftI32x16(a, count);
end;

function NEONShiftLeftI32x4(const a: TVecI32x4; count: Integer): TVecI32x4;
begin
  Result := ScalarShiftLeftI32x4(a, count);
end;

function NEONShiftLeftI32x8(const a: TVecI32x8; count: Integer): TVecI32x8;
begin
  Result := ScalarShiftLeftI32x8(a, count);
end;

function NEONShiftLeftI64x4(const a: TVecI64x4; count: Integer): TVecI64x4;
begin
  Result := ScalarShiftLeftI64x4(a, count);
end;

function NEONShiftLeftU16x8(const a: TVecU16x8; count: Integer): TVecU16x8;
begin
  Result := ScalarShiftLeftU16x8(a, count);
end;

function NEONShiftLeftU32x4(const a: TVecU32x4; count: Integer): TVecU32x4;
begin
  Result := ScalarShiftLeftU32x4(a, count);
end;

function NEONShiftLeftU32x8(const a: TVecU32x8; count: Integer): TVecU32x8;
begin
  Result := ScalarShiftLeftU32x8(a, count);
end;

function NEONShiftLeftU64x4(const a: TVecU64x4; count: Integer): TVecU64x4;
begin
  Result := ScalarShiftLeftU64x4(a, count);
end;

function NEONShiftRightArithI16x8(const a: TVecI16x8; count: Integer): TVecI16x8;
begin
  Result := ScalarShiftRightArithI16x8(a, count);
end;

function NEONShiftRightArithI32x16(const a: TVecI32x16; count: Integer): TVecI32x16;
begin
  Result := ScalarShiftRightArithI32x16(a, count);
end;

function NEONShiftRightArithI32x4(const a: TVecI32x4; count: Integer): TVecI32x4;
begin
  Result := ScalarShiftRightArithI32x4(a, count);
end;

function NEONShiftRightArithI32x8(const a: TVecI32x8; count: Integer): TVecI32x8;
begin
  Result := ScalarShiftRightArithI32x8(a, count);
end;

function NEONShiftRightI16x8(const a: TVecI16x8; count: Integer): TVecI16x8;
begin
  Result := ScalarShiftRightI16x8(a, count);
end;

function NEONShiftRightI32x16(const a: TVecI32x16; count: Integer): TVecI32x16;
begin
  Result := ScalarShiftRightI32x16(a, count);
end;

function NEONShiftRightI32x4(const a: TVecI32x4; count: Integer): TVecI32x4;
begin
  Result := ScalarShiftRightI32x4(a, count);
end;

function NEONShiftRightI32x8(const a: TVecI32x8; count: Integer): TVecI32x8;
begin
  Result := ScalarShiftRightI32x8(a, count);
end;

function NEONShiftRightI64x4(const a: TVecI64x4; count: Integer): TVecI64x4;
begin
  Result := ScalarShiftRightI64x4(a, count);
end;

function NEONShiftRightArithI64x4(const a: TVecI64x4; count: Integer): TVecI64x4;
begin
  Result := ScalarShiftRightArithI64x4(a, count);
end;

function NEONShiftRightU16x8(const a: TVecU16x8; count: Integer): TVecU16x8;
begin
  Result := ScalarShiftRightU16x8(a, count);
end;

function NEONShiftRightU32x4(const a: TVecU32x4; count: Integer): TVecU32x4;
begin
  Result := ScalarShiftRightU32x4(a, count);
end;

function NEONShiftRightU32x8(const a: TVecU32x8; count: Integer): TVecU32x8;
begin
  Result := ScalarShiftRightU32x8(a, count);
end;

function NEONShiftRightU64x4(const a: TVecU64x4; count: Integer): TVecU64x4;
begin
  Result := ScalarShiftRightU64x4(a, count);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONSplatF32x16(value: Single): TVecF32x16;
begin
  Result := ScalarSplatF32x16(value);
end;

function NEONSplatF32x8(value: Single): TVecF32x8;
begin
  Result := ScalarSplatF32x8(value);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONSplatF64x2(value: Double): TVecF64x2;
begin
  Result.d[0] := value;
  Result.d[1] := value;
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONSplatF64x4(value: Double): TVecF64x4;
begin
  Result := ScalarSplatF64x4(value);
end;

function NEONSplatF64x8(value: Double): TVecF64x8;
begin
  Result := ScalarSplatF64x8(value);
end;

function NEONSplatI64x4(value: Int64): TVecI64x4;
begin
  Result := ScalarSplatI64x4(value);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONSqrtF32x16(const a: TVecF32x16): TVecF32x16;
begin
  Result.lo.lo := NEONSqrtF32x4(a.lo.lo);
  Result.lo.hi := NEONSqrtF32x4(a.lo.hi);
  Result.hi.lo := NEONSqrtF32x4(a.hi.lo);
  Result.hi.hi := NEONSqrtF32x4(a.hi.hi);
end;

function NEONSqrtF32x8(const a: TVecF32x8): TVecF32x8;
begin
  Result.lo := NEONSqrtF32x4(a.lo);
  Result.hi := NEONSqrtF32x4(a.hi);
end;

function NEONSqrtF64x2(const a: TVecF64x2): TVecF64x2;
begin
  Result.d[0] := Sqrt(a.d[0]);
  Result.d[1] := Sqrt(a.d[1]);
end;

function NEONSqrtF64x4(const a: TVecF64x4): TVecF64x4;
begin
  Result.lo := NEONSqrtF64x2(a.lo);
  Result.hi := NEONSqrtF64x2(a.hi);
end;

function NEONSqrtF64x8(const a: TVecF64x8): TVecF64x8;
begin
  Result.lo := NEONSqrtF64x4(a.lo);
  Result.hi := NEONSqrtF64x4(a.hi);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

procedure NEONStoreF32x16(p: PSingle; const a: TVecF32x16);
begin
  ScalarStoreF32x16(p, a);
end;

procedure NEONStoreF32x8(p: PSingle; const a: TVecF32x8);
begin
  ScalarStoreF32x8(p, a);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

procedure NEONStoreF64x2(p: PDouble; const a: TVecF64x2);
type
  TDoubleLanes = array[0..1] of Double;
  PDoubleLanes = ^TDoubleLanes;
begin
  PDoubleLanes(p)^[0] := a.d[0];
  PDoubleLanes(p)^[1] := a.d[1];
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

procedure NEONStoreF64x4(p: PDouble; const a: TVecF64x4);
begin
  ScalarStoreF64x4(p, a);
end;

procedure NEONStoreF64x8(p: PDouble; const a: TVecF64x8);
begin
  ScalarStoreF64x8(p, a);
end;

procedure NEONStoreI64x4(p: PInt64; const a: TVecI64x4);
begin
  ScalarStoreI64x4(p, a);
end;

function NEONSubF32x16(const a, b: TVecF32x16): TVecF32x16;
begin
  Result.lo.lo := NEONSubF32x4(a.lo.lo, b.lo.lo);
  Result.lo.hi := NEONSubF32x4(a.lo.hi, b.lo.hi);
  Result.hi.lo := NEONSubF32x4(a.hi.lo, b.hi.lo);
  Result.hi.hi := NEONSubF32x4(a.hi.hi, b.hi.hi);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONSubF64x4(const a, b: TVecF64x4): TVecF64x4;
begin
  Result.lo := NEONSubF64x2(a.lo, b.lo);
  Result.hi := NEONSubF64x2(a.hi, b.hi);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONSubF64x8(const a, b: TVecF64x8): TVecF64x8;
begin
  Result.lo := NEONSubF64x4(a.lo, b.lo);
  Result.hi := NEONSubF64x4(a.hi, b.hi);
end;

function NEONSubI32x16(const a, b: TVecI32x16): TVecI32x16;
begin
  Result := ScalarSubI32x16(a, b);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONSubI32x8(const a, b: TVecI32x8): TVecI32x8;
begin
  Result := ScalarSubI32x8(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONSubI64x4(const a, b: TVecI64x4): TVecI64x4;
begin
  Result := ScalarSubI64x4(a, b);
end;

function NEONSubI64x8(const a, b: TVecI64x8): TVecI64x8;
begin
  Result := ScalarSubI64x8(a, b);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONSubU32x4(const a, b: TVecU32x4): TVecU32x4;
begin
  Result := ScalarSubU32x4(a, b);
end;

function NEONSubU32x8(const a, b: TVecU32x8): TVecU32x8;
begin
  Result := ScalarSubU32x8(a, b);
end;

function NEONSubU64x4(const a, b: TVecU64x4): TVecU64x4;
begin
  Result := ScalarSubU64x4(a, b);
end;

function NEONTruncF32x16(const a: TVecF32x16): TVecF32x16;
begin
  Result := ScalarTruncF32x16(a);
end;

function NEONTruncF32x8(const a: TVecF32x8): TVecF32x8;
begin
  Result := ScalarTruncF32x8(a);
end;

function NEONTruncF64x2(const a: TVecF64x2): TVecF64x2;
begin
  Result := ScalarTruncF64x2(a);
end;

function NEONTruncF64x4(const a: TVecF64x4): TVecF64x4;
begin
  Result := ScalarTruncF64x4(a);
end;

function NEONTruncF64x8(const a: TVecF64x8): TVecF64x8;
begin
  Result := ScalarTruncF64x8(a);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONXorI32x16(const a, b: TVecI32x16): TVecI32x16;
begin
  Result := ScalarXorI32x16(a, b);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONXorI32x4(const a, b: TVecI32x4): TVecI32x4;
begin
  Result := ScalarXorI32x4(a, b);
end;

function NEONXorI32x8(const a, b: TVecI32x8): TVecI32x8;
begin
  Result := ScalarXorI32x8(a, b);
end;

function NEONXorI64x4(const a, b: TVecI64x4): TVecI64x4;
begin
  Result := ScalarXorI64x4(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONXorI64x8(const a, b: TVecI64x8): TVecI64x8;
begin
  Result := ScalarXorI64x8(a, b);
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONXorU32x4(const a, b: TVecU32x4): TVecU32x4;
begin
  Result := ScalarXorU32x4(a, b);
end;

function NEONXorU32x8(const a, b: TVecU32x8): TVecU32x8;
begin
  Result := ScalarXorU32x8(a, b);
end;

function NEONXorU64x4(const a, b: TVecU64x4): TVecU64x4;
begin
  Result := ScalarXorU64x4(a, b);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONZeroF32x16: TVecF32x16;
begin
  Result := ScalarZeroF32x16;
end;

function NEONZeroF32x8: TVecF32x8;
begin
  Result := ScalarZeroF32x8;
end;

{$IFNDEF FAFAFA_SIMD_NEON_ASM_ENABLED}

function NEONZeroF64x2: TVecF64x2;
begin
  Result := Default(TVecF64x2);
end;

{$ENDIF} // FAFAFA_SIMD_NEON_ASM_ENABLED

function NEONZeroF64x4: TVecF64x4;
begin
  Result := ScalarZeroF64x4;
end;

function NEONZeroF64x8: TVecF64x8;
begin
  Result := ScalarZeroF64x8;
end;

function NEONZeroI64x4: TVecI64x4;
begin
  Result := ScalarZeroI64x4;
end;
