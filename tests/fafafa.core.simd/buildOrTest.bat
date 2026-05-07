@echo off
setlocal EnableExtensions EnableDelayedExpansion

set "ACTION=%~1"
if "%ACTION%"=="" set "ACTION=test"
if not "%~1"=="" shift

set "NORMALIZED_TEST_ARGS="
:collect_args
if "%~1"=="" goto :args_done
if /I "%~1"=="--list" (
  set "NORMALIZED_TEST_ARGS=!NORMALIZED_TEST_ARGS! --list-suites"
) else (
  set "NORMALIZED_TEST_ARGS=!NORMALIZED_TEST_ARGS! %1"
)
shift
goto :collect_args
:args_done

set "ROOT=%SIMD_SCRIPT_ROOT%"
if "%ROOT%"=="" set "ROOT=%~dp0"
if not "%ROOT%"=="" if not "%ROOT:~-1%"=="\" set "ROOT=%ROOT%\"
if not exist "%ROOT%buildOrTest.bat" set "ROOT=%CD%\tests\fafafa.core.simd\"
if not "%ROOT:~-1%"=="\" set "ROOT=%ROOT%\"
set "OUTPUT_ROOT=%SIMD_OUTPUT_ROOT%"
if "%OUTPUT_ROOT%"=="" set "OUTPUT_ROOT=%ROOT%"
set "PROJ=%ROOT%fafafa.core.simd.test.lpi"
set "BIN_DIR=%OUTPUT_ROOT%\bin2"
set "LIB_DIR=%OUTPUT_ROOT%\lib2"
set "TARGET_CPU="
for /f "delims=" %%I in ('fpc -iTP 2^>nul') do if not defined TARGET_CPU set "TARGET_CPU=%%I"
if not defined TARGET_CPU set "TARGET_CPU=nativecpu"
set "TARGET_OS="
for /f "delims=" %%I in ('fpc -iTO 2^>nul') do if not defined TARGET_OS set "TARGET_OS=%%I"
if not defined TARGET_OS set "TARGET_OS=nativeos"
set "UNIT_DIR=%LIB_DIR%\%TARGET_CPU%-%TARGET_OS%"
set "BIN=%BIN_DIR%\fafafa.core.simd.test.exe"
set "LOG_DIR=%OUTPUT_ROOT%\logs"
set "BUILD_LOG=%LOG_DIR%\build.txt"
set "TEST_LOG=%LOG_DIR%\test.txt"
set "GATE_SUMMARY_LOG=%LOG_DIR%\gate_summary.md"
set "GATE_SUMMARY_JSON_LOG=%LOG_DIR%\gate_summary.json"
set "DISPATCH_PREINIT_SMOKE_SRC=%ROOT%fafafa.core.simd.dispatch_preinit_smoke.pas"

if not exist "%BIN_DIR%" mkdir "%BIN_DIR%"
if not exist "%UNIT_DIR%" mkdir "%UNIT_DIR%"
if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"

set "LAZBUILD_EXE=%LAZBUILD%"
if "%LAZBUILD_EXE%"=="" set "LAZBUILD_EXE=%ROOT%..\..\tools\lazbuild.bat"
if not exist "%LAZBUILD_EXE%" set "LAZBUILD_EXE=%ProgramFiles%\Lazarus\lazbuild.exe"
if not exist "%LAZBUILD_EXE%" set "LAZBUILD_EXE=lazbuild"

set "MODE=%FAFAFA_BUILD_MODE%"
if "%MODE%"=="" set "MODE=Release"

if /I "%ACTION%"=="clean" goto :clean
if /I "%ACTION%"=="build" goto :build
if /I "%ACTION%"=="check" goto :check
if /I "%ACTION%"=="test" goto :test
if /I "%ACTION%"=="test-concurrent-repeat" goto :test_concurrent_repeat
if /I "%ACTION%"=="cpuinfo-lazy-repeat" goto :cpuinfo_lazy_repeat
if /I "%ACTION%"=="debug" (
  set "MODE=Debug"
  goto :test
)
if /I "%ACTION%"=="release" (
  goto :release
)
if /I "%ACTION%"=="gate" goto :gate
if /I "%ACTION%"=="gate-strict" goto :gate_strict
if /I "%ACTION%"=="closeout-release" goto :closeout_release
if /I "%ACTION%"=="closeout-release-full" goto :closeout_release_full
if /I "%ACTION%"=="sse2-structure-check" goto :sse2_structure_check
if /I "%ACTION%"=="sse2-contracts" goto :sse2_contracts
if /I "%ACTION%"=="impl-smoke-sse2" goto :impl_smoke_sse2
if /I "%ACTION%"=="impl-smoke-x86" goto :impl_smoke_x86
if /I "%ACTION%"=="impl-smoke-nonx86" goto :impl_smoke_nonx86
if /I "%ACTION%"=="impl-audit-nonx86" goto :impl_audit_nonx86
if /I "%ACTION%"=="key-slot-audit" goto :key_slot_audit
if /I "%ACTION%"=="closeout-host-local" goto :closeout_host_local
if /I "%ACTION%"=="darwin-compile-smoke" goto :darwin_compile_smoke
if /I "%ACTION%"=="evidence-darwin-native" goto :evidence_darwin_native
if /I "%ACTION%"=="import-darwin-native-evidence" goto :import_darwin_native_evidence
if /I "%ACTION%"=="verify-darwin-native-evidence" goto :verify_darwin_native_evidence
if /I "%ACTION%"=="darwin-evidence-preflight" goto :darwin_evidence_preflight
if /I "%ACTION%"=="darwin-evidence-via-gh" goto :darwin_evidence_via_gh
if /I "%ACTION%"=="darwin-evidence-via-public-relay" goto :darwin_evidence_via_public_relay
if /I "%ACTION%"=="darwin-evidence-from-import" goto :darwin_evidence_from_import
if /I "%ACTION%"=="darwin-evidence-via-ssh" goto :darwin_evidence_via_ssh
if /I "%ACTION%"=="import-nonx86-native-evidence" goto :import_nonx86_native_evidence
if /I "%ACTION%"=="closeout-host-local-from-import" goto :closeout_host_local_from_import
if /I "%ACTION%"=="interface-completeness" goto :interface_completeness
if /I "%ACTION%"=="contract-signature" goto :contract_signature
if /I "%ACTION%"=="publicabi-signature" goto :publicabi_signature
if /I "%ACTION%"=="publicabi-smoke" goto :publicabi_smoke
if /I "%ACTION%"=="adapter-sync-pascal" goto :adapter_sync_pascal
if /I "%ACTION%"=="adapter-sync" goto :adapter_sync
if /I "%ACTION%"=="parity-suites" goto :parity_suites
if /I "%ACTION%"=="gate-summary" goto :gate_summary
if /I "%ACTION%"=="gate-summary-sample" goto :gate_summary_sample
if /I "%ACTION%"=="gate-summary-rehearsal" goto :gate_summary_rehearsal
if /I "%ACTION%"=="gate-summary-inject" goto :gate_summary_inject
if /I "%ACTION%"=="gate-summary-rollback" goto :gate_summary_rollback
if /I "%ACTION%"=="gate-summary-backups" goto :gate_summary_backups
if /I "%ACTION%"=="perf-smoke" goto :perf_smoke
if /I "%ACTION%"=="nonx86-optin-list-suites" goto :nonx86_optin_list_suites
if /I "%ACTION%"=="nonx86-ieee754" goto :nonx86_ieee754
if /I "%ACTION%"=="backend-bench" goto :backend_bench
if /I "%ACTION%"=="qemu-nonx86-evidence" goto :qemu_nonx86_evidence
if /I "%ACTION%"=="qemu-cpuinfo-nonx86-evidence" goto :qemu_cpuinfo_nonx86_evidence
if /I "%ACTION%"=="qemu-cpuinfo-nonx86-full-evidence" goto :qemu_cpuinfo_nonx86_full_evidence
if /I "%ACTION%"=="qemu-cpuinfo-nonx86-full-repeat" goto :qemu_cpuinfo_nonx86_full_repeat
if /I "%ACTION%"=="qemu-cpuinfo-nonx86-suite-repeat" goto :qemu_cpuinfo_nonx86_suite_repeat
if /I "%ACTION%"=="qemu-arch-matrix-evidence" goto :qemu_arch_matrix_evidence
if /I "%ACTION%"=="qemu-nonx86-experimental-asm" goto :qemu_nonx86_experimental_asm
if /I "%ACTION%"=="qemu-experimental-compiler-ready" goto :qemu_experimental_compiler_ready
if /I "%ACTION%"=="riscvv-opcode-lane" goto :riscvv_opcode_lane
if /I "%ACTION%"=="qemu-experimental-report" goto :qemu_experimental_report
if /I "%ACTION%"=="qemu-experimental-baseline-check" goto :qemu_experimental_baseline_check
if /I "%ACTION%"=="coverage" goto :coverage
if /I "%ACTION%"=="wiring-sync" goto :wiring_sync
if /I "%ACTION%"=="experimental-intrinsics" goto :experimental_intrinsics
if /I "%ACTION%"=="experimental-intrinsics-tests" goto :experimental_intrinsics_tests
if /I "%ACTION%"=="evidence-win" goto :evidence_win
if /I "%ACTION%"=="win-evidence-preflight" goto :win_evidence_preflight
if /I "%ACTION%"=="verify-win-evidence" (
  set "VERIFY_SCRIPT=%ROOT%verify_windows_b07_evidence.bat"
  set "VERIFY_ARGS=%NORMALIZED_TEST_ARGS%"
  if not exist "%VERIFY_SCRIPT%" (
    echo [EVIDENCE] Missing verifier: %VERIFY_SCRIPT%
    exit /b 2
  )
  if "%VERIFY_ARGS%"=="" (
    call "%VERIFY_SCRIPT%" "%ROOT%logs\windows_b07_gate.log"
  ) else (
    call "%VERIFY_SCRIPT%" %VERIFY_ARGS%
  )
  exit /b %ERRORLEVEL%
)
if /I "%ACTION%"=="evidence-win-verify" (
  set "EVIDENCE_SCRIPT=%ROOT%collect_windows_b07_evidence.bat"
  set "VERIFY_SCRIPT=%ROOT%verify_windows_b07_evidence.bat"
  set "VERIFY_ARGS=%NORMALIZED_TEST_ARGS%"
  if not exist "%EVIDENCE_SCRIPT%" (
    echo [EVIDENCE] Missing collector: %EVIDENCE_SCRIPT%
    exit /b 2
  )
  if not exist "%VERIFY_SCRIPT%" (
    echo [EVIDENCE] Missing verifier: %VERIFY_SCRIPT%
    exit /b 2
  )
  call "%EVIDENCE_SCRIPT%"
  if errorlevel 1 exit /b 1
  if "%VERIFY_ARGS%"=="" (
    call "%VERIFY_SCRIPT%" "%ROOT%logs\windows_b07_gate.log"
  ) else (
    call "%VERIFY_SCRIPT%" %VERIFY_ARGS%
  )
  exit /b %ERRORLEVEL%
)
if /I "%ACTION%"=="finalize-win-evidence" goto :finalize_win_evidence
if /I "%ACTION%"=="win-closeout-3cmd" goto :win_closeout_3cmd
if /I "%ACTION%"=="win-closeout-finalize" goto :win_closeout_finalize

echo Usage: %~nx0 [clean^|build^|check^|test^|test-concurrent-repeat^|cpuinfo-lazy-repeat^|debug^|release^|gate^|gate-strict^|closeout-release^|closeout-release-full^|sse2-structure-check^|sse2-contracts^|impl-smoke-sse2^|impl-smoke-x86^|impl-smoke-nonx86^|impl-audit-nonx86^|key-slot-audit^|closeout-host-local^|darwin-compile-smoke^|evidence-darwin-native^|import-darwin-native-evidence^|verify-darwin-native-evidence^|darwin-evidence-preflight^|darwin-evidence-via-gh^|darwin-evidence-via-public-relay^|darwin-evidence-from-import^|darwin-evidence-via-ssh^|import-nonx86-native-evidence^|closeout-host-local-from-import^|interface-completeness^|contract-signature^|publicabi-signature^|publicabi-smoke^|adapter-sync-pascal^|adapter-sync^|parity-suites^|gate-summary^|gate-summary-sample^|gate-summary-rehearsal^|gate-summary-inject^|gate-summary-rollback^|gate-summary-backups^|perf-smoke^|nonx86-optin-list-suites^|nonx86-ieee754^|backend-bench^|qemu-nonx86-evidence^|qemu-cpuinfo-nonx86-evidence^|qemu-cpuinfo-nonx86-full-evidence^|qemu-cpuinfo-nonx86-full-repeat^|qemu-cpuinfo-nonx86-suite-repeat^|qemu-arch-matrix-evidence^|qemu-nonx86-experimental-asm^|qemu-experimental-compiler-ready^|qemu-experimental-report^|qemu-experimental-baseline-check^|coverage^|wiring-sync^|experimental-intrinsics^|experimental-intrinsics-tests^|evidence-win^|win-evidence-preflight^|verify-win-evidence^|evidence-win-verify^|finalize-win-evidence^|win-closeout-3cmd^|win-closeout-finalize] [test-args...]
echo   Experimental note: default entry chain isolates experimental intrinsics behind dedicated checks.
echo   gate/gate-strict PASS is not blanket release-grade approval for every experimental path.
echo   gate         Fast/base gate for routine SIMD changes
echo   gate-strict  Release/closeout gate with perf, repeats, and evidence checks
echo   closeout-release  Canonical cross-ready closeout entry ^(delegates to shell runner^)
echo   closeout-release-full  Full all-platform closeout entry ^(delegates to shell runner^)
echo   darwin-compile-smoke  Cross-compile Darwin cpuinfo/simd/api units via osxcross ^(delegates to shell runner^)
echo   evidence-darwin-native  Run native Darwin runtime evidence chain on macOS host ^(delegates to shell runner^)
echo   import-darwin-native-evidence  Import external Darwin evidence into fixtures and verify it ^(delegates to shell runner^)
echo   verify-darwin-native-evidence  Verify imported/local Darwin evidence summaries ^(delegates to shell runner^)
echo   darwin-evidence-preflight  Check GitHub macOS workflow/billing availability ^(delegates to shell runner^)
echo   darwin-evidence-via-gh  Dispatch/reuse macOS workflow then import/verify/freeze ^(delegates to shell runner^)
echo   darwin-evidence-via-public-relay  Push committed snapshot to public relay repo, wait for push-triggered macOS workflow, then import/verify/freeze ^(delegates to shell runner^)
echo   darwin-evidence-from-import  Import external Darwin evidence and run Darwin-required freeze-status ^(delegates to shell runner^)
echo   darwin-evidence-via-ssh  Collect Darwin evidence from macOS hosts via SSH/SCP ^(delegates to shell runner^)
echo   qemu-experimental-compiler-ready  Canonical non-x86 backend-asm compiler-ready QEMU lane ^(arm64/riscv64 fail-close^)
echo   sse2-structure-check  Structural guard for SSE2 register/include layout
echo   sse2-contracts  Focused SSE2 moved-surface contract suite
echo   impl-smoke-sse2  Targeted SSE2 structure + contract/backend/runtime/dataplane smoke
echo   impl-smoke-x86  Lightweight bounded x86 implementation smoke via DispatchAPI frontier proofs
echo   impl-smoke-nonx86  Lightweight daily non-x86 implementation smoke
echo   impl-audit-nonx86  Aggregate implementation-side non-x86 audit
echo   key-slot-audit  Audit key non-x86 wide slots against backend-owned/base-scalar expectations
echo   closeout-host-local  Host-local strict closeout ^(non-x86 native evidence fail-close, windows evidence optional^)
echo Suggested flow: check -^> targeted suites -^> gate; use gate-strict before release/closeout.
echo QEMU env: SIMD_QEMU_BUILD_POLICY=always^|if-missing^|skip ^(default: if-missing^)
echo Isolation env: SIMD_OUTPUT_ROOT=C:\temp\simd-run-123 ^(override bin2/lib2/logs root^)
echo Build env: SIMD_ENABLE_NEON_BACKEND=1 ^(compile NEON backend into the test binary for opt-in verification/fallback coverage^)
echo Build env: SIMD_ENABLE_RISCVV_BACKEND=1 ^(compile RISCV-V backend into the test binary for opt-in verification/fallback coverage^)
echo Build env: SIMD_ENABLE_AVX512_BACKEND=1 ^(compile AVX-512 backend into the test binary for opt-in verification^)
echo Darwin GH env: SIMD_DARWIN_EVIDENCE_RUNNER_MODE=hosted^|self-hosted, SIMD_DARWIN_EVIDENCE_X64_RUNS_ON_JSON='["macos-15-intel"]', SIMD_DARWIN_EVIDENCE_AARCH64_RUNS_ON_JSON='["macos-14"]'
echo Darwin public relay env: SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH=1, SIMD_DARWIN_PUBLIC_RELAY_REPO_PATH=C:\path\to\public-repo, SIMD_DARWIN_PUBLIC_RELAY_REPO=owner/public-repo
exit /b 2

:build_log_has_fatal
findstr /c:"Fatal:" /c:"returned an error exitcode" "%BUILD_LOG%" >nul 2>nul
if not errorlevel 1 exit /b 0
exit /b 1

:build_log_has_link
findstr /c:"(9015) Linking" "%BUILD_LOG%" >nul 2>nul
if not errorlevel 1 exit /b 0
exit /b 1

:build_log_has_compiled
findstr /c:"(1008)" "%BUILD_LOG%" >nul 2>nul
if not errorlevel 1 exit /b 0
exit /b 1

:resolve_fpc_exe_from_root
set "FPC_SEARCH_ROOT=%~1"
if "%FPC_SEARCH_ROOT%"=="" exit /b 1
if not exist "%FPC_SEARCH_ROOT%\fpc" exit /b 1
for /d %%V in ("%FPC_SEARCH_ROOT%\fpc\*") do (
  if exist "%%~fV\bin\%TARGET_CPU%-%TARGET_OS%\fpc.exe" (
    set "FPC_EXE=%%~fV\bin\%TARGET_CPU%-%TARGET_OS%\fpc.exe"
    exit /b 0
  )
  if exist "%%~fV\bin\x86_64-win64\fpc.exe" (
    set "FPC_EXE=%%~fV\bin\x86_64-win64\fpc.exe"
    exit /b 0
  )
  if exist "%%~fV\bin\i386-win32\fpc.exe" (
    set "FPC_EXE=%%~fV\bin\i386-win32\fpc.exe"
    exit /b 0
  )
)
exit /b 1

:resolve_fpc_exe
set "FPC_EXE=%FPC_BIN%"
if "%FPC_EXE%"=="" set "FPC_EXE=%FPC%"
if not "%FPC_EXE%"=="" (
  if exist "%FPC_EXE%" exit /b 0
)
for /f "delims=" %%P in ('where fpc.exe 2^>nul') do (
  set "FPC_EXE=%%~fP"
  exit /b 0
)
for /f "delims=" %%P in ('where fpc 2^>nul') do (
  set "FPC_EXE=%%~fP"
  exit /b 0
)
if defined ProgramFiles (
  call :resolve_fpc_exe_from_root "%ProgramFiles%\Lazarus"
  if not errorlevel 1 exit /b 0
)
if defined ProgramW6432 (
  call :resolve_fpc_exe_from_root "%ProgramW6432%\Lazarus"
  if not errorlevel 1 exit /b 0
)
call :resolve_fpc_exe_from_root "C:\Program Files\Lazarus"
if not errorlevel 1 exit /b 0
call :resolve_fpc_exe_from_root "C:\Program Files (x86)\Lazarus"
if not errorlevel 1 exit /b 0
call :resolve_fpc_exe_from_root "C:\lazarus"
if not errorlevel 1 exit /b 0
call :resolve_fpc_exe_from_root "C:\Lazarus"
if not errorlevel 1 exit /b 0
exit /b 1

:test_args_include_list_suites
if "%NORMALIZED_TEST_ARGS%"=="" exit /b 1
if not "%NORMALIZED_TEST_ARGS:--list-suites=%"=="%NORMALIZED_TEST_ARGS%" exit /b 0
exit /b 1

:test_log_has_suite_list
findstr /c:"Available suites:" "%TEST_LOG%" >nul 2>nul
if errorlevel 1 exit /b 1
findstr /c:"TTestCase_" "%TEST_LOG%" >nul 2>nul
if not errorlevel 1 exit /b 0
exit /b 1

:test_log_has_explicit_pass
findstr /c:"Failures: 0" "%TEST_LOG%" >nul 2>nul
if errorlevel 1 exit /b 1
findstr /c:"Errors: 0" "%TEST_LOG%" >nul 2>nul
if errorlevel 1 exit /b 1
findstr /c:"All tests passed!" "%TEST_LOG%" >nul 2>nul
if errorlevel 1 exit /b 1
findstr /c:"ERROR: suite filter matched no tests." "%TEST_LOG%" >nul 2>nul
if not errorlevel 1 exit /b 1
exit /b 0

:test_log_has_failure_markers
findstr /r /c:"Failures:[ ]*[1-9][0-9]*" /c:"Errors:[ ]*[1-9][0-9]*" /c:"Number of failures:[ ]*[1-9][0-9]*" /c:"Number of errors:[ ]*[1-9][0-9]*" /c:"Time:.* E:[1-9][0-9]*" /c:"Time:.* F:[1-9][0-9]*" "%TEST_LOG%" >nul 2>nul
if not errorlevel 1 exit /b 0
findstr /c:"Some tests failed!" "%TEST_LOG%" >nul 2>nul
if not errorlevel 1 exit /b 0
exit /b 1

:normalize_binary
if exist "%BIN%" exit /b 0
if exist "%ROOT%bin2\fafafa.core.simd.test.exe" (
  copy /y "%ROOT%bin2\fafafa.core.simd.test.exe" "%BIN%" >nul
  echo [BUILD] Binary normalized: %ROOT%bin2\fafafa.core.simd.test.exe ^> %BIN%
)
exit /b 0

:clean
echo [CLEAN] Removing %BIN_DIR%, %LIB_DIR%, %LOG_DIR%
if exist "%BIN_DIR%" rmdir /s /q "%BIN_DIR%"
if exist "%LIB_DIR%" rmdir /s /q "%LIB_DIR%"
if exist "%LOG_DIR%" rmdir /s /q "%LOG_DIR%"
if exist "%OUTPUT_ROOT%\nonx86.optin" rmdir /s /q "%OUTPUT_ROOT%\nonx86.optin"
if exist "%OUTPUT_ROOT%\dispatch.preinit.smoke" rmdir /s /q "%OUTPUT_ROOT%\dispatch.preinit.smoke"
if /I not "%OUTPUT_ROOT%"=="%ROOT%" (
  echo [CLEAN] Removing isolated child outputs under %OUTPUT_ROOT%
  if exist "%OUTPUT_ROOT%\bin" rmdir /s /q "%OUTPUT_ROOT%\bin"
  if exist "%OUTPUT_ROOT%\lib" rmdir /s /q "%OUTPUT_ROOT%\lib"
  if exist "%OUTPUT_ROOT%\cpuinfo" rmdir /s /q "%OUTPUT_ROOT%\cpuinfo"
  if exist "%OUTPUT_ROOT%\cpuinfo.x86" rmdir /s /q "%OUTPUT_ROOT%\cpuinfo.x86"
  if exist "%OUTPUT_ROOT%\intrinsics.experimental" rmdir /s /q "%OUTPUT_ROOT%\intrinsics.experimental"
  if exist "%OUTPUT_ROOT%\publicabi" rmdir /s /q "%OUTPUT_ROOT%\publicabi"
  if exist "%OUTPUT_ROOT%\run_all" rmdir /s /q "%OUTPUT_ROOT%\run_all"
)
exit /b 0

:build
echo [BUILD] Project: %PROJ% (mode=%MODE%, output_root=%OUTPUT_ROOT%)
echo. > "%BUILD_LOG%"
if not exist "%BIN_DIR%" mkdir "%BIN_DIR%"
if not exist "%UNIT_DIR%" mkdir "%UNIT_DIR%"
if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"
if /I "%FAFAFA_SKIP_BUILD%"=="1" (
  call :normalize_binary
  if not errorlevel 1 (
    echo [BUILD] SKIPPED ^(FAFAFA_SKIP_BUILD=1^)
    exit /b 0
  )
  echo [BUILD] Missing binary for FAFAFA_SKIP_BUILD=1: %BIN%
  exit /b 2
)
set "LAZBUILD_EXTRA_OPTS="
if /I "%SIMD_SUPPRESS_BUILD_WARNINGS%"=="1" set "LAZBUILD_EXTRA_OPTS=--opt=-vw- --opt=-vh- --opt=-vn-"
if /I "%SIMD_ENABLE_NEON_BACKEND%"=="1" set "LAZBUILD_EXTRA_OPTS=%LAZBUILD_EXTRA_OPTS% --opt=-dSIMD_BACKEND_NEON --opt=-dFAFAFA_SIMD_TEST_REGISTER_NEON_BACKEND"
if /I "%SIMD_ENABLE_RISCVV_BACKEND%"=="1" set "LAZBUILD_EXTRA_OPTS=%LAZBUILD_EXTRA_OPTS% --opt=-dSIMD_RISCV_AVAILABLE --opt=-dSIMD_EXPERIMENTAL_RISCVV --opt=-dSIMD_BACKEND_RISCVV --opt=-dFAFAFA_SIMD_TEST_REGISTER_RISCVV_BACKEND"
if /I "%SIMD_ENABLE_AVX512_BACKEND%"=="1" set "LAZBUILD_EXTRA_OPTS=%LAZBUILD_EXTRA_OPTS% --opt=-dSIMD_BACKEND_AVX512"
if /I "%SIMD_INIT_TRACE%"=="1" set "LAZBUILD_EXTRA_OPTS=%LAZBUILD_EXTRA_OPTS% --opt=-dSIMD_INIT_TRACE"
call "%LAZBUILD_EXE%" --build-mode=%MODE% --build-all "--opt=-FE%BIN_DIR%" "--opt=-FU%UNIT_DIR%" %LAZBUILD_EXTRA_OPTS% "%PROJ%" > "%BUILD_LOG%" 2>&1
set "BUILD_RC=%ERRORLEVEL%"
call :normalize_binary
if /I "%SIMD_SUPPRESS_BUILD_WARNINGS%"=="1" (
  if exist "%BIN%" (
    echo [BUILD] OK
    exit /b 0
  )
  call :build_log_has_compiled
  if not errorlevel 1 (
    echo [BUILD] OK
    exit /b 0
  )
)
set "BUILD_FATAL=0"
call :build_log_has_fatal
if not errorlevel 1 set "BUILD_FATAL=1"
set "BUILD_LINKED=0"
call :build_log_has_link
if not errorlevel 1 set "BUILD_LINKED=1"
set "BUILD_COMPILED=0"
call :build_log_has_compiled
if not errorlevel 1 set "BUILD_COMPILED=1"
if not "%BUILD_RC%"=="0" (
  if "%BUILD_FATAL%"=="0" if "%BUILD_LINKED%"=="1" (
    if exist "%BIN%" goto :build_warn_nonzero_usable_artifact
    if "%BUILD_COMPILED%"=="1" goto :build_warn_nonzero_compiled_summary
  )
  goto :build_failed_from_log
)
if not exist "%BIN%" (
  if "%BUILD_LINKED%"=="1" if "%BUILD_COMPILED%"=="1" goto :build_warn_zero_compiled_summary
  goto :build_failed_missing_binary
)
echo [BUILD] OK
exit /b 0

:build_warn_nonzero_usable_artifact
echo [BUILD] WARN ^(lazbuild rc=%BUILD_RC% but artifact/build log are usable^)
echo [BUILD] OK
exit /b 0

:build_warn_nonzero_compiled_summary
echo [BUILD] WARN ^(lazbuild rc=%BUILD_RC% and compile/link summary is present; expected binary path probe missed: %BIN%^)
echo [BUILD] OK
exit /b 0

:build_warn_zero_compiled_summary
echo [BUILD] WARN ^(compile/link summary is present; expected binary path probe missed: %BIN%^)
echo [BUILD] OK
exit /b 0

:build_failed_from_log
echo [BUILD] FAILED ^(see %BUILD_LOG%^)
type "%BUILD_LOG%"
exit /b 1

:build_failed_missing_binary
echo [BUILD] FAILED ^(binary missing after build: %BIN%^)
type "%BUILD_LOG%"
exit /b 1

:check
call :build
if errorlevel 1 exit /b 1
findstr /r /c:"src\fafafa\.core\.simd\..*Warning:" /c:"src\fafafa\.core\.simd\..*Hint:" "%BUILD_LOG%" | findstr /v /c:"src\fafafa.core.simd.intrinsics.avx2.pas" >nul 2>nul
if not errorlevel 1 (
  echo [CHECK] Found warnings/hints from stable SIMD units in build log
  type "%BUILD_LOG%"
  exit /b 1
)
findstr /r /c:"src\fafafa\.core\.simd\..*Warning:" /c:"src\fafafa\.core\.simd\..*Hint:" "%BUILD_LOG%" | findstr /c:"src\fafafa.core.simd.intrinsics.avx2.pas" >nul 2>nul
if not errorlevel 1 echo [CHECK] Ignoring experimental intrinsics hints from src\fafafa.core.simd.intrinsics.avx2.pas
echo [CHECK] OK (no SIMD-unit warnings/hints on stable path)

echo [CHECK] Backend adapter sync ^(python-only^)
set "SIMD_ADAPTER_SYNC_SKIP_BUILD=1"
set "SIMD_ADAPTER_SYNC_PASCAL_SMOKE=0"
call :adapter_sync
set "ADAPTER_SYNC_RC=%ERRORLEVEL%"
set "SIMD_ADAPTER_SYNC_SKIP_BUILD="
set "SIMD_ADAPTER_SYNC_PASCAL_SMOKE="
if not "%ADAPTER_SYNC_RC%"=="0" exit /b %ADAPTER_SYNC_RC%

call :register_include_check
if errorlevel 1 exit /b 1

call :sse2_structure_check
if errorlevel 1 exit /b 1

call :suite_manifest_check
if errorlevel 1 exit /b 1

call "%ROOT%buildOrTest.bat" nonx86-optin-list-suites
if errorlevel 1 exit /b 1

call :run_dispatch_preinit_smoke_internal
if errorlevel 1 exit /b 1

if /I "%SIMD_CHECK_WIRING_SYNC%"=="1" (
  echo [CHECK] Optional wiring-sync enabled
  call "%ROOT%buildOrTest.bat" wiring-sync
  if errorlevel 1 exit /b 1
) else (
  echo [CHECK] SKIP optional wiring-sync ^(set SIMD_CHECK_WIRING_SYNC=1 to enable^)
)

call :register_truthfulness_check 0
if errorlevel 1 exit /b 1

if /I "%SIMD_CHECK_EXPERIMENTAL%"=="0" (
  echo [CHECK] SKIP optional experimental isolation ^(set SIMD_CHECK_EXPERIMENTAL=1 to enable^)
) else (
  echo [CHECK] Experimental intrinsics isolation
  call "%ROOT%buildOrTest.bat" experimental-intrinsics
  if errorlevel 1 exit /b 1
)

exit /b 0

:register_include_check
set "REGISTER_INCLUDE_SCRIPT=%ROOT%check_backend_register_include_consistency.py"
if not exist "%REGISTER_INCLUDE_SCRIPT%" (
  echo [REGISTER-INCLUDE] Missing checker: %REGISTER_INCLUDE_SCRIPT%
  exit /b 2
)

where py >nul 2>nul
if not errorlevel 1 (
  echo [REGISTER-INCLUDE] Running: py -3 %REGISTER_INCLUDE_SCRIPT% --summary-line
  py -3 "%REGISTER_INCLUDE_SCRIPT%" --summary-line
  exit /b %ERRORLEVEL%
)

where python >nul 2>nul
if not errorlevel 1 (
  echo [REGISTER-INCLUDE] Running: python %REGISTER_INCLUDE_SCRIPT% --summary-line
  python "%REGISTER_INCLUDE_SCRIPT%" --summary-line
  exit /b %ERRORLEVEL%
)

echo [REGISTER-INCLUDE] FAILED (python runtime not found; tried py and python)
exit /b 2

:sse2_structure_check
set "SSE2_STRUCTURE_SCRIPT=%ROOT%check_sse2_structure.py"
if not exist "%SSE2_STRUCTURE_SCRIPT%" (
  echo [SSE2-STRUCTURE] Missing checker: %SSE2_STRUCTURE_SCRIPT%
  exit /b 2
)

where py >nul 2>nul
if not errorlevel 1 (
  echo [SSE2-STRUCTURE] Running: py -3 %SSE2_STRUCTURE_SCRIPT% --summary-line
  py -3 "%SSE2_STRUCTURE_SCRIPT%" --summary-line
  exit /b %ERRORLEVEL%
)

where python >nul 2>nul
if not errorlevel 1 (
  echo [SSE2-STRUCTURE] Running: python %SSE2_STRUCTURE_SCRIPT% --summary-line
  python "%SSE2_STRUCTURE_SCRIPT%" --summary-line
  exit /b %ERRORLEVEL%
)

echo [SSE2-STRUCTURE] FAILED (python runtime not found; tried py and python)
exit /b 2

:sse2_contracts
call "%ROOT%buildOrTest.bat" test --suite=TTestCase_SSE2Contracts
if errorlevel 1 exit /b 1
exit /b 0

:register_truthfulness_check
set "REGISTER_TRUTH_SCRIPT=%ROOT%check_nonx86_register_truthfulness.py"
set "REGISTER_TRUTH_STRICT=%~1"
set "REGISTER_TRUTH_ARGS="
set "REGISTER_TRUTH_RAN=0"
if /I "%REGISTER_TRUTH_STRICT%"=="1" set "REGISTER_TRUTH_ARGS=--strict"

if not exist "%REGISTER_TRUTH_SCRIPT%" (
  echo [REG-TRUTH] Missing checker: %REGISTER_TRUTH_SCRIPT%
  exit /b 2
)

if /I "%SIMD_ENABLE_NEON_BACKEND%"=="1" (
  set "REGISTER_TRUTH_RAN=1"
  where py >nul 2>nul
  if not errorlevel 1 (
    echo [REG-TRUTH] Running: py -3 %REGISTER_TRUTH_SCRIPT% --backend neon --summary-line %REGISTER_TRUTH_ARGS%
    py -3 "%REGISTER_TRUTH_SCRIPT%" --backend neon --summary-line %REGISTER_TRUTH_ARGS%
    if errorlevel 1 exit /b %ERRORLEVEL%
  ) else (
    where python >nul 2>nul
    if not errorlevel 1 (
      echo [REG-TRUTH] Running: python %REGISTER_TRUTH_SCRIPT% --backend neon --summary-line %REGISTER_TRUTH_ARGS%
      python "%REGISTER_TRUTH_SCRIPT%" --backend neon --summary-line %REGISTER_TRUTH_ARGS%
      if errorlevel 1 exit /b %ERRORLEVEL%
    ) else (
      echo [REG-TRUTH] FAILED (python runtime not found; tried py and python)
      exit /b 2
    )
  )
)

if /I "%SIMD_ENABLE_RISCVV_BACKEND%"=="1" (
  set "REGISTER_TRUTH_RAN=1"
  where py >nul 2>nul
  if not errorlevel 1 (
    echo [REG-TRUTH] Running: py -3 %REGISTER_TRUTH_SCRIPT% --backend riscvv --summary-line %REGISTER_TRUTH_ARGS%
    py -3 "%REGISTER_TRUTH_SCRIPT%" --backend riscvv --summary-line %REGISTER_TRUTH_ARGS%
    if errorlevel 1 exit /b %ERRORLEVEL%
  ) else (
    where python >nul 2>nul
    if not errorlevel 1 (
      echo [REG-TRUTH] Running: python %REGISTER_TRUTH_SCRIPT% --backend riscvv --summary-line %REGISTER_TRUTH_ARGS%
      python "%REGISTER_TRUTH_SCRIPT%" --backend riscvv --summary-line %REGISTER_TRUTH_ARGS%
      if errorlevel 1 exit /b %ERRORLEVEL%
    ) else (
      echo [REG-TRUTH] FAILED (python runtime not found; tried py and python)
      exit /b 2
    )
  )
)

if /I "%REGISTER_TRUTH_RAN%"=="0" (
  echo [REG-TRUTH] SKIP ^(enable SIMD_ENABLE_NEON_BACKEND=1 or SIMD_ENABLE_RISCVV_BACKEND=1^)
)
exit /b 0

:suite_manifest_check
set "SUITE_MANIFEST_SCRIPT=%ROOT%check_suite_manifest_sync.py"
if not exist "%SUITE_MANIFEST_SCRIPT%" (
  echo [SUITE-MANIFEST] Missing checker: %SUITE_MANIFEST_SCRIPT%
  exit /b 2
)

where py >nul 2>nul
if not errorlevel 1 (
  echo [SUITE-MANIFEST] Running: py -3 %SUITE_MANIFEST_SCRIPT% --summary-line
  py -3 "%SUITE_MANIFEST_SCRIPT%" --summary-line
  exit /b %ERRORLEVEL%
)

where python >nul 2>nul
if not errorlevel 1 (
  echo [SUITE-MANIFEST] Running: python %SUITE_MANIFEST_SCRIPT% --summary-line
  python "%SUITE_MANIFEST_SCRIPT%" --summary-line
  exit /b %ERRORLEVEL%
)

echo [SUITE-MANIFEST] FAILED (python runtime not found; tried py and python)
exit /b 2

:interface_completeness
set "INTERFACE_SCRIPT=%ROOT%check_interface_implementation_completeness.py"
if not exist "%INTERFACE_SCRIPT%" (
  echo [INTERFACE-CHECK] Missing checker: %INTERFACE_SCRIPT%
  exit /b 2
)
if "%SIMD_INTERFACE_COMPLETENESS_STRICT_LEVEL%"=="" set "SIMD_INTERFACE_COMPLETENESS_STRICT_LEVEL=p2"
if "%SIMD_INTERFACE_COMPLETENESS_JSON_FILE%"=="" set "SIMD_INTERFACE_COMPLETENESS_JSON_FILE=%LOG_DIR%\interface_completeness.json"
if "%SIMD_INTERFACE_COMPLETENESS_MD_FILE%"=="" set "SIMD_INTERFACE_COMPLETENESS_MD_FILE=%LOG_DIR%\interface_completeness.md"

where py >nul 2>nul
if not errorlevel 1 (
  echo [INTERFACE-CHECK] Running: py -3 %INTERFACE_SCRIPT% --strict --strict-level "%SIMD_INTERFACE_COMPLETENESS_STRICT_LEVEL%" --json-file "%SIMD_INTERFACE_COMPLETENESS_JSON_FILE%" --md-file "%SIMD_INTERFACE_COMPLETENESS_MD_FILE%"
  py -3 "%INTERFACE_SCRIPT%" --strict --strict-level "%SIMD_INTERFACE_COMPLETENESS_STRICT_LEVEL%" --json-file "%SIMD_INTERFACE_COMPLETENESS_JSON_FILE%" --md-file "%SIMD_INTERFACE_COMPLETENESS_MD_FILE%"
  exit /b %ERRORLEVEL%
)

where python >nul 2>nul
if not errorlevel 1 (
  echo [INTERFACE-CHECK] Running: python %INTERFACE_SCRIPT% --strict --strict-level "%SIMD_INTERFACE_COMPLETENESS_STRICT_LEVEL%" --json-file "%SIMD_INTERFACE_COMPLETENESS_JSON_FILE%" --md-file "%SIMD_INTERFACE_COMPLETENESS_MD_FILE%"
  python "%INTERFACE_SCRIPT%" --strict --strict-level "%SIMD_INTERFACE_COMPLETENESS_STRICT_LEVEL%" --json-file "%SIMD_INTERFACE_COMPLETENESS_JSON_FILE%" --md-file "%SIMD_INTERFACE_COMPLETENESS_MD_FILE%"
  exit /b %ERRORLEVEL%
)

echo [INTERFACE-CHECK] FAILED (python runtime not found; tried py and python)
exit /b 2

:contract_signature
set "CONTRACT_SCRIPT=%ROOT%check_dispatch_contract_signature.py"
if not exist "%CONTRACT_SCRIPT%" (
  echo [DISPATCH-CONTRACT] Missing checker: %CONTRACT_SCRIPT%
  exit /b 2
)
if "%SIMD_DISPATCH_CONTRACT_JSON_FILE%"=="" set "SIMD_DISPATCH_CONTRACT_JSON_FILE=%LOG_DIR%\dispatch_contract_signature.json"

where py >nul 2>nul
if not errorlevel 1 (
  echo [DISPATCH-CONTRACT] Running: py -3 %CONTRACT_SCRIPT% --summary-line --json-file "%SIMD_DISPATCH_CONTRACT_JSON_FILE%"
  py -3 "%CONTRACT_SCRIPT%" --summary-line --json-file "%SIMD_DISPATCH_CONTRACT_JSON_FILE%"
  exit /b %ERRORLEVEL%
)

where python >nul 2>nul
if not errorlevel 1 (
  echo [DISPATCH-CONTRACT] Running: python %CONTRACT_SCRIPT% --summary-line --json-file "%SIMD_DISPATCH_CONTRACT_JSON_FILE%"
  python "%CONTRACT_SCRIPT%" --summary-line --json-file "%SIMD_DISPATCH_CONTRACT_JSON_FILE%"
  exit /b %ERRORLEVEL%
)

echo [DISPATCH-CONTRACT] FAILED (python runtime not found; tried py and python)
exit /b 2

:publicabi_signature
set "PUBLIC_ABI_SCRIPT=%ROOT%check_public_abi_signature.py"
if not exist "%PUBLIC_ABI_SCRIPT%" (
  echo [PUBLIC-ABI] Missing checker: %PUBLIC_ABI_SCRIPT%
  exit /b 2
)
if "%SIMD_PUBLIC_ABI_JSON_FILE%"=="" set "SIMD_PUBLIC_ABI_JSON_FILE=%LOG_DIR%\public_abi_signature.json"

where py >nul 2>nul
if not errorlevel 1 (
  echo [PUBLIC-ABI] Running: py -3 %PUBLIC_ABI_SCRIPT% --summary-line --json-file "%SIMD_PUBLIC_ABI_JSON_FILE%"
  py -3 "%PUBLIC_ABI_SCRIPT%" --summary-line --json-file "%SIMD_PUBLIC_ABI_JSON_FILE%"
  exit /b %ERRORLEVEL%
)

where python >nul 2>nul
if not errorlevel 1 (
  echo [PUBLIC-ABI] Running: python %PUBLIC_ABI_SCRIPT% --summary-line --json-file "%SIMD_PUBLIC_ABI_JSON_FILE%"
  python "%PUBLIC_ABI_SCRIPT%" --summary-line --json-file "%SIMD_PUBLIC_ABI_JSON_FILE%"
  exit /b %ERRORLEVEL%
)

echo [PUBLIC-ABI] FAILED (python runtime not found; tried py and python)
exit /b 2

:publicabi_smoke
for %%I in ("%ROOT%..\fafafa.core.simd.publicabi\.") do set "PUBLICABI_RUNNER_DIR=%%~fI"
if not "%PUBLICABI_RUNNER_DIR:~-1%"=="\" set "PUBLICABI_RUNNER_DIR=%PUBLICABI_RUNNER_DIR%\"
set "PUBLICABI_RUNNER=%PUBLICABI_RUNNER_DIR%BuildOrTest.bat"
if not exist "%PUBLICABI_RUNNER%" (
  echo [PUBLICABI] Missing runner: %PUBLICABI_RUNNER%
  exit /b 2
)
if "%TESTS_ROOT%"=="" set "TESTS_ROOT=%ROOT%.."
set "PUBLICABI_OUTPUT_ROOT="
if /I "%OUTPUT_ROOT%"=="%ROOT%" (
  set "PUBLICABI_OUTPUT_ROOT=%TESTS_ROOT%\fafafa.core.simd.publicabi"
) else (
  set "PUBLICABI_OUTPUT_ROOT=%OUTPUT_ROOT%\publicabi"
)
set "PREV_SIMD_OUTPUT_ROOT=%SIMD_OUTPUT_ROOT%"
set "SIMD_OUTPUT_ROOT=%PUBLICABI_OUTPUT_ROOT%"
pushd "%PUBLICABI_RUNNER_DIR%" >nul
call "BuildOrTest.bat" test
set "PUBLICABI_RC=%ERRORLEVEL%"
popd >nul
set "SIMD_OUTPUT_ROOT=%PREV_SIMD_OUTPUT_ROOT%"
set "PREV_SIMD_OUTPUT_ROOT="
set "PUBLICABI_OUTPUT_ROOT="
set "PUBLICABI_RUNNER_DIR="
exit /b %PUBLICABI_RC%

:adapter_sync_pascal
echo [ADAPTER-SYNC-PASCAL] suite=TTestCase_DispatchAPI
call "%ROOT%buildOrTest.bat" test --suite=TTestCase_DispatchAPI
if errorlevel 1 exit /b 1
exit /b 0

:adapter_sync
if /I "%SIMD_ADAPTER_SYNC_SKIP_BUILD%"=="1" (
  echo [ADAPTER-SYNC] SKIP build ^(SIMD_ADAPTER_SYNC_SKIP_BUILD=1^)
) else (
  call :build
  if errorlevel 1 exit /b 1
)

if /I "%SIMD_ADAPTER_SYNC_PASCAL_SMOKE%"=="0" (
  echo [ADAPTER-SYNC] SKIP Pascal smoke ^(SIMD_ADAPTER_SYNC_PASCAL_SMOKE=0^)
) else (
  call :adapter_sync_pascal
  if errorlevel 1 exit /b 1
)

set "ADAPTER_SYNC_SCRIPT=%ROOT%check_backend_adapter_sync.py"
if not exist "%ADAPTER_SYNC_SCRIPT%" (
  echo [ADAPTER-SYNC] Missing checker: %ADAPTER_SYNC_SCRIPT%
  exit /b 2
)

set "ADAPTER_SYNC_NO_STRICT="
if /I "%SIMD_ADAPTER_SYNC_STRICT%"=="0" set "ADAPTER_SYNC_NO_STRICT=--no-strict"

where py >nul 2>nul
if not errorlevel 1 (
  echo [ADAPTER-SYNC] Running: py -3 %ADAPTER_SYNC_SCRIPT% --summary-line %ADAPTER_SYNC_NO_STRICT%
  echo [ADAPTER-SYNC] Checker now also verifies CSV spec ^<-> generated include drift, dispatch slot existence, and FillBaseDispatchTable coverage.
  py -3 "%ADAPTER_SYNC_SCRIPT%" --summary-line %ADAPTER_SYNC_NO_STRICT%
  exit /b %ERRORLEVEL%
)

where python >nul 2>nul
if not errorlevel 1 (
  echo [ADAPTER-SYNC] Running: python %ADAPTER_SYNC_SCRIPT% --summary-line %ADAPTER_SYNC_NO_STRICT%
  echo [ADAPTER-SYNC] Checker now also verifies CSV spec ^<-> generated include drift, dispatch slot existence, and FillBaseDispatchTable coverage.
  python "%ADAPTER_SYNC_SCRIPT%" --summary-line %ADAPTER_SYNC_NO_STRICT%
  exit /b %ERRORLEVEL%
)

echo [ADAPTER-SYNC] FAILED (python runtime not found; tried py and python)
exit /b 2

:parity_suites
call "%ROOT%buildOrTest.bat" test --suite=TTestCase_DispatchAPI
if errorlevel 1 exit /b 1
call "%ROOT%buildOrTest.bat" test --suite=TTestCase_DirectDispatch
if errorlevel 1 exit /b 1
call "%ROOT%buildOrTest.bat" test --suite=TTestCase_DirectDispatchConcurrent
if errorlevel 1 exit /b 1
echo [PARITY] OK
exit /b 0

:coverage
set "COVERAGE_SCRIPT=%ROOT%check_intrinsics_coverage.py"
set "COVERAGE_ARGS="
if /I "%SIMD_COVERAGE_STRICT_EXTRA%"=="1" set "COVERAGE_ARGS=%COVERAGE_ARGS% --strict-extra"
if /I "%SIMD_COVERAGE_REQUIRE_AVX2%"=="1" set "COVERAGE_ARGS=%COVERAGE_ARGS% --require-avx2"
if /I "%SIMD_COVERAGE_REQUIRE_EXPERIMENTAL%"=="1" set "COVERAGE_ARGS=%COVERAGE_ARGS% --require-experimental"
if /I "%SIMD_COVERAGE_REQUIRE_NONX86_EXPERIMENTAL%"=="1" set "COVERAGE_ARGS=%COVERAGE_ARGS% --require-nonx86-experimental"
if not exist "%COVERAGE_SCRIPT%" (
  echo [COVERAGE] Missing checker: %COVERAGE_SCRIPT%
  exit /b 2
)

where py >nul 2>nul
if not errorlevel 1 (
  echo [COVERAGE] Running: py -3 %COVERAGE_SCRIPT% %COVERAGE_ARGS%
  py -3 "%COVERAGE_SCRIPT%" %COVERAGE_ARGS%
  exit /b %ERRORLEVEL%
)

where python >nul 2>nul
if not errorlevel 1 (
  echo [COVERAGE] Running: python %COVERAGE_SCRIPT% %COVERAGE_ARGS%
  python "%COVERAGE_SCRIPT%" %COVERAGE_ARGS%
  exit /b %ERRORLEVEL%
)

echo [COVERAGE] FAILED (python runtime not found; tried py and python)
exit /b 2


:experimental_intrinsics
set "EXPERIMENTAL_SCRIPT=%ROOT%check_intrinsics_experimental_status.py"
if not exist "%EXPERIMENTAL_SCRIPT%" (
  echo [EXPERIMENTAL] Missing checker: %EXPERIMENTAL_SCRIPT%
  exit /b 2
)

where py >nul 2>nul
if not errorlevel 1 (
  echo [EXPERIMENTAL] Running: py -3 %EXPERIMENTAL_SCRIPT%
  py -3 "%EXPERIMENTAL_SCRIPT%"
  exit /b %ERRORLEVEL%
)

where python >nul 2>nul
if not errorlevel 1 (
  echo [EXPERIMENTAL] Running: python %EXPERIMENTAL_SCRIPT%
  python "%EXPERIMENTAL_SCRIPT%"
  exit /b %ERRORLEVEL%
)

echo [EXPERIMENTAL] FAILED (python runtime not found; tried py and python)
exit /b 2

:experimental_intrinsics_tests
set "EXPERIMENTAL_TESTS_RUNNER=%ROOT%..\fafafa.core.simd.intrinsics.experimental\BuildOrTest.sh"
if not exist "%EXPERIMENTAL_TESTS_RUNNER%" (
  echo [EXPERIMENTAL-TESTS] Missing runner: %EXPERIMENTAL_TESTS_RUNNER%
  exit /b 2
)
set "EXPERIMENTAL_OUTPUT_ROOT="
if /I "%OUTPUT_ROOT%"=="%ROOT%" (
  set "EXPERIMENTAL_OUTPUT_ROOT=%TESTS_ROOT%\fafafa.core.simd.intrinsics.experimental"
) else (
  set "EXPERIMENTAL_OUTPUT_ROOT=%OUTPUT_ROOT%\intrinsics.experimental"
)
where bash >nul 2>nul
if errorlevel 1 (
  echo [EXPERIMENTAL-TESTS] FAILED ^(bash runtime not found; native batch experimental runner parity is not guaranteed^)
  exit /b 2
)
set "PREV_SIMD_OUTPUT_ROOT=%SIMD_OUTPUT_ROOT%"
set "SIMD_OUTPUT_ROOT=%EXPERIMENTAL_OUTPUT_ROOT%"
echo [EXPERIMENTAL-TESTS] Running: bash %EXPERIMENTAL_TESTS_RUNNER% test-all
bash "%EXPERIMENTAL_TESTS_RUNNER%" test-all
set "EXPERIMENTAL_TESTS_RC=%ERRORLEVEL%"
set "SIMD_OUTPUT_ROOT=%PREV_SIMD_OUTPUT_ROOT%"
set "PREV_SIMD_OUTPUT_ROOT="
set "EXPERIMENTAL_OUTPUT_ROOT="
exit /b %EXPERIMENTAL_TESTS_RC%


:wiring_sync
set "WIRING_SYNC_SCRIPT=%ROOT%check_nonx86_wiring_sync.py"
set "WIRING_SYNC_ARGS="
if /I "%SIMD_WIRING_SYNC_STRICT_EXTRA%"=="1" set "WIRING_SYNC_ARGS=--strict-extra"
if not exist "%WIRING_SYNC_SCRIPT%" (
  echo [WIRING-SYNC] Missing checker: %WIRING_SYNC_SCRIPT%
  exit /b 2
)

where py >nul 2>nul
if not errorlevel 1 (
  echo [WIRING-SYNC] Running: py -3 %WIRING_SYNC_SCRIPT% %WIRING_SYNC_ARGS%
  py -3 "%WIRING_SYNC_SCRIPT%" %WIRING_SYNC_ARGS%
  exit /b %ERRORLEVEL%
)

where python >nul 2>nul
if not errorlevel 1 (
  echo [WIRING-SYNC] Running: python %WIRING_SYNC_SCRIPT% %WIRING_SYNC_ARGS%
  python "%WIRING_SYNC_SCRIPT%" %WIRING_SYNC_ARGS%
  exit /b %ERRORLEVEL%
)

echo [WIRING-SYNC] FAILED (python runtime not found; tried py and python)
exit /b 2

:check_heap_leaks
findstr /r /c:"^[1-9][0-9]* unfreed memory blocks" "%TEST_LOG%" >nul 2>nul
if not errorlevel 1 (
  echo [LEAK] FAILED: heaptrc reports unfreed blocks
  type "%TEST_LOG%"
  exit /b 1
)
echo [LEAK] OK
exit /b 0

:release
set "MODE=Release"
call :test
if errorlevel 1 exit /b 1
if /I "%SIMD_RELEASE_STRICT_GATE%"=="0" (
  echo [RELEASE] SKIP strict gate ^(SIMD_RELEASE_STRICT_GATE=0^)
  exit /b 0
)
echo [RELEASE] Running strict gate ^(set SIMD_RELEASE_STRICT_GATE=0 to skip^)
call "%ROOT%buildOrTest.bat" gate-strict
exit /b %ERRORLEVEL%

:test
call :build
if errorlevel 1 exit /b 1

if not exist "%BIN%" (
  echo [TEST] Missing binary: %BIN%
  exit /b 2
)

echo [TEST] Running: %BIN%%NORMALIZED_TEST_ARGS%
echo. > "%TEST_LOG%"
"%BIN%" %NORMALIZED_TEST_ARGS% > "%TEST_LOG%" 2>&1
set "TEST_RC=%ERRORLEVEL%"
set "TEST_LIST_SUITES_MODE=0"
call :test_args_include_list_suites
if not errorlevel 1 set "TEST_LIST_SUITES_MODE=1"
set "TEST_LISTING_VALID=0"
call :test_log_has_suite_list
if not errorlevel 1 set "TEST_LISTING_VALID=1"
if not "%TEST_RC%"=="0" (
  if "%TEST_LIST_SUITES_MODE%"=="1" if "%TEST_LISTING_VALID%"=="1" (
    echo [TEST] WARN ^(suite list output present despite rc=%TEST_RC%^)
    set "TEST_RC=0"
  )
)
if "%TEST_LIST_SUITES_MODE%"=="1" if "%TEST_LISTING_VALID%"=="1" (
  type "%TEST_LOG%"
  echo [TEST] OK
  exit /b 0
)
call :test_log_has_explicit_pass
set "EXPLICIT_PASS_RC=%ERRORLEVEL%"
if /I "%SIMD_BATCH_DEBUG%"=="1" echo [DEBUG] explicit_pass_rc="%EXPLICIT_PASS_RC%" test_rc="%TEST_RC%"
if "%EXPLICIT_PASS_RC%"=="0" (
  if not "%TEST_RC%"=="0" echo [TEST] WARN ^(runner rc=%TEST_RC% but log shows explicit pass; normalizing to 0^)
  set "TEST_RC=0"
)
if not "%TEST_RC%"=="0" (
  if /I "%SIMD_BATCH_DEBUG%"=="1" echo [DEBUG] entering_test_rc_failure_branch test_rc="%TEST_RC%"
  echo [TEST] FAILED ^(see %TEST_LOG%^)
  type "%TEST_LOG%"
  exit /b 1
)
if /I "%SIMD_BATCH_DEBUG%"=="1" echo [DEBUG] before_invalid_option_check
findstr /b /c:"Invalid option" "%TEST_LOG%" >nul 2>nul
set "INVALID_OPTION_RC=%ERRORLEVEL%"
if /I "%SIMD_BATCH_DEBUG%"=="1" echo [DEBUG] invalid_option_rc="%INVALID_OPTION_RC%" test_rc="%TEST_RC%"
if "%INVALID_OPTION_RC%"=="0" (
  echo [TEST] FAILED: unsupported test argument ^(see %TEST_LOG%^)
  type "%TEST_LOG%"
  exit /b 2
)
if /I "%SIMD_BATCH_DEBUG%"=="1" echo [DEBUG] before_failure_markers_check
call :test_log_has_failure_markers
set "FAILURE_MARKERS_RC=%ERRORLEVEL%"
if /I "%SIMD_BATCH_DEBUG%"=="1" echo [DEBUG] failure_markers_rc="%FAILURE_MARKERS_RC%" test_rc="%TEST_RC%"
if "%FAILURE_MARKERS_RC%"=="0" (
  echo [TEST] FAILED: test runner reports failures/errors ^(see %TEST_LOG%^)
  type "%TEST_LOG%"
  exit /b 1
)
echo [TEST] OK

call :check_heap_leaks
exit /b %ERRORLEVEL%

:test_concurrent_repeat
set "REPEAT_ROUNDS="
if not "%NORMALIZED_TEST_ARGS%"=="" set "REPEAT_ROUNDS=%NORMALIZED_TEST_ARGS:~1%"
if "%REPEAT_ROUNDS%"=="" set "REPEAT_ROUNDS=%SIMD_CONCURRENT_REPEAT_ROUNDS%"
if "%REPEAT_ROUNDS%"=="" set "REPEAT_ROUNDS=10"
if /I "%SIMD_BATCH_DEBUG%"=="1" echo [DEBUG] repeat_rounds="%REPEAT_ROUNDS%" normalized_test_args="%NORMALIZED_TEST_ARGS%"
set /a REPEAT_ROUNDS_NUM=%REPEAT_ROUNDS% >nul 2>nul
if errorlevel 1 (
  echo [REPEAT] Invalid rounds: %REPEAT_ROUNDS% ^(expect positive integer^)
  exit /b 2
)
if "%REPEAT_ROUNDS_NUM%"=="0" (
  echo [REPEAT] Invalid rounds: %REPEAT_ROUNDS% ^(expect positive integer^)
  exit /b 2
)
if not "%REPEAT_ROUNDS_NUM%"=="%REPEAT_ROUNDS%" (
  echo [REPEAT] Invalid rounds: %REPEAT_ROUNDS% ^(expect positive integer^)
  exit /b 2
)
set "REPEAT_ROUNDS=%REPEAT_ROUNDS_NUM%"

call :build
if errorlevel 1 exit /b 1

for /L %%I in (1,1,%REPEAT_ROUNDS%) do (
  echo [REPEAT] %%I/%REPEAT_ROUNDS% suite=TTestCase_SimdConcurrent
  echo. > "%TEST_LOG%"
  "%BIN%" --suite=TTestCase_SimdConcurrent > "%TEST_LOG%" 2>&1
  set "REPEAT_TEST_RC=!ERRORLEVEL!"
  call :test_log_has_explicit_pass
  set "REPEAT_EXPLICIT_PASS_RC=!ERRORLEVEL!"
  if /I "!SIMD_BATCH_DEBUG!"=="1" echo [DEBUG] repeat_explicit_pass_rc=!REPEAT_EXPLICIT_PASS_RC! repeat_test_rc=!REPEAT_TEST_RC!
  if "!REPEAT_EXPLICIT_PASS_RC!"=="0" (
    if not "!REPEAT_TEST_RC!"=="0" echo [TEST] WARN ^(suite=TTestCase_SimdConcurrent rc=!REPEAT_TEST_RC! but log shows explicit pass; normalizing to 0^)
    set "REPEAT_TEST_RC=0"
  )
  if not "!REPEAT_TEST_RC!"=="0" (
    echo [TEST] FAILED ^(see %TEST_LOG%^)
    type "%TEST_LOG%"
    exit /b 1
  )
  findstr /b /c:"Invalid option" "%TEST_LOG%" >nul 2>nul
  set "REPEAT_INVALID_OPTION_RC=!ERRORLEVEL!"
  if /I "!SIMD_BATCH_DEBUG!"=="1" echo [DEBUG] repeat_invalid_option_rc=!REPEAT_INVALID_OPTION_RC! repeat_test_rc=!REPEAT_TEST_RC!
  if "!REPEAT_INVALID_OPTION_RC!"=="0" (
    echo [TEST] FAILED: unsupported test argument ^(see %TEST_LOG%^)
    type "%TEST_LOG%"
    exit /b 2
  )
  call :test_log_has_failure_markers
  set "REPEAT_FAILURE_MARKERS_RC=!ERRORLEVEL!"
  if /I "!SIMD_BATCH_DEBUG!"=="1" echo [DEBUG] repeat_failure_markers_rc=!REPEAT_FAILURE_MARKERS_RC! repeat_test_rc=!REPEAT_TEST_RC!
  if "!REPEAT_FAILURE_MARKERS_RC!"=="0" (
    echo [TEST] FAILED: test runner reports failures/errors ^(see %TEST_LOG%^)
    type "%TEST_LOG%"
    exit /b 1
  )
  call :check_heap_leaks
  if errorlevel 1 exit /b 1
  copy /y "%TEST_LOG%" "%LOG_DIR%\repeat.TTestCase_SimdConcurrent.%%I.txt" >nul
)

echo [REPEAT] OK suite=TTestCase_SimdConcurrent rounds=%REPEAT_ROUNDS%
exit /b 0

:cpuinfo_lazy_repeat
set "TESTS_ROOT=%ROOT%.."
set "CPUINFO_RUNNER=%TESTS_ROOT%\fafafa.core.simd.cpuinfo\buildOrTest.bat"
if /I "%OUTPUT_ROOT%"=="%ROOT%" (
  set "CPUINFO_OUTPUT_ROOT=%TESTS_ROOT%\fafafa.core.simd.cpuinfo"
) else (
  set "CPUINFO_OUTPUT_ROOT=%OUTPUT_ROOT%\cpuinfo"
)
set "CPUINFO_TEST_LOG=%CPUINFO_OUTPUT_ROOT%\logs\test.txt"
set "CPUINFO_LOG_DIR=%CPUINFO_OUTPUT_ROOT%\logs"

if not exist "%CPUINFO_RUNNER%" (
  echo [CPUINFO-LAZY] Missing runner: %CPUINFO_RUNNER%
  exit /b 2
)

set "CPUINFO_REPEAT_ROUNDS="
if not "%NORMALIZED_TEST_ARGS%"=="" set "CPUINFO_REPEAT_ROUNDS=%NORMALIZED_TEST_ARGS:~1%"
if "%CPUINFO_REPEAT_ROUNDS%"=="" set "CPUINFO_REPEAT_ROUNDS=%SIMD_CPUINFO_LAZY_REPEAT_ROUNDS%"
if "%CPUINFO_REPEAT_ROUNDS%"=="" set "CPUINFO_REPEAT_ROUNDS=5"
if /I "%SIMD_BATCH_DEBUG%"=="1" echo [DEBUG] cpuinfo_repeat_rounds="%CPUINFO_REPEAT_ROUNDS%" normalized_test_args="%NORMALIZED_TEST_ARGS%"
set /a CPUINFO_REPEAT_ROUNDS_NUM=%CPUINFO_REPEAT_ROUNDS% >nul 2>nul
if errorlevel 1 (
  echo [CPUINFO-LAZY] Invalid rounds: %CPUINFO_REPEAT_ROUNDS% ^(expect positive integer^)
  exit /b 2
)
if "%CPUINFO_REPEAT_ROUNDS_NUM%"=="0" (
  echo [CPUINFO-LAZY] Invalid rounds: %CPUINFO_REPEAT_ROUNDS% ^(expect positive integer^)
  exit /b 2
)
if not "%CPUINFO_REPEAT_ROUNDS_NUM%"=="%CPUINFO_REPEAT_ROUNDS%" (
  echo [CPUINFO-LAZY] Invalid rounds: %CPUINFO_REPEAT_ROUNDS% ^(expect positive integer^)
  exit /b 2
)
set "CPUINFO_REPEAT_ROUNDS=%CPUINFO_REPEAT_ROUNDS_NUM%"

set "SIMD_OUTPUT_ROOT=%CPUINFO_OUTPUT_ROOT%"
call "%CPUINFO_RUNNER%" test --list-suites
if errorlevel 1 exit /b 1

findstr /c:"TTestCase_LazyCPUInfo" "%CPUINFO_TEST_LOG%" >nul 2>nul
if errorlevel 1 (
  echo [CPUINFO-LAZY] Missing suite TTestCase_LazyCPUInfo ^(see %CPUINFO_TEST_LOG%^)
  exit /b 2
)

for /L %%I in (1,1,%CPUINFO_REPEAT_ROUNDS%) do (
  echo [CPUINFO-LAZY] %%I/%CPUINFO_REPEAT_ROUNDS% suite=TTestCase_LazyCPUInfo
  set "SIMD_OUTPUT_ROOT=%CPUINFO_OUTPUT_ROOT%"
  call "%CPUINFO_RUNNER%" test --suite=TTestCase_LazyCPUInfo
  if errorlevel 1 exit /b 1
  copy /y "%CPUINFO_TEST_LOG%" "%CPUINFO_LOG_DIR%\repeat.TTestCase_LazyCPUInfo.%%I.txt" >nul
)

echo [CPUINFO-LAZY] OK suite=TTestCase_LazyCPUInfo rounds=%CPUINFO_REPEAT_ROUNDS%
exit /b 0

:nonx86_optin_list_suites
call :run_nonx86_optin_list_suites_for neon
if errorlevel 1 exit /b 1
call :run_nonx86_optin_list_suites_for riscvv
exit /b %ERRORLEVEL%

:run_nonx86_optin_list_suites_for
if "%~1"=="" (
  echo [NONX86-OPTIN] Missing backend selector
  exit /b 2
)
if /I "%OUTPUT_ROOT%"=="%ROOT%" (
  set "NONX86_OPTIN_OUTPUT_ROOT=%ROOT%nonx86.optin\%~1"
) else (
  set "NONX86_OPTIN_OUTPUT_ROOT=%OUTPUT_ROOT%\nonx86.optin\%~1"
)
set "PREV_SIMD_OUTPUT_ROOT=%SIMD_OUTPUT_ROOT%"
set "PREV_SIMD_ENABLE_NEON_BACKEND=%SIMD_ENABLE_NEON_BACKEND%"
set "PREV_SIMD_ENABLE_RISCVV_BACKEND=%SIMD_ENABLE_RISCVV_BACKEND%"
set "SIMD_OUTPUT_ROOT=%NONX86_OPTIN_OUTPUT_ROOT%"
if /I "%~1"=="neon" (
  set "SIMD_ENABLE_NEON_BACKEND=1"
  set "SIMD_ENABLE_RISCVV_BACKEND="
) else if /I "%~1"=="riscvv" (
  set "SIMD_ENABLE_NEON_BACKEND="
  set "SIMD_ENABLE_RISCVV_BACKEND=1"
) else (
  echo [NONX86-OPTIN] Unknown backend: %~1
  set "SIMD_OUTPUT_ROOT=%PREV_SIMD_OUTPUT_ROOT%"
  set "SIMD_ENABLE_NEON_BACKEND=%PREV_SIMD_ENABLE_NEON_BACKEND%"
  set "SIMD_ENABLE_RISCVV_BACKEND=%PREV_SIMD_ENABLE_RISCVV_BACKEND%"
  exit /b 2
)
echo [NONX86-OPTIN] %~1: test --list-suites
call "%ROOT%buildOrTest.bat" test --list-suites
set "NONX86_OPTIN_RC=%ERRORLEVEL%"
set "SIMD_OUTPUT_ROOT=%PREV_SIMD_OUTPUT_ROOT%"
set "SIMD_ENABLE_NEON_BACKEND=%PREV_SIMD_ENABLE_NEON_BACKEND%"
set "SIMD_ENABLE_RISCVV_BACKEND=%PREV_SIMD_ENABLE_RISCVV_BACKEND%"
set "PREV_SIMD_OUTPUT_ROOT="
set "PREV_SIMD_ENABLE_NEON_BACKEND="
set "PREV_SIMD_ENABLE_RISCVV_BACKEND="
set "NONX86_OPTIN_OUTPUT_ROOT="
exit /b %NONX86_OPTIN_RC%

:run_dispatch_preinit_smoke_internal
if not exist "%DISPATCH_PREINIT_SMOKE_SRC%" (
  echo [DISPATCH-PREINIT] Missing smoke source: %DISPATCH_PREINIT_SMOKE_SRC%
  exit /b 2
)
set "DISPATCH_PREINIT_OUTPUT_ROOT=%OUTPUT_ROOT%\dispatch.preinit.smoke"
if /I "%OUTPUT_ROOT%"=="%ROOT%" set "DISPATCH_PREINIT_OUTPUT_ROOT=%ROOT%dispatch.preinit.smoke"
set "DISPATCH_PREINIT_BIN_DIR=%DISPATCH_PREINIT_OUTPUT_ROOT%\bin"
set "DISPATCH_PREINIT_LIB_DIR=%DISPATCH_PREINIT_OUTPUT_ROOT%\lib\%TARGET_CPU%-%TARGET_OS%"
set "DISPATCH_PREINIT_LOG_DIR=%DISPATCH_PREINIT_OUTPUT_ROOT%\logs"
set "DISPATCH_PREINIT_BUILD_LOG=%DISPATCH_PREINIT_LOG_DIR%\build.txt"
set "DISPATCH_PREINIT_TEST_LOG=%DISPATCH_PREINIT_LOG_DIR%\test.txt"
set "DISPATCH_PREINIT_BIN=%DISPATCH_PREINIT_BIN_DIR%\fafafa.core.simd.dispatch_preinit_smoke.exe"
if not exist "%DISPATCH_PREINIT_BIN_DIR%" mkdir "%DISPATCH_PREINIT_BIN_DIR%"
if not exist "%DISPATCH_PREINIT_LIB_DIR%" mkdir "%DISPATCH_PREINIT_LIB_DIR%"
if not exist "%DISPATCH_PREINIT_LOG_DIR%" mkdir "%DISPATCH_PREINIT_LOG_DIR%"
echo [DISPATCH-PREINIT] Building standalone smoke: %DISPATCH_PREINIT_SMOKE_SRC%
call :resolve_fpc_exe
if errorlevel 1 (
  echo [DISPATCH-PREINIT] BUILD FAILED ^(fpc compiler not found; set FPC_BIN/FPC or install Lazarus/FPC^) > "%DISPATCH_PREINIT_BUILD_LOG%"
  echo [DISPATCH-PREINIT] BUILD FAILED ^(see %DISPATCH_PREINIT_BUILD_LOG%^)
  type "%DISPATCH_PREINIT_BUILD_LOG%"
  exit /b 2
)
"%FPC_EXE%" -B -Mobjfpc -Scghi -O3 -Fi"%ROOT%..\..\src" -Fu"%ROOT%..\..\src" -Fu"%ROOT%" -FE"%DISPATCH_PREINIT_BIN_DIR%" -FU"%DISPATCH_PREINIT_LIB_DIR%" "%DISPATCH_PREINIT_SMOKE_SRC%" > "%DISPATCH_PREINIT_BUILD_LOG%" 2>&1
if errorlevel 1 (
  echo [DISPATCH-PREINIT] BUILD FAILED ^(see %DISPATCH_PREINIT_BUILD_LOG%^)
  type "%DISPATCH_PREINIT_BUILD_LOG%"
  exit /b 1
)
if not exist "%DISPATCH_PREINIT_BIN%" (
  echo [DISPATCH-PREINIT] BUILD FAILED ^(binary missing: %DISPATCH_PREINIT_BIN%^)
  type "%DISPATCH_PREINIT_BUILD_LOG%"
  exit /b 1
)
echo [DISPATCH-PREINIT] Running standalone smoke: %DISPATCH_PREINIT_BIN%
"%DISPATCH_PREINIT_BIN%" > "%DISPATCH_PREINIT_TEST_LOG%" 2>&1
if errorlevel 1 (
  echo [DISPATCH-PREINIT] FAILED ^(see %DISPATCH_PREINIT_TEST_LOG%^)
  type "%DISPATCH_PREINIT_TEST_LOG%"
  exit /b 1
)
echo [DISPATCH-PREINIT] OK
exit /b 0

:nonx86_ieee754
call "%ROOT%buildOrTest.bat" test --list-suites
if errorlevel 1 exit /b 1
findstr /c:"TTestCase_NonX86IEEE754" "%TEST_LOG%" >nul 2>nul
if errorlevel 1 (
  echo [NONX86-IEEE754] SKIP (suite TTestCase_NonX86IEEE754 not present in this build)
  exit /b 0
)
call "%ROOT%buildOrTest.bat" test --suite=TTestCase_NonX86IEEE754
exit /b %ERRORLEVEL%

:impl_audit_nonx86
where bash >nul 2>nul
if errorlevel 1 (
  echo [IMPL-AUDIT] FAILED ^(bash runtime not found; impl-audit-nonx86 requires bash to preserve shell parity^)
  exit /b 2
)

echo [IMPL-AUDIT] Running: bash %ROOT%BuildOrTest.sh impl-audit-nonx86 %NORMALIZED_TEST_ARGS%
bash "%ROOT%BuildOrTest.sh" impl-audit-nonx86 %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:impl_smoke_x86
where bash >nul 2>nul
if errorlevel 1 (
  echo [IMPL-SMOKE-X86] FAILED ^(bash runtime not found; impl-smoke-x86 requires bash to preserve shell parity^)
  exit /b 2
)

echo [IMPL-SMOKE-X86] Running: bash %ROOT%BuildOrTest.sh impl-smoke-x86 %NORMALIZED_TEST_ARGS%
bash "%ROOT%BuildOrTest.sh" impl-smoke-x86 %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:impl_smoke_sse2
where bash >nul 2>nul
if errorlevel 1 (
  echo [IMPL-SMOKE-SSE2] FAILED ^(bash runtime not found; impl-smoke-sse2 requires bash to preserve shell parity^)
  exit /b 2
)

echo [IMPL-SMOKE-SSE2] Running: bash %ROOT%BuildOrTest.sh impl-smoke-sse2 %NORMALIZED_TEST_ARGS%
bash "%ROOT%BuildOrTest.sh" impl-smoke-sse2 %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:impl_smoke_nonx86
where bash >nul 2>nul
if errorlevel 1 (
  echo [IMPL-SMOKE] FAILED ^(bash runtime not found; impl-smoke-nonx86 requires bash to preserve shell parity^)
  exit /b 2
)

echo [IMPL-SMOKE] Running: bash %ROOT%BuildOrTest.sh impl-smoke-nonx86 %NORMALIZED_TEST_ARGS%
bash "%ROOT%BuildOrTest.sh" impl-smoke-nonx86 %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:key_slot_audit
where bash >nul 2>nul
if errorlevel 1 (
  echo [KEY-SLOT-AUDIT] FAILED ^(bash runtime not found; key-slot-audit requires bash to preserve shell parity^)
  exit /b 2
)

echo [KEY-SLOT-AUDIT] Running: bash %ROOT%BuildOrTest.sh key-slot-audit %NORMALIZED_TEST_ARGS%
bash "%ROOT%BuildOrTest.sh" key-slot-audit %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:closeout_host_local
where bash >nul 2>nul
if errorlevel 1 (
  echo [CLOSEOUT-HOST-LOCAL] FAILED ^(bash runtime not found; closeout-host-local requires bash to preserve shell parity^)
  exit /b 2
)

echo [CLOSEOUT-HOST-LOCAL] Running: bash %ROOT%BuildOrTest.sh closeout-host-local %NORMALIZED_TEST_ARGS%
bash "%ROOT%BuildOrTest.sh" closeout-host-local %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:import_nonx86_native_evidence
where bash >nul 2>nul
if errorlevel 1 (
  echo [IMPORT] FAILED ^(bash runtime not found; import-nonx86-native-evidence requires bash to preserve shell parity^)
  exit /b 2
)

echo [IMPORT] Running: bash %ROOT%BuildOrTest.sh import-nonx86-native-evidence %NORMALIZED_TEST_ARGS%
bash "%ROOT%BuildOrTest.sh" import-nonx86-native-evidence %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:closeout_host_local_from_import
where bash >nul 2>nul
if errorlevel 1 (
  echo [CLOSEOUT-HOST-LOCAL-FROM-IMPORT] FAILED ^(bash runtime not found; closeout-host-local-from-import requires bash to preserve shell parity^)
  exit /b 2
)

echo [CLOSEOUT-HOST-LOCAL-FROM-IMPORT] Running: bash %ROOT%BuildOrTest.sh closeout-host-local-from-import %NORMALIZED_TEST_ARGS%
bash "%ROOT%BuildOrTest.sh" closeout-host-local-from-import %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:backend_bench
set "BENCH_SCRIPT=%ROOT%run_backend_benchmarks.sh"
if not exist "%BENCH_SCRIPT%" (
  echo [BENCH] Missing benchmark script: %BENCH_SCRIPT%
  exit /b 2
)

call :require_backend_bench_bash_runtime
if errorlevel 1 exit /b 2

echo [BENCH] Running: bash %BENCH_SCRIPT%
bash "%BENCH_SCRIPT%" %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:require_backend_bench_bash_runtime
where bash >nul 2>nul
if errorlevel 1 (
  echo [BENCH] FAILED ^(bash runtime not found; backend-bench requires bash to preserve shell parity^)
  exit /b 2
)
exit /b 0

:require_qemu_bash_runtime
where bash >nul 2>nul
if errorlevel 1 (
  echo [QEMU] FAILED ^(bash runtime not found; qemu multiarch actions require bash to preserve shell parity^)
  exit /b 2
)
exit /b 0

:qemu_nonx86_evidence
set "QEMU_SCRIPT=%ROOT%docker\run_multiarch_qemu.sh"
if not exist "%QEMU_SCRIPT%" (
  echo [QEMU] Missing script: %QEMU_SCRIPT%
  exit /b 2
)

call :require_qemu_bash_runtime
if errorlevel 1 exit /b 2

set "QEMU_BUILD_POLICY=%SIMD_QEMU_BUILD_POLICY%"
if "!QEMU_BUILD_POLICY!"=="" set "QEMU_BUILD_POLICY=if-missing"
echo [QEMU] Build policy: !QEMU_BUILD_POLICY! ^(always^|if-missing^|skip^)
echo [QEMU] Running: bash %QEMU_SCRIPT% nonx86-evidence %NORMALIZED_TEST_ARGS%
bash "%QEMU_SCRIPT%" nonx86-evidence %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:qemu_cpuinfo_nonx86_evidence
set "QEMU_SCRIPT=%ROOT%docker\run_multiarch_qemu.sh"
if not exist "%QEMU_SCRIPT%" (
  echo [QEMU] Missing script: %QEMU_SCRIPT%
  exit /b 2
)

call :require_qemu_bash_runtime
if errorlevel 1 exit /b 2

set "QEMU_BUILD_POLICY=%SIMD_QEMU_BUILD_POLICY%"
if "!QEMU_BUILD_POLICY!"=="" set "QEMU_BUILD_POLICY=if-missing"
echo [QEMU] Build policy: !QEMU_BUILD_POLICY! ^(always^|if-missing^|skip^)
echo [QEMU] Running: bash %QEMU_SCRIPT% cpuinfo-nonx86-evidence %NORMALIZED_TEST_ARGS%
bash "%QEMU_SCRIPT%" cpuinfo-nonx86-evidence %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:qemu_cpuinfo_nonx86_full_evidence
set "QEMU_SCRIPT=%ROOT%docker\run_multiarch_qemu.sh"
if not exist "%QEMU_SCRIPT%" (
  echo [QEMU] Missing script: %QEMU_SCRIPT%
  exit /b 2
)

call :require_qemu_bash_runtime
if errorlevel 1 exit /b 2

set "QEMU_BUILD_POLICY=%SIMD_QEMU_BUILD_POLICY%"
if "!QEMU_BUILD_POLICY!"=="" set "QEMU_BUILD_POLICY=if-missing"
echo [QEMU] Build policy: !QEMU_BUILD_POLICY! ^(always^|if-missing^|skip^)
echo [QEMU] Running: bash %QEMU_SCRIPT% cpuinfo-nonx86-full-evidence %NORMALIZED_TEST_ARGS%
bash "%QEMU_SCRIPT%" cpuinfo-nonx86-full-evidence %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:qemu_cpuinfo_nonx86_full_repeat
set "QEMU_SCRIPT=%ROOT%docker\run_multiarch_qemu.sh"
if not exist "%QEMU_SCRIPT%" (
  echo [QEMU] Missing script: %QEMU_SCRIPT%
  exit /b 2
)

call :require_qemu_bash_runtime
if errorlevel 1 exit /b 2

set "QEMU_BUILD_POLICY=%SIMD_QEMU_BUILD_POLICY%"
if "!QEMU_BUILD_POLICY!"=="" set "QEMU_BUILD_POLICY=if-missing"
echo [QEMU] Build policy: !QEMU_BUILD_POLICY! ^(always^|if-missing^|skip^)
echo [QEMU] Running: bash %QEMU_SCRIPT% cpuinfo-nonx86-full-repeat %NORMALIZED_TEST_ARGS%
bash "%QEMU_SCRIPT%" cpuinfo-nonx86-full-repeat %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:qemu_cpuinfo_nonx86_suite_repeat
set "QEMU_SCRIPT=%ROOT%docker\run_multiarch_qemu.sh"
if not exist "%QEMU_SCRIPT%" (
  echo [QEMU] Missing script: %QEMU_SCRIPT%
  exit /b 2
)

call :require_qemu_bash_runtime
if errorlevel 1 exit /b 2

set "QEMU_BUILD_POLICY=%SIMD_QEMU_BUILD_POLICY%"
if "!QEMU_BUILD_POLICY!"=="" set "QEMU_BUILD_POLICY=if-missing"
echo [QEMU] Build policy: !QEMU_BUILD_POLICY! ^(always^|if-missing^|skip^)
echo [QEMU] Running: bash %QEMU_SCRIPT% cpuinfo-nonx86-suite-repeat %NORMALIZED_TEST_ARGS%
bash "%QEMU_SCRIPT%" cpuinfo-nonx86-suite-repeat %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:qemu_arch_matrix_evidence
set "QEMU_SCRIPT=%ROOT%docker\run_multiarch_qemu.sh"
if not exist "%QEMU_SCRIPT%" (
  echo [QEMU] Missing script: %QEMU_SCRIPT%
  exit /b 2
)

call :require_qemu_bash_runtime
if errorlevel 1 exit /b 2

set "QEMU_BUILD_POLICY=%SIMD_QEMU_BUILD_POLICY%"
if "!QEMU_BUILD_POLICY!"=="" set "QEMU_BUILD_POLICY=if-missing"
echo [QEMU] Build policy: !QEMU_BUILD_POLICY! ^(always^|if-missing^|skip^)
echo [QEMU] Running: bash %QEMU_SCRIPT% arch-matrix-evidence %NORMALIZED_TEST_ARGS%
bash "%QEMU_SCRIPT%" arch-matrix-evidence %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:qemu_nonx86_experimental_asm
set "QEMU_SCRIPT=%ROOT%docker\run_multiarch_qemu.sh"
if not exist "%QEMU_SCRIPT%" (
  echo [QEMU] Missing script: %QEMU_SCRIPT%
  exit /b 2
)

call :require_qemu_bash_runtime
if errorlevel 1 exit /b 2

set "QEMU_BUILD_POLICY=%SIMD_QEMU_BUILD_POLICY%"
if "!QEMU_BUILD_POLICY!"=="" set "QEMU_BUILD_POLICY=if-missing"
echo [QEMU] Build policy: !QEMU_BUILD_POLICY! ^(always^|if-missing^|skip^)
if "%SIMD_QEMU_EXPERIMENTAL_DEFINE%"=="" set "SIMD_QEMU_EXPERIMENTAL_DEFINE=-dFAFAFA_SIMD_EXPERIMENTAL_BACKEND_ASM"
echo [QEMU] Experimental asm env:
echo [QEMU]   SIMD_QEMU_ENABLE_BACKEND_ASM=%SIMD_QEMU_ENABLE_BACKEND_ASM%
echo [QEMU]   SIMD_QEMU_BACKEND_ASM_PROBE_MODE=%SIMD_QEMU_BACKEND_ASM_PROBE_MODE%
echo [QEMU]   SIMD_QEMU_EXPERIMENTAL_ARM64_COMPILER_DEFINE=%SIMD_QEMU_EXPERIMENTAL_ARM64_COMPILER_DEFINE%
echo [QEMU]   SIMD_QEMU_EXPERIMENTAL_RISCV64_COMPILER_DEFINE=%SIMD_QEMU_EXPERIMENTAL_RISCV64_COMPILER_DEFINE%
echo [QEMU]   SIMD_QEMU_EXPERIMENTAL_RISCV64_OPCODE_DEFINE=%SIMD_QEMU_EXPERIMENTAL_RISCV64_OPCODE_DEFINE%
echo [QEMU] Running: bash %QEMU_SCRIPT% nonx86-experimental-asm %NORMALIZED_TEST_ARGS%
bash "%QEMU_SCRIPT%" nonx86-experimental-asm %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:qemu_experimental_compiler_ready
if "%SIMD_QEMU_EXPERIMENTAL_COMPILER_READY_PLATFORMS%"=="" set "SIMD_QEMU_EXPERIMENTAL_COMPILER_READY_PLATFORMS=linux/arm64 linux/riscv64"
if "%SIMD_QEMU_EXPERIMENTAL_ARM64_COMPILER_DEFINE%"=="" set "SIMD_QEMU_EXPERIMENTAL_ARM64_COMPILER_DEFINE=-dFAFAFA_SIMD_NEON_ASM_COMPILER_READY"
if "%SIMD_QEMU_EXPERIMENTAL_RISCV64_COMPILER_DEFINE%"=="" set "SIMD_QEMU_EXPERIMENTAL_RISCV64_COMPILER_DEFINE=-dFAFAFA_SIMD_RISCVV_ASM_COMPILER_READY"
set "SIMD_QEMU_PLATFORMS=%SIMD_QEMU_EXPERIMENTAL_COMPILER_READY_PLATFORMS%"
set "SIMD_QEMU_ENABLE_BACKEND_ASM=1"
set "SIMD_QEMU_BACKEND_ASM_PROBE_MODE=0"
echo [QEMU-EXPERIMENTAL-COMPILER-READY] Platforms: %SIMD_QEMU_PLATFORMS%
echo [QEMU-EXPERIMENTAL-COMPILER-READY] backend-asm=on probe-mode=off
goto :qemu_nonx86_experimental_asm

:qemu_experimental_report
set "QEMU_EXP_REPORT_SCRIPT=%ROOT%report_qemu_experimental_blockers.py"
if not exist "%QEMU_EXP_REPORT_SCRIPT%" (
  echo [QEMU-EXPERIMENTAL-REPORT] Missing script: %QEMU_EXP_REPORT_SCRIPT%
  exit /b 2
)

where py >nul 2>nul
if not errorlevel 1 (
  echo [QEMU-EXPERIMENTAL-REPORT] Running: py -3 %QEMU_EXP_REPORT_SCRIPT% --latest %NORMALIZED_TEST_ARGS%
  py -3 "%QEMU_EXP_REPORT_SCRIPT%" --latest %NORMALIZED_TEST_ARGS%
  exit /b %ERRORLEVEL%
)

where python >nul 2>nul
if not errorlevel 1 (
  echo [QEMU-EXPERIMENTAL-REPORT] Running: python %QEMU_EXP_REPORT_SCRIPT% --latest %NORMALIZED_TEST_ARGS%
  python "%QEMU_EXP_REPORT_SCRIPT%" --latest %NORMALIZED_TEST_ARGS%
  exit /b %ERRORLEVEL%
)

echo [QEMU-EXPERIMENTAL-REPORT] FAILED ^(python runtime not found; tried py and python^)
exit /b 2

:qemu_experimental_baseline_check
set "QEMU_EXP_BASELINE_SCRIPT=%ROOT%check_experimental_failure_baseline.py"
if not exist "%QEMU_EXP_BASELINE_SCRIPT%" (
  echo [QEMU-EXPERIMENTAL-BASELINE] Missing script: %QEMU_EXP_BASELINE_SCRIPT%
  exit /b 2
)

where py >nul 2>nul
if not errorlevel 1 (
  echo [QEMU-EXPERIMENTAL-BASELINE] Running: py -3 %QEMU_EXP_BASELINE_SCRIPT% --latest %NORMALIZED_TEST_ARGS%
  py -3 "%QEMU_EXP_BASELINE_SCRIPT%" --latest %NORMALIZED_TEST_ARGS%
  exit /b %ERRORLEVEL%
)

where python >nul 2>nul
if not errorlevel 1 (
  echo [QEMU-EXPERIMENTAL-BASELINE] Running: python %QEMU_EXP_BASELINE_SCRIPT% --latest %NORMALIZED_TEST_ARGS%
  python "%QEMU_EXP_BASELINE_SCRIPT%" --latest %NORMALIZED_TEST_ARGS%
  exit /b %ERRORLEVEL%
)

echo [QEMU-EXPERIMENTAL-BASELINE] FAILED ^(python runtime not found; tried py and python^)
exit /b 2

:riscvv_opcode_lane
set "RVV_LANE_SCRIPT=%ROOT%docker\run_riscvv_opcode_lane.sh"
if not exist "%RVV_LANE_SCRIPT%" (
  echo [RVV-LANE] Missing script: %RVV_LANE_SCRIPT%
  exit /b 2
)

call :require_rvv_lane_bash_runtime
if errorlevel 1 exit /b 2

echo [RVV-LANE] Running: bash %RVV_LANE_SCRIPT% %NORMALIZED_TEST_ARGS%
bash "%RVV_LANE_SCRIPT%" %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:require_rvv_lane_bash_runtime
where bash >nul 2>nul
if errorlevel 1 (
  echo [RVV-LANE] FAILED ^(bash runtime not found; riscvv-opcode-lane requires bash to preserve shell parity^)
  exit /b 2
)
exit /b 0

:perf_smoke
call :build
if errorlevel 1 exit /b 1

if not exist "%BIN%" (
  echo [PERF] Missing binary: %BIN%
  exit /b 2
)

set "PERF_ARGS=--bench-only"
if /I not "%SIMD_PERF_VECTOR_ASM%"=="0" (
  if /I "%SIMD_PERF_VECTOR_ASM%"=="1" (
    set "PERF_ARGS=%PERF_ARGS% --vector-asm"
  ) else if /I "%PROCESSOR_ARCHITECTURE%"=="AMD64" (
    set "PERF_ARGS=%PERF_ARGS% --vector-asm"
  )
)

echo [PERF] Running: %BIN% %PERF_ARGS%
echo. > "%TEST_LOG%"
"%BIN%" %PERF_ARGS% > "%TEST_LOG%" 2>&1
if errorlevel 1 (
  echo [PERF] FAILED ^(see %TEST_LOG%^)
  type "%TEST_LOG%"
  exit /b 1
)

findstr /b /c:"Invalid option" "%TEST_LOG%" >nul 2>nul
if not errorlevel 1 (
  echo [PERF] FAILED: unsupported bench argument ^(see %TEST_LOG%^)
  type "%TEST_LOG%"
  exit /b 2
)

call :check_heap_leaks
if errorlevel 1 exit /b 1

findstr /c:"=== SIMD Benchmark (" "%TEST_LOG%" >nul 2>nul
if errorlevel 1 (
  echo [PERF] FAILED: benchmark header not found in %TEST_LOG%
  type "%TEST_LOG%"
  exit /b 1
)

findstr /c:"/Scalar)" "%TEST_LOG%" >nul 2>nul
if not errorlevel 1 (
  echo [PERF] FAILED ^(active backend is Scalar; perf-smoke requires non-scalar backend evidence^)
  exit /b 1
)

set "PERF_CHECK_SCRIPT=%ROOT%check_perf_smoke_log.py"
if exist "%PERF_CHECK_SCRIPT%" (
  where py >nul 2>nul
  if not errorlevel 1 (
    py -3 "%PERF_CHECK_SCRIPT%" "%TEST_LOG%"
    exit /b %ERRORLEVEL%
  )
  where python >nul 2>nul
  if not errorlevel 1 (
    python "%PERF_CHECK_SCRIPT%" "%TEST_LOG%"
    exit /b %ERRORLEVEL%
  )
)

echo [PERF] OK
exit /b 0

:require_release_gate_prereqs
set "HAS_PYTHON=0"
where py >nul 2>nul
if not errorlevel 1 set "HAS_PYTHON=1"
where python >nul 2>nul
if not errorlevel 1 set "HAS_PYTHON=1"
if "%HAS_PYTHON%"=="0" (
  echo [GATE] Missing python runtime required by release-gate
  exit /b 2
)
where bash >nul 2>nul
if errorlevel 1 (
  echo [GATE] Missing bash required by release-gate
  exit /b 2
)
exit /b 0

:gate_strict
echo [GATE] Running gate-strict as release-gate profile
echo [GATE] Note: release-gate adds stronger evidence, but experimental paths still keep a separate maturity boundary
call :require_release_gate_prereqs
if errorlevel 1 exit /b %ERRORLEVEL%
set "SIMD_GATE_INTERFACE_COMPLETENESS=1"
set "SIMD_GATE_CONTRACT_SIGNATURE=1"
set "SIMD_GATE_PUBLICABI_SIGNATURE=1"
set "SIMD_GATE_PUBLICABI_SMOKE=1"
set "SIMD_GATE_ADAPTER_SYNC_PASCAL=1"
set "SIMD_GATE_ADAPTER_SYNC=1"
set "SIMD_GATE_PARITY_SUITES=1"
set "SIMD_GATE_WIRING_SYNC=1"
set "SIMD_WIRING_SYNC_STRICT_EXTRA=1"
set "SIMD_GATE_COVERAGE=1"
set "SIMD_COVERAGE_STRICT_EXTRA=1"
set "SIMD_COVERAGE_REQUIRE_AVX2=1"
set "SIMD_COVERAGE_REQUIRE_EXPERIMENTAL=1"
if "%SIMD_GATE_PERF_SMOKE%"=="" set "SIMD_GATE_PERF_SMOKE=0"
set "SIMD_GATE_EXPERIMENTAL=1"
set "SIMD_GATE_EXPERIMENTAL_TESTS=1"
set "SIMD_GATE_NONX86_IEEE754=1"
if "%SIMD_GATE_CPUINFO_LAZY_REPEAT%"=="" set "SIMD_GATE_CPUINFO_LAZY_REPEAT=3"
set "SIMD_GATE_QEMU_NONX86_EVIDENCE=0"
if "%SIMD_GATE_QEMU_CPUINFO_NONX86_EVIDENCE%"=="" set "SIMD_GATE_QEMU_CPUINFO_NONX86_EVIDENCE=1"
if "%SIMD_GATE_QEMU_CPUINFO_NONX86_FULL_EVIDENCE%"=="" set "SIMD_GATE_QEMU_CPUINFO_NONX86_FULL_EVIDENCE=0"
if "%SIMD_GATE_QEMU_CPUINFO_NONX86_FULL_REPEAT%"=="" set "SIMD_GATE_QEMU_CPUINFO_NONX86_FULL_REPEAT=0"
if "%SIMD_GATE_QEMU_ARCH_MATRIX_EVIDENCE%"=="" set "SIMD_GATE_QEMU_ARCH_MATRIX_EVIDENCE=0"
if "%SIMD_GATE_REQUIRE_WINDOWS_EVIDENCE%"=="" set "SIMD_GATE_REQUIRE_WINDOWS_EVIDENCE=1"
if "%SIMD_QEMU_CPUINFO_REPEAT_ROUNDS%"=="" set "SIMD_QEMU_CPUINFO_REPEAT_ROUNDS=1"
if "%SIMD_GATE_CONCURRENT_REPEAT%"=="" set "SIMD_GATE_CONCURRENT_REPEAT=10"
call "%ROOT%buildOrTest.bat" gate
exit /b %ERRORLEVEL%

:closeout_release
where bash >nul 2>nul
if errorlevel 1 (
  echo [CLOSEOUT-RELEASE] FAILED ^(bash runtime not found; closeout-release requires Git Bash / WSL as the canonical entrypoint^)
  exit /b 2
)
echo [CLOSEOUT-RELEASE] Running: bash %ROOT%BuildOrTest.sh closeout-release %NORMALIZED_TEST_ARGS%
bash "%ROOT%BuildOrTest.sh" closeout-release %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:closeout_release_full
where bash >nul 2>nul
if errorlevel 1 (
  echo [CLOSEOUT-RELEASE-FULL] FAILED ^(bash runtime not found; closeout-release-full requires Git Bash / WSL as the canonical entrypoint^)
  exit /b 2
)
echo [CLOSEOUT-RELEASE-FULL] Running: bash %ROOT%BuildOrTest.sh closeout-release-full %NORMALIZED_TEST_ARGS%
bash "%ROOT%BuildOrTest.sh" closeout-release-full %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:darwin_compile_smoke
where bash >nul 2>nul
if errorlevel 1 (
  echo [DARWIN-COMPILE-SMOKE] FAILED ^(bash runtime not found; darwin-compile-smoke requires Git Bash / WSL as the canonical entrypoint^)
  exit /b 2
)
echo [DARWIN-COMPILE-SMOKE] Running: bash %ROOT%BuildOrTest.sh darwin-compile-smoke %NORMALIZED_TEST_ARGS%
bash "%ROOT%BuildOrTest.sh" darwin-compile-smoke %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:evidence_darwin_native
where bash >nul 2>nul
if errorlevel 1 (
  echo [DARWIN-EVIDENCE] FAILED ^(bash runtime not found; evidence-darwin-native requires Git Bash / WSL as the canonical entrypoint^)
  exit /b 2
)
echo [DARWIN-EVIDENCE] Running: bash %ROOT%BuildOrTest.sh evidence-darwin-native %NORMALIZED_TEST_ARGS%
bash "%ROOT%BuildOrTest.sh" evidence-darwin-native %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:import_darwin_native_evidence
where bash >nul 2>nul
if errorlevel 1 (
  echo [DARWIN-IMPORT] FAILED ^(bash runtime not found; import-darwin-native-evidence requires Git Bash / WSL as the canonical entrypoint^)
  exit /b 2
)
echo [DARWIN-IMPORT] Running: bash %ROOT%BuildOrTest.sh import-darwin-native-evidence %NORMALIZED_TEST_ARGS%
bash "%ROOT%BuildOrTest.sh" import-darwin-native-evidence %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:verify_darwin_native_evidence
where bash >nul 2>nul
if errorlevel 1 (
  echo [DARWIN-NATIVE-EVIDENCE] FAILED ^(bash runtime not found; verify-darwin-native-evidence requires Git Bash / WSL as the canonical entrypoint^)
  exit /b 2
)
echo [DARWIN-NATIVE-EVIDENCE] Running: bash %ROOT%BuildOrTest.sh verify-darwin-native-evidence %NORMALIZED_TEST_ARGS%
bash "%ROOT%BuildOrTest.sh" verify-darwin-native-evidence %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:darwin_evidence_preflight
where bash >nul 2>nul
if errorlevel 1 (
  echo [DARWIN-PREFLIGHT] FAILED ^(bash runtime not found; darwin-evidence-preflight requires Git Bash / WSL as the canonical entrypoint^)
  exit /b 2
)
echo [DARWIN-PREFLIGHT] Running: bash %ROOT%BuildOrTest.sh darwin-evidence-preflight %NORMALIZED_TEST_ARGS%
bash "%ROOT%BuildOrTest.sh" darwin-evidence-preflight %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:darwin_evidence_via_gh
where bash >nul 2>nul
if errorlevel 1 (
  echo [DARWIN-EVIDENCE-GH] FAILED ^(bash runtime not found; darwin-evidence-via-gh requires Git Bash / WSL as the canonical entrypoint^)
  exit /b 2
)
echo [DARWIN-EVIDENCE-GH] Running: bash %ROOT%BuildOrTest.sh darwin-evidence-via-gh %NORMALIZED_TEST_ARGS%
bash "%ROOT%BuildOrTest.sh" darwin-evidence-via-gh %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:darwin_evidence_via_public_relay
where bash >nul 2>nul
if errorlevel 1 (
  echo [DARWIN-PUBLIC-RELAY] FAILED ^(bash runtime not found; darwin-evidence-via-public-relay requires Git Bash / WSL as the canonical entrypoint^)
  exit /b 2
)
echo [DARWIN-PUBLIC-RELAY] Running: bash %ROOT%BuildOrTest.sh darwin-evidence-via-public-relay %NORMALIZED_TEST_ARGS%
bash "%ROOT%BuildOrTest.sh" darwin-evidence-via-public-relay %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:darwin_evidence_from_import
where bash >nul 2>nul
if errorlevel 1 (
  echo [DARWIN-EVIDENCE-IMPORT] FAILED ^(bash runtime not found; darwin-evidence-from-import requires Git Bash / WSL as the canonical entrypoint^)
  exit /b 2
)
echo [DARWIN-EVIDENCE-IMPORT] Running: bash %ROOT%BuildOrTest.sh darwin-evidence-from-import %NORMALIZED_TEST_ARGS%
bash "%ROOT%BuildOrTest.sh" darwin-evidence-from-import %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:darwin_evidence_via_ssh
where bash >nul 2>nul
if errorlevel 1 (
  echo [DARWIN-EVIDENCE-SSH] FAILED ^(bash runtime not found; darwin-evidence-via-ssh requires Git Bash / WSL as the canonical entrypoint^)
  exit /b 2
)
echo [DARWIN-EVIDENCE-SSH] Running: bash %ROOT%BuildOrTest.sh darwin-evidence-via-ssh %NORMALIZED_TEST_ARGS%
bash "%ROOT%BuildOrTest.sh" darwin-evidence-via-ssh %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:gate
set "SELF=%ROOT%buildOrTest.bat"
set "TESTS_ROOT=%ROOT%.."
if "%SIMD_GATE_INTERFACE_COMPLETENESS%"=="" set "SIMD_GATE_INTERFACE_COMPLETENESS=1"
if "%SIMD_GATE_CONTRACT_SIGNATURE%"=="" set "SIMD_GATE_CONTRACT_SIGNATURE=1"
if "%SIMD_GATE_PUBLICABI_SIGNATURE%"=="" set "SIMD_GATE_PUBLICABI_SIGNATURE=1"
if "%SIMD_GATE_PUBLICABI_SMOKE%"=="" set "SIMD_GATE_PUBLICABI_SMOKE=1"
if "%SIMD_GATE_ADAPTER_SYNC_PASCAL%"=="" set "SIMD_GATE_ADAPTER_SYNC_PASCAL=1"
if "%SIMD_GATE_ADAPTER_SYNC%"=="" set "SIMD_GATE_ADAPTER_SYNC=1"
if "%SIMD_GATE_PARITY_SUITES%"=="" set "SIMD_GATE_PARITY_SUITES=1"
if "%SIMD_GATE_WIRING_SYNC%"=="" set "SIMD_GATE_WIRING_SYNC=1"
if "%SIMD_GATE_COVERAGE%"=="" set "SIMD_GATE_COVERAGE=1"

if /I "%SIMD_GATE_EXPERIMENTAL_TESTS%"=="1" (
  echo [GATE] Profile: release-gate ^(release/closeout complete gate^)
) else (
  echo [GATE] Profile: fast-gate ^(routine/base gate^)
)
echo [GATE] Experimental boundary: default entry chain keeps experimental intrinsics isolated.
echo [GATE] Note: gate/gate-strict PASS does not imply every experimental path is release-grade.

echo [GATE] 1/6 Build + check SIMD module
call "%SELF%" check
if errorlevel 1 exit /b 1

if /I "%SIMD_GATE_INTERFACE_COMPLETENESS%"=="1" (
  echo [GATE] Optional interface completeness check
  call "%SELF%" interface-completeness
  if errorlevel 1 exit /b 1
) else (
  echo [GATE] SKIP optional interface completeness ^(set SIMD_GATE_INTERFACE_COMPLETENESS=1 to enable^)
)

if /I "%SIMD_GATE_CONTRACT_SIGNATURE%"=="1" (
  echo [GATE] Optional dispatch contract signature
  call "%SELF%" contract-signature
  if errorlevel 1 exit /b 1
) else (
  echo [GATE] SKIP optional dispatch contract signature ^(set SIMD_GATE_CONTRACT_SIGNATURE=1 to enable^)
)

if /I "%SIMD_GATE_PUBLICABI_SIGNATURE%"=="1" (
  echo [GATE] Optional public ABI signature
  call "%SELF%" publicabi-signature
  if errorlevel 1 exit /b 1
) else (
  echo [GATE] SKIP optional public ABI signature ^(set SIMD_GATE_PUBLICABI_SIGNATURE=1 to enable^)
)

if /I "%SIMD_GATE_PUBLICABI_SMOKE%"=="1" (
  echo [GATE] Optional public ABI smoke
  call "%SELF%" publicabi-smoke
  if errorlevel 1 exit /b 1
) else (
  echo [GATE] SKIP optional public ABI smoke ^(set SIMD_GATE_PUBLICABI_SMOKE=1 to enable^)
)

if /I "%SIMD_GATE_ADAPTER_SYNC_PASCAL%"=="1" (
  echo [GATE] Optional backend adapter sync Pascal smoke
  call "%SELF%" adapter-sync-pascal
  if errorlevel 1 exit /b 1
  set "SIMD_ADAPTER_SYNC_PASCAL_SMOKE=0"
) else (
  echo [GATE] SKIP optional backend adapter sync Pascal smoke ^(set SIMD_GATE_ADAPTER_SYNC_PASCAL=1 to enable^)
)

if /I "%SIMD_GATE_ADAPTER_SYNC%"=="1" (
  echo [GATE] Optional backend adapter sync
  call "%SELF%" adapter-sync
  if errorlevel 1 exit /b 1
) else (
  echo [GATE] SKIP optional backend adapter sync ^(set SIMD_GATE_ADAPTER_SYNC=1 to enable^)
)

echo [GATE] 2/6 SIMD list suites
call "%SELF%" test --list-suites
if errorlevel 1 exit /b 1

echo [GATE] 3/6 SIMD AVX2 stable vector suites
call "%SELF%" test --suite=TTestCase_VecI32x8
if errorlevel 1 exit /b 1
call "%SELF%" test --suite=TTestCase_VecU32x8
if errorlevel 1 exit /b 1
call "%SELF%" test --suite=TTestCase_VecF64x4
if errorlevel 1 exit /b 1

if /I "%SIMD_GATE_PARITY_SUITES%"=="0" (
  echo [GATE] SKIP optional cross-backend parity suites ^(set SIMD_GATE_PARITY_SUITES=1 to enable^)
) else (
  echo [GATE] Optional cross-backend parity suites
  call "%SELF%" test --suite=TTestCase_DispatchAPI
  if errorlevel 1 exit /b 1
  call "%SELF%" test --suite=TTestCase_DirectDispatch
  if errorlevel 1 exit /b 1
  call "%SELF%" test --suite=TTestCase_DirectDispatchConcurrent
  if errorlevel 1 exit /b 1
)

if /I "%SIMD_GATE_NONX86_IEEE754%"=="0" (
  echo [GATE] SKIP optional non-x86 IEEE754 suite ^(set SIMD_GATE_NONX86_IEEE754=1 to enable^)
) else (
  echo [GATE] Optional non-x86 IEEE754 suite
  call "%SELF%" nonx86-ieee754
  if errorlevel 1 exit /b 1
)

echo [GATE] 4/6 CPUInfo portable suites
if /I "%OUTPUT_ROOT%"=="%ROOT%" (
  set "CPUINFO_OUTPUT_ROOT=%TESTS_ROOT%\fafafa.core.simd.cpuinfo"
) else (
  set "CPUINFO_OUTPUT_ROOT=%OUTPUT_ROOT%\cpuinfo"
)
set "SIMD_OUTPUT_ROOT=%CPUINFO_OUTPUT_ROOT%"
call "%TESTS_ROOT%\fafafa.core.simd.cpuinfo\buildOrTest.bat" test --list-suites
if errorlevel 1 exit /b 1
set "SIMD_OUTPUT_ROOT=%CPUINFO_OUTPUT_ROOT%"
call "%TESTS_ROOT%\fafafa.core.simd.cpuinfo\buildOrTest.bat" test --suite=TTestCase_PlatformSpecific
if errorlevel 1 exit /b 1
set "SIMD_OUTPUT_ROOT=%CPUINFO_OUTPUT_ROOT%"
call "%TESTS_ROOT%\fafafa.core.simd.cpuinfo\buildOrTest.bat" test --suite=TTestCase_LazyCPUInfo
if errorlevel 1 exit /b 1

if /I "%SIMD_GATE_CPUINFO_LAZY_REPEAT%"=="0" (
  echo [GATE] SKIP optional cpuinfo lazy repeat ^(set SIMD_GATE_CPUINFO_LAZY_REPEAT=5 to enable^)
) else (
  echo [GATE] Optional cpuinfo lazy repeat ^(%SIMD_GATE_CPUINFO_LAZY_REPEAT% rounds^)
  call "%SELF%" cpuinfo-lazy-repeat %SIMD_GATE_CPUINFO_LAZY_REPEAT%
  if errorlevel 1 exit /b 1
)

echo [GATE] 5/6 CPUInfo x86 suites
if /I "%OUTPUT_ROOT%"=="%ROOT%" (
  set "CPUINFO_X86_OUTPUT_ROOT=%TESTS_ROOT%\fafafa.core.simd.cpuinfo.x86"
) else (
  set "CPUINFO_X86_OUTPUT_ROOT=%OUTPUT_ROOT%\cpuinfo.x86"
)
set "SIMD_OUTPUT_ROOT=%CPUINFO_X86_OUTPUT_ROOT%"
call "%TESTS_ROOT%\fafafa.core.simd.cpuinfo.x86\buildOrTest.bat" test --list-suites
if errorlevel 1 exit /b 1
set "SIMD_OUTPUT_ROOT=%CPUINFO_X86_OUTPUT_ROOT%"
call "%TESTS_ROOT%\fafafa.core.simd.cpuinfo.x86\buildOrTest.bat" test --suite=TTestCase_Global
if errorlevel 1 exit /b 1
set "SIMD_OUTPUT_ROOT=%CPUINFO_X86_OUTPUT_ROOT%"
call "%TESTS_ROOT%\fafafa.core.simd.cpuinfo.x86\buildOrTest.bat" test --suite=TTestCase_SampleDriven
if errorlevel 1 exit /b 1
set "SIMD_OUTPUT_ROOT=%OUTPUT_ROOT%"

echo [GATE] 6/6 Filtered run_all check chain
set "STOP_ON_FAIL=1"
set "RUN_ACTION=check"
call "%TESTS_ROOT%\run_all_tests.bat" =fafafa.core.simd =fafafa.core.simd.cpuinfo =fafafa.core.simd.cpuinfo.x86 =fafafa.core.simd.intrinsics.sse =fafafa.core.simd.intrinsics.mmx
if errorlevel 1 exit /b 1

if /I "%SIMD_GATE_CONCURRENT_REPEAT%"=="0" (
  echo [GATE] SKIP optional concurrent repeat ^(set SIMD_GATE_CONCURRENT_REPEAT=10 to enable^)
) else (
  echo [GATE] Optional concurrent repeat ^(%SIMD_GATE_CONCURRENT_REPEAT% rounds^)
  call "%SELF%" test-concurrent-repeat %SIMD_GATE_CONCURRENT_REPEAT%
  if errorlevel 1 exit /b 1
)

if /I "%SIMD_GATE_COVERAGE%"=="1" (
  echo [GATE] Optional intrinsics coverage
  call "%SELF%" coverage
  if errorlevel 1 exit /b 1
)

if /I "%SIMD_GATE_PERF_SMOKE%"=="1" (
  echo [GATE] Optional perf smoke
  call "%SELF%" perf-smoke
  if errorlevel 1 exit /b 1
) else (
  echo [GATE] SKIP optional perf smoke ^(set SIMD_GATE_PERF_SMOKE=1 to enable^)
)

if /I "%SIMD_GATE_EXPERIMENTAL%"=="0" (
  echo [GATE] SKIP optional experimental isolation ^(set SIMD_GATE_EXPERIMENTAL=1 to enable^)
) else (
  echo [GATE] Optional experimental intrinsics isolation
  call "%SELF%" experimental-intrinsics
  if errorlevel 1 exit /b 1
)

if /I "%SIMD_GATE_EXPERIMENTAL_TESTS%"=="0" (
  echo [GATE] SKIP optional experimental tests ^(set SIMD_GATE_EXPERIMENTAL_TESTS=1 to enable^)
) else (
  echo [GATE] Optional experimental intrinsics tests
  call "%SELF%" experimental-intrinsics-tests
  if errorlevel 1 exit /b 1
)

if /I "%SIMD_GATE_WIRING_SYNC%"=="1" (
  echo [GATE] Optional wiring-sync enabled
  call "%SELF%" wiring-sync
  if errorlevel 1 exit /b 1
) else (
  echo [GATE] SKIP optional wiring-sync ^(set SIMD_GATE_WIRING_SYNC=1 to enable^)
)

if /I "%SIMD_ENABLE_NEON_BACKEND%"=="1" (
  echo [GATE] Optional register-truthfulness enabled
  call :register_truthfulness_check 1
  if errorlevel 1 exit /b 1
) else if /I "%SIMD_ENABLE_RISCVV_BACKEND%"=="1" (
  echo [GATE] Optional register-truthfulness enabled
  call :register_truthfulness_check 1
  if errorlevel 1 exit /b 1
) else (
  echo [GATE] SKIP optional register-truthfulness ^(enable SIMD_ENABLE_NEON_BACKEND=1 or SIMD_ENABLE_RISCVV_BACKEND=1^)
)

if /I "%SIMD_GATE_QEMU_NONX86_EVIDENCE%"=="1" (
  echo [GATE] Optional qemu non-x86 evidence
  call "%SELF%" qemu-nonx86-evidence
  if errorlevel 1 exit /b 1
) else (
  echo [GATE] SKIP optional qemu non-x86 evidence ^(set SIMD_GATE_QEMU_NONX86_EVIDENCE=1 to enable^)
)

if /I "%SIMD_GATE_QEMU_CPUINFO_NONX86_EVIDENCE%"=="1" (
  echo [GATE] Optional qemu cpuinfo non-x86 evidence
  call "%SELF%" qemu-cpuinfo-nonx86-evidence
  if errorlevel 1 exit /b 1
) else (
  echo [GATE] SKIP optional qemu cpuinfo non-x86 evidence ^(set SIMD_GATE_QEMU_CPUINFO_NONX86_EVIDENCE=1 to enable^)
)

if /I "%SIMD_GATE_QEMU_CPUINFO_NONX86_FULL_EVIDENCE%"=="1" (
  echo [GATE] Optional qemu cpuinfo non-x86 full evidence
  call "%SELF%" qemu-cpuinfo-nonx86-full-evidence
  if errorlevel 1 exit /b 1
) else (
  echo [GATE] SKIP optional qemu cpuinfo non-x86 full evidence ^(set SIMD_GATE_QEMU_CPUINFO_NONX86_FULL_EVIDENCE=1 to enable^)
)

if /I "%SIMD_GATE_QEMU_CPUINFO_NONX86_FULL_REPEAT%"=="1" (
  echo [GATE] Optional qemu cpuinfo non-x86 full repeat
  call "%SELF%" qemu-cpuinfo-nonx86-full-repeat
  if errorlevel 1 exit /b 1
) else (
  echo [GATE] SKIP optional qemu cpuinfo non-x86 full repeat ^(set SIMD_GATE_QEMU_CPUINFO_NONX86_FULL_REPEAT=1 to enable^)
)

if /I "%SIMD_GATE_QEMU_ARCH_MATRIX_EVIDENCE%"=="1" (
  echo [GATE] Optional qemu arch matrix evidence
  call "%SELF%" qemu-arch-matrix-evidence
  if errorlevel 1 exit /b 1
) else (
  echo [GATE] SKIP optional qemu arch matrix evidence ^(set SIMD_GATE_QEMU_ARCH_MATRIX_EVIDENCE=1 to enable^)
)

set "WIN_EVIDENCE_LOG=%ROOT%logs\windows_b07_gate.log"
if exist "%WIN_EVIDENCE_LOG%" (
  if /I "%SIMD_GATE_REQUIRE_WINDOWS_EVIDENCE%"=="1" (
    echo [GATE] Evidence verify ^(required^)
    call "%SELF%" verify-win-evidence "%WIN_EVIDENCE_LOG%"
    if errorlevel 1 exit /b 1
  ) else (
    echo [GATE] Optional evidence verify ^(set SIMD_GATE_REQUIRE_WINDOWS_EVIDENCE=1 to enforce^)
    call "%SELF%" verify-win-evidence "%WIN_EVIDENCE_LOG%"
    if errorlevel 1 (
      echo [GATE] SKIP optional evidence verify ^(verification failed; set SIMD_GATE_REQUIRE_WINDOWS_EVIDENCE=1 to enforce^)
    ) else (
      echo [GATE] Optional evidence verify PASS
    )
  )
) else (
  if /I "%SIMD_GATE_REQUIRE_WINDOWS_EVIDENCE%"=="1" (
    echo [GATE] FAIL required windows evidence log missing: %WIN_EVIDENCE_LOG%
    exit /b 1
  ) else (
    echo [GATE] SKIP evidence verify ^(windows log not present: %WIN_EVIDENCE_LOG%^)
  )
)

echo [GATE] OK
exit /b 0

:evidence_win
set "EVIDENCE_SCRIPT=%ROOT%collect_windows_b07_evidence.bat"
if not exist "%EVIDENCE_SCRIPT%" (
  echo [EVIDENCE] Missing collector: %EVIDENCE_SCRIPT%
  exit /b 2
)
call "%EVIDENCE_SCRIPT%"
exit /b %ERRORLEVEL%

:win_evidence_preflight
set "PREFLIGHT_SCRIPT=%ROOT%preflight_windows_b07_evidence_gh.sh"
if not exist "%PREFLIGHT_SCRIPT%" (
  echo [PREFLIGHT] Missing script: %PREFLIGHT_SCRIPT%
  exit /b 2
)
where bash >nul 2>nul
if errorlevel 1 (
  echo [PREFLIGHT] Missing bash ^(require Git Bash / WSL^)
  exit /b 2
)
echo [PREFLIGHT] Running: bash %PREFLIGHT_SCRIPT% %NORMALIZED_TEST_ARGS%
bash "%PREFLIGHT_SCRIPT%" %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:verify_win_evidence
set "VERIFY_SCRIPT=%ROOT%verify_windows_b07_evidence.bat"
set "VERIFY_ARGS=%NORMALIZED_TEST_ARGS%"
if not exist "%VERIFY_SCRIPT%" (
  echo [EVIDENCE] Missing verifier: %VERIFY_SCRIPT%
  exit /b 2
)
if "%VERIFY_ARGS%"=="" (
  call "%VERIFY_SCRIPT%" "%ROOT%logs\windows_b07_gate.log"
) else (
  call "%VERIFY_SCRIPT%" %VERIFY_ARGS%
)
exit /b %ERRORLEVEL%

:evidence_win_verify
set "EVIDENCE_SCRIPT=%ROOT%collect_windows_b07_evidence.bat"
set "VERIFY_SCRIPT=%ROOT%verify_windows_b07_evidence.bat"
if not exist "%EVIDENCE_SCRIPT%" (
  echo [EVIDENCE] Missing collector: %EVIDENCE_SCRIPT%
  exit /b 2
)
if not exist "%VERIFY_SCRIPT%" (
  echo [EVIDENCE] Missing verifier: %VERIFY_SCRIPT%
  exit /b 2
)
call "%EVIDENCE_SCRIPT%"
if errorlevel 1 exit /b 1
set "VERIFY_ARGS=%NORMALIZED_TEST_ARGS%"
if "%VERIFY_ARGS%"=="" (
  call "%VERIFY_SCRIPT%" "%ROOT%logs\windows_b07_gate.log"
) else (
  call "%VERIFY_SCRIPT%" %VERIFY_ARGS%
)
exit /b %ERRORLEVEL%

:finalize_win_evidence
set "FINALIZE_SCRIPT=%ROOT%finalize_windows_b07_closeout.sh"
if not exist "%FINALIZE_SCRIPT%" (
  echo [CLOSEOUT] Missing finalize script: %FINALIZE_SCRIPT%
  exit /b 2
)
where bash >nul 2>nul
if errorlevel 1 (
  echo [CLOSEOUT] Missing bash ^(require Git Bash / WSL^)
  exit /b 2
)
echo [CLOSEOUT] Running: bash %FINALIZE_SCRIPT% %NORMALIZED_TEST_ARGS%
bash "%FINALIZE_SCRIPT%" %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:win_closeout_3cmd
set "BATCH_ID="
for /f "tokens=1" %%A in ("%NORMALIZED_TEST_ARGS%") do set "BATCH_ID=%%A"
if "%BATCH_ID%"=="" set "BATCH_ID=SIMD-YYYYMMDD-152"
echo [CLOSEOUT] Windows evidence closeout: recommended command chain
echo.
echo Preferred canonical entry ^(Git Bash / WSL^):
echo    FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh closeout-release %BATCH_ID%
echo.
echo 0^) Preflight GH blockage ^(Git Bash / WSL, recommended^)
echo    bash tests/fafafa.core.simd/BuildOrTest.sh win-evidence-preflight
echo.
echo 1^) Collect and verify evidence ^(PowerShell/CMD^)
echo    tests\fafafa.core.simd\buildOrTest.bat evidence-win-verify
echo.
echo 2^) Backfill cross gate with fail-close ^(Git Bash / WSL^)
echo    SIMD_GATE_REQUIRE_WINDOWS_EVIDENCE=1 bash tests/fafafa.core.simd/BuildOrTest.sh gate
echo.
echo 3^) One-shot closeout ^(Git Bash / WSL^)
echo    bash tests/fafafa.core.simd/BuildOrTest.sh win-closeout-finalize %BATCH_ID%
echo.
echo 4^) Confirm freeze status ^(Git Bash / WSL^)
echo    bash tests/fafafa.core.simd/BuildOrTest.sh freeze-status
echo.
echo Notes:
echo    Step 3 runs finalize ^> freeze-status ^> apply, and apply is blocked unless freeze_ready=true.
echo    If step 0 returns RECENT_BILLING_BLOCK, fix GitHub Billing/quota first.
exit /b 0

:win_closeout_finalize
set "RUNNER_SCRIPT=%ROOT%run_windows_b07_closeout_finalize.sh"
if not exist "%RUNNER_SCRIPT%" (
  echo [CLOSEOUT] Missing runner: %RUNNER_SCRIPT%
  exit /b 2
)
where bash >nul 2>nul
if errorlevel 1 (
  echo [CLOSEOUT] Missing bash ^(require Git Bash / WSL^)
  exit /b 2
)
call "%ROOT%buildOrTest.bat" evidence-win-verify
if errorlevel 1 exit /b 1
set "SIMD_GATE_REQUIRE_WINDOWS_EVIDENCE=1"
echo [CLOSEOUT] Backfill cross gate ^(SIMD_GATE_REQUIRE_WINDOWS_EVIDENCE=1^)
bash "%ROOT%BuildOrTest.sh" gate
if errorlevel 1 exit /b 1
echo [CLOSEOUT] Running: bash %RUNNER_SCRIPT% %NORMALIZED_TEST_ARGS%
bash "%RUNNER_SCRIPT%" %NORMALIZED_TEST_ARGS%
exit /b %ERRORLEVEL%

:gate_summary_sample
set "SAMPLE_SCRIPT=%ROOT%generate_gate_summary_sample.py"
set "SAMPLE_SCENARIO=%~1"
if "%SAMPLE_SCENARIO%"=="" set "SAMPLE_SCENARIO=mixed"
set "SAMPLE_OUTPUT=%~2"
if "%SAMPLE_OUTPUT%"=="" set "SAMPLE_OUTPUT=%LOG_DIR%\gate_summary.sample.%SAMPLE_SCENARIO%.md"
if "%SIMD_GATE_STEP_WARN_MS%"=="" set "SIMD_GATE_STEP_WARN_MS=20000"
if "%SIMD_GATE_STEP_FAIL_MS%"=="" set "SIMD_GATE_STEP_FAIL_MS=120000"

if not exist "%SAMPLE_SCRIPT%" (
  echo [GATE-SUMMARY-SAMPLE] Missing generator: %SAMPLE_SCRIPT%
  exit /b 2
)

where py >nul 2>nul
if not errorlevel 1 (
  py -3 "%SAMPLE_SCRIPT%" --scenario "%SAMPLE_SCENARIO%" --warn-ms %SIMD_GATE_STEP_WARN_MS% --fail-ms %SIMD_GATE_STEP_FAIL_MS% --output "%SAMPLE_OUTPUT%"
  if errorlevel 1 exit /b 1
  echo [GATE-SUMMARY-SAMPLE] output=%SAMPLE_OUTPUT%
  exit /b 0
)

where python >nul 2>nul
if not errorlevel 1 (
  python "%SAMPLE_SCRIPT%" --scenario "%SAMPLE_SCENARIO%" --warn-ms %SIMD_GATE_STEP_WARN_MS% --fail-ms %SIMD_GATE_STEP_FAIL_MS% --output "%SAMPLE_OUTPUT%"
  if errorlevel 1 exit /b 1
  echo [GATE-SUMMARY-SAMPLE] output=%SAMPLE_OUTPUT%
  exit /b 0
)

echo [GATE-SUMMARY-SAMPLE] FAILED ^(python runtime not found; gate-summary-sample requires python^)
exit /b 2

:gate_summary_rehearsal
set "REHEARSAL_SCRIPT=%ROOT%rehearse_gate_summary_thresholds.sh"
if not exist "%REHEARSAL_SCRIPT%" (
  echo [GATE-SUMMARY-REHEARSAL] Missing script: %REHEARSAL_SCRIPT%
  exit /b 2
)

where bash >nul 2>nul
if errorlevel 1 (
  echo [GATE-SUMMARY-REHEARSAL] FAILED ^(bash runtime not found; gate-summary-rehearsal requires bash^)
  exit /b 2
)

bash "%REHEARSAL_SCRIPT%"
exit /b %ERRORLEVEL%

:gate_summary_inject
set "SAMPLE_SCRIPT=%ROOT%generate_gate_summary_sample.py"
set "SAMPLE_SCENARIO=%~1"
if "%SAMPLE_SCENARIO%"=="" set "SAMPLE_SCENARIO=mixed"
set "SUMMARY_FILE=%SIMD_GATE_SUMMARY_FILE%"
if "%SUMMARY_FILE%"=="" set "SUMMARY_FILE=%GATE_SUMMARY_LOG%"
set "SAMPLE_OUTPUT=%~2"
if "%SAMPLE_OUTPUT%"=="" set "SAMPLE_OUTPUT=%LOG_DIR%\rehearsal\injected\gate_summary.injected.%SAMPLE_SCENARIO%.md"
set "BACKUP_DIR=%LOG_DIR%\rehearsal\backups"
if "%SIMD_GATE_STEP_WARN_MS%"=="" set "SIMD_GATE_STEP_WARN_MS=20000"
if "%SIMD_GATE_STEP_FAIL_MS%"=="" set "SIMD_GATE_STEP_FAIL_MS=120000"

if not exist "%SAMPLE_SCRIPT%" (
  echo [GATE-SUMMARY-INJECT] Missing generator: %SAMPLE_SCRIPT%
  exit /b 2
)
if not exist "%LOG_DIR%\rehearsal\injected" mkdir "%LOG_DIR%\rehearsal\injected"
if not exist "%BACKUP_DIR%" mkdir "%BACKUP_DIR%"

where py >nul 2>nul
if not errorlevel 1 (
  py -3 "%SAMPLE_SCRIPT%" --scenario "%SAMPLE_SCENARIO%" --warn-ms %SIMD_GATE_STEP_WARN_MS% --fail-ms %SIMD_GATE_STEP_FAIL_MS% --output "%SAMPLE_OUTPUT%"
  if errorlevel 1 exit /b 1
  goto :gate_summary_inject_apply
)

where python >nul 2>nul
if not errorlevel 1 (
  python "%SAMPLE_SCRIPT%" --scenario "%SAMPLE_SCENARIO%" --warn-ms %SIMD_GATE_STEP_WARN_MS% --fail-ms %SIMD_GATE_STEP_FAIL_MS% --output "%SAMPLE_OUTPUT%"
  if errorlevel 1 exit /b 1
  goto :gate_summary_inject_apply
)

echo [GATE-SUMMARY-INJECT] FAILED ^(python runtime not found; gate-summary-inject requires python^)
exit /b 2

:gate_summary_inject_apply
if /I "%SIMD_GATE_SUMMARY_APPLY%"=="1" (
  set "STAMP=%DATE:~0,4%%DATE:~5,2%%DATE:~8,2%-%TIME:~0,2%%TIME:~3,2%%TIME:~6,2%"
  set "STAMP=%STAMP: =0%"
  set "BACKUP_FILE=%BACKUP_DIR%\gate_summary.backup.!STAMP!.md"
  if exist "%SUMMARY_FILE%" (
    copy /y "%SUMMARY_FILE%" "!BACKUP_FILE!" >nul
    echo [GATE-SUMMARY-INJECT] backup=!BACKUP_FILE!
  )
  copy /y "%SAMPLE_OUTPUT%" "%SUMMARY_FILE%" >nul
  echo [GATE-SUMMARY-INJECT] applied target=%SUMMARY_FILE%
) else (
  echo [GATE-SUMMARY-INJECT] non-invasive mode ^(set SIMD_GATE_SUMMARY_APPLY=1 to replace target^)
)

echo [GATE-SUMMARY-INJECT] sample=%SAMPLE_OUTPUT%
exit /b 0

:gate_summary_rollback
set "SUMMARY_FILE=%SIMD_GATE_SUMMARY_FILE%"
if "%SUMMARY_FILE%"=="" set "SUMMARY_FILE=%GATE_SUMMARY_LOG%"
set "BACKUP_DIR=%LOG_DIR%\rehearsal\backups"
set "RESTORE_FILE=%SIMD_GATE_SUMMARY_BACKUP_FILE%"

if "%RESTORE_FILE%"=="" (
  for /f "delims=" %%f in ('dir /b /a-d /o-n "%BACKUP_DIR%\gate_summary.backup.*.md" 2^>nul') do (
    set "RESTORE_FILE=%BACKUP_DIR%\%%f"
    goto :gate_summary_rollback_do
  )
) else (
  goto :gate_summary_rollback_do
)

echo [GATE-SUMMARY-ROLLBACK] No backup found
exit /b 2

:gate_summary_rollback_do
if not exist "%RESTORE_FILE%" (
  echo [GATE-SUMMARY-ROLLBACK] Backup not found: %RESTORE_FILE%
  exit /b 2
)
copy /y "%RESTORE_FILE%" "%SUMMARY_FILE%" >nul
echo [GATE-SUMMARY-ROLLBACK] restored=%SUMMARY_FILE% from=%RESTORE_FILE%
exit /b 0

:gate_summary_backups
set "BACKUP_DIR=%LOG_DIR%\rehearsal\backups"
if not exist "%BACKUP_DIR%" (
  echo [GATE-SUMMARY-BACKUPS] none
  exit /b 0
)

dir /b /a-d /o-n "%BACKUP_DIR%\gate_summary.backup.*.md" >nul 2>nul
if errorlevel 1 (
  echo [GATE-SUMMARY-BACKUPS] none
  exit /b 0
)

echo [GATE-SUMMARY-BACKUPS] dir=%BACKUP_DIR%
dir /b /a-d /o-n "%BACKUP_DIR%\gate_summary.backup.*.md"
exit /b 0

:gate_summary
set "SUMMARY_FILE=%SIMD_GATE_SUMMARY_FILE%"
if "%SUMMARY_FILE%"=="" set "SUMMARY_FILE=%GATE_SUMMARY_LOG%"
if "%SIMD_GATE_STEP_WARN_MS%"=="" set "SIMD_GATE_STEP_WARN_MS=20000"
if "%SIMD_GATE_STEP_FAIL_MS%"=="" set "SIMD_GATE_STEP_FAIL_MS=120000"
set "SUMMARY_FILTER=%SIMD_GATE_SUMMARY_FILTER%"
if "%SUMMARY_FILTER%"=="" set "SUMMARY_FILTER=ALL"
if "%SIMD_GATE_SUMMARY_MAX_DETAIL%"=="" set "SIMD_GATE_SUMMARY_MAX_DETAIL=260"

if not exist "%SUMMARY_FILE%" (
  echo [GATE-SUMMARY] Missing summary file: %SUMMARY_FILE%
  exit /b 2
)

echo [GATE-SUMMARY] %SUMMARY_FILE%
echo [GATE-SUMMARY] thresholds: warn_ms=%SIMD_GATE_STEP_WARN_MS%, fail_ms=%SIMD_GATE_STEP_FAIL_MS%
echo [GATE-SUMMARY] filter=%SUMMARY_FILTER%, max_detail=%SIMD_GATE_SUMMARY_MAX_DETAIL%

if /I "%SUMMARY_FILTER%"=="ALL" (
  type "%SUMMARY_FILE%"
) else if /I "%SUMMARY_FILTER%"=="FAIL" (
  findstr /r /c:"^| Time |" /c:"^|---|" /c:"| FAIL |" "%SUMMARY_FILE%"
) else if /I "%SUMMARY_FILTER%"=="SLOW" (
  findstr /r /c:"^| Time |" /c:"^|---|" /c:"| SLOW_WARN |" /c:"| SLOW_CRIT |" /c:"| SLOW_FAIL |" "%SUMMARY_FILE%"
) else (
  echo [GATE-SUMMARY] WARN: unsupported filter=%SUMMARY_FILTER%, fallback=ALL
  set "SUMMARY_FILTER=ALL"
  type "%SUMMARY_FILE%"
)

if /I "%SIMD_GATE_SUMMARY_JSON%"=="1" (
  set "SUMMARY_JSON_FILE=%SIMD_GATE_SUMMARY_JSON_FILE%"
  if "%SUMMARY_JSON_FILE%"=="" set "SUMMARY_JSON_FILE=%GATE_SUMMARY_JSON_LOG%"
  set "EXPORT_SCRIPT=%ROOT%export_gate_summary_json.py"
  if not exist "%EXPORT_SCRIPT%" (
    echo [GATE-SUMMARY] Missing exporter: %EXPORT_SCRIPT%
    exit /b 2
  )

  where py >nul 2>nul
  if not errorlevel 1 (
    py -3 "%EXPORT_SCRIPT%" --input "%SUMMARY_FILE%" --output "%SUMMARY_JSON_FILE%" --filter "%SUMMARY_FILTER%" --warn-ms %SIMD_GATE_STEP_WARN_MS% --fail-ms %SIMD_GATE_STEP_FAIL_MS%
    if errorlevel 1 exit /b 1
    echo [GATE-SUMMARY] json=%SUMMARY_JSON_FILE%
    exit /b 0
  )

  where python >nul 2>nul
  if not errorlevel 1 (
    python "%EXPORT_SCRIPT%" --input "%SUMMARY_FILE%" --output "%SUMMARY_JSON_FILE%" --filter "%SUMMARY_FILTER%" --warn-ms %SIMD_GATE_STEP_WARN_MS% --fail-ms %SIMD_GATE_STEP_FAIL_MS%
    if errorlevel 1 exit /b 1
    echo [GATE-SUMMARY] json=%SUMMARY_JSON_FILE%
    exit /b 0
  )

  echo [GATE-SUMMARY] FAILED ^(python runtime not found; SIMD_GATE_SUMMARY_JSON=1 requires python^)
  exit /b 2
)

exit /b 0
