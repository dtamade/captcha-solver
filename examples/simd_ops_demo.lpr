program simd_ops_demo;

{$mode objfpc}{$H+}

uses
  SysUtils,
  fafafa.core.simd,
  fafafa.core.simd.api;

procedure Demo;
const
  CHelloText = 'hello world';
  CWorldText = 'world';
  CAsciiLeft = 'AbCd';
  CAsciiRight = 'aBcD';
var
  LBuf: array[0..63] of Byte;
  LHay: array[0..31] of Byte;
  LNeedle: array[0..7] of Byte;
  LAsciiLeft: array[0..7] of Byte;
  LAsciiRight: array[0..7] of Byte;
  LIndex: Integer;
  LIdx: PtrInt;
begin
  // Fill/Zero
  MemSet(@LBuf[0], SizeOf(LBuf), Ord('A'));
  Writeln('Filled first byte: ', Chr(LBuf[0]));
  MemSet(@LBuf[0], SizeOf(LBuf), 0);
  Writeln('Zeroed first byte: ', LBuf[0]);

  // Copy/Move (允许重叠)
  for LIndex := 0 to High(LBuf) do
    LBuf[LIndex] := LIndex and $FF;
  MemCopy(@LBuf[0], @LBuf[16], 16);
  Writeln('Copy overlap ok: ', LBuf[16], ',', LBuf[31]);

  // FindByte / BytesIndexOf
  FillChar(LHay, SizeOf(LHay), 0);
  FillChar(LNeedle, SizeOf(LNeedle), 0);
  Move(PAnsiChar(AnsiString(CHelloText))^, LHay[0], Length(CHelloText));
  Move(PAnsiChar(AnsiString(CWorldText))^, LNeedle[0], Length(CWorldText));
  LIdx := MemFindByte(@LHay[0], Length(CHelloText), Ord('w'));
  Writeln('FindByte("w") = ', LIdx);
  LIdx := BytesIndexOf(@LHay[0], Length(CHelloText), @LNeedle[0], Length(CWorldText));
  Writeln('BytesIndexOf("world") = ', LIdx);

  // Text façade
  if Utf8Validate(@LHay[0], Length(CHelloText)) then
    Writeln('Utf8Validate("hello world") = True');

  FillChar(LAsciiLeft, SizeOf(LAsciiLeft), 0);
  FillChar(LAsciiRight, SizeOf(LAsciiRight), 0);
  Move(PAnsiChar(AnsiString(CAsciiLeft))^, LAsciiLeft[0], Length(CAsciiLeft));
  Move(PAnsiChar(AnsiString(CAsciiRight))^, LAsciiRight[0], Length(CAsciiRight));
  Writeln('AsciiIEqual("AbCd","aBcD") = ',
    AsciiIEqual(@LAsciiLeft[0], @LAsciiRight[0], Length(CAsciiLeft)));
end;

begin
  try
    Demo;
  except
    on E: Exception do begin
      Writeln('EXCEPTION: ', E.ClassName, ': ', E.Message);
      Halt(1);
    end;
  end;
end.

