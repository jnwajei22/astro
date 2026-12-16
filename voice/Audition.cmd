@echo off
setlocal
cd /d "%~dp0"
set "DATA=%LOCALAPPDATA%\ASTRO\VoiceDesign"
set "PY=%DATA%\env\Scripts\python.exe"
if not exist "%DATA%" mkdir "%DATA%"
if exist "%DATA%\ready-1" if exist "%PY%" goto play
echo First run downloads a dedicated Python 3.12 environment, CUDA libraries and 4.52 GB of speech weights.
echo Allow 16 GB free for setup. This does not change your existing Python.
choice /M "Continue"
if errorlevel 2 exit /b
if not exist "%DATA%\bootstrap\Scripts\uv.exe" (
    py -3 -m venv "%DATA%\bootstrap" || goto fail
    "%DATA%\bootstrap\Scripts\python.exe" -m pip install uv || goto fail
)
set "UV=%DATA%\bootstrap\Scripts\uv.exe"
if not exist "%PY%" "%UV%" venv --python 3.12 "%DATA%\env" || goto fail
"%UV%" pip install --python "%PY%" torch==2.8.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128 || goto fail
"%UV%" pip install --python "%PY%" qwen-tts==0.1.1 || goto fail
"%PY%" -c "import os; from huggingface_hub import snapshot_download; snapshot_download('Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign',revision='5ecdb67327fd37bb2e042aab12ff7391903235d3',local_dir=os.path.join(os.environ['DATA'],'model'))" || goto fail
echo ready>"%DATA%\ready-1"
:play
echo Close GPU-heavy applications before generating.
"%PY%" design.py --model "%DATA%\model" --out "%DATA%\auditions" || goto fail
start "" "%DATA%\auditions"
choice /C ABCX /M "Save A, B, C as the reference, or X to skip"
if errorlevel 4 exit /b
set "PICK=A"
if errorlevel 2 set "PICK=B"
if errorlevel 3 set "PICK=C"
"%PY%" design.py --out "%DATA%\auditions" --pick %PICK% || goto fail
pause
exit /b
:fail
echo Setup or generation stopped. Keep the error above for troubleshooting.
pause
exit /b 1
