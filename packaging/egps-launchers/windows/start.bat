@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
set "EGPS_JAVA="
if exist "jre\bin\java.exe" set "EGPS_JAVA=%CD%\jre\bin\java.exe"
if not defined EGPS_JAVA if defined JAVA_HOME if exist "%JAVA_HOME%\bin\java.exe" set "EGPS_JAVA=%JAVA_HOME%\bin\java.exe"
if not defined EGPS_JAVA for /f "delims=" %%J in ('where java.exe 2^>nul') do if not defined EGPS_JAVA set "EGPS_JAVA=%%J"
if not defined EGPS_JAVA (
  echo Java 25 or newer is required. Set JAVA_HOME or add Java to PATH. >&2
  popd
  exit /b 1
)
set "EGPS_MAJOR=0"
set "EGPS_VERSION_FILE=%TEMP%\egps-java-%RANDOM%-%RANDOM%.txt"
"%EGPS_JAVA%" -XshowSettings:properties -version > "%EGPS_VERSION_FILE%" 2>&1
for /f "usebackq tokens=1,2,3" %%A in ("%EGPS_VERSION_FILE%") do if "%%A"=="java.specification.version" set "EGPS_MAJOR=%%C"
del /q "%EGPS_VERSION_FILE%"
echo %EGPS_MAJOR%| findstr /r "^[0-9][0-9]*$" >nul || goto invalid_java
if %EGPS_MAJOR% LSS 25 goto invalid_java
"%EGPS_JAVA%" -classpath "./dependency-egps/*" @eGPS2.args -splash:./laucher.gif -Xms256m -Xmx8g egps2.Launcher %*
set "EGPS_STATUS=%ERRORLEVEL%"
popd
exit /b %EGPS_STATUS%
:invalid_java
echo Java 25 or newer is required. >&2
popd
exit /b 1
