# Lab 3 – Simple Cars Detector

## Środowisko lokalne

Środowisko Conda dla tego zadania znajduje się w `lab3/.venv` (Python 3.11). Jest niezależne od środowiska głównego projektu. Dla GeForce MX150 (architektura CUDA sm_61) użyto PyTorch 2.5.1 z CUDA 12.1.

Uruchamianie aplikacji z katalogu głównego repozytorium:

```bash
conda run -p ./lab3/.venv streamlit run lab3/app.py
```

Alternatywnie można aktywować środowisko:

```bash
conda activate ./lab3/.venv
streamlit run lab3/app.py
```

Jeśli odtwarzasz środowisko od zera:

```bash
conda create -y -p ./lab3/.venv python=3.11 pip
conda run -p ./lab3/.venv python -m pip install torch==2.5.1 torchvision==0.20.1 --index-url https://download.pytorch.org/whl/cu121
conda run -p ./lab3/.venv python -m pip install -r lab3/requirements.txt
```

Model `yolo11n-obb.pt` jest pobierany przez Ultralytics przy pierwszym uruchomieniu aplikacji, jeśli nie ma go lokalnie.
