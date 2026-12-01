# Sprawozdanie – Lab 3: Simple Cars Detector

## 1. Cel zadania

Celem pracy było przygotowanie aplikacji webowej w Streamlit, która przyjmuje ortofotomapę GeoTIFF, pokazuje jej obraz i georeferencję, a następnie pozwala uruchomić detekcję pojazdów. Aplikacja korzysta z modelu YOLO11n-obb, który zwraca obrócone ramki obiektów. Zastosowanie kafelkowania ma umożliwić wykrywanie małych samochodów na obrazie o dużej rozdzielczości.

## 2. Dane wejściowe

Przykładowy obraz `lab3/data/centrum_10cm.tif` pobrano z usługi **GUGiK Geoportal PZGIK ORTO WMS HighResolution**. Jest to fragment centrum Opola o wymiarach 800 × 800 m, zapisany jako GeoTIFF 8000 × 8000 pikseli, z trzema pasmami RGB, układem EPSG:2180 i rozmiarem piksela 0,10 × 0,10 m. Informacje o źródle i atrybucji GUGiK zapisano w metadanych pliku.

Obraz pobrano kafelkami z usługi WMS i połączono w jeden GeoTIFF. Przy zapytaniu WMS 1.3.0 uwzględniono kolejność osi układu EPSG:2180. Usługa HighResolution nie zwraca danych dla całego zasięgu; w obrazie widoczne są białe fragmenty bez pokrycia. Nie udało się ustalić, czy wynikało to z przebudowy Geoportalu, czy z ograniczenia dostępu do usługi — mówiąc mniej formalnie: albo przebudowywali Geoportal, albo dostaliśmy bana. Białe pola są brakiem danych ze źródła, a nie błędem samego wczytywania rastra.

![Widok całego rastra](lab3/screenshots/ortofotomapa_overview.png)

*Rysunek 1. Podgląd rastra 8000 × 8000 pikseli. Białe pola oznaczają obszary bez danych z usługi źródłowej.*

![Powiększony fragment rastra](lab3/screenshots/ortofotomapa_fragment.png)

*Rysunek 2. Powiększony fragment ortofotomapy.*

## 3. Aplikacja Streamlit

Aplikację zaimplementowano w pliku `lab3/app.py`. Użytkownik wgrywa plik GeoTIFF przez `st.file_uploader`. Raster jest odczytywany z pamięci przy użyciu `rasterio.io.MemoryFile`, dzięki czemu nie trzeba zapisywać przesłanego pliku tymczasowo na dysku. Do podglądu pobierane są maksymalnie trzy pierwsze pasma. Dane inne niż 8-bitowe są rozciągane do zakresu 0–255 na podstawie percentyli, aby można je było czytelnie wyświetlić.

W panelu bocznym prezentowane są wymiary i liczba pasm, typ danych, układ współrzędnych, rozdzielczość oraz współrzędne lewego górnego i prawego dolnego narożnika. Współrzędne pikseli można przeliczać na współrzędne mapy dzięki transformacji afinicznej zapisanej w GeoTIFF.

Podgląd jest wyświetlany w Plotly. Obraz jest zmniejszany wyłącznie na potrzeby wyświetlania, a osie zachowują współrzędne pikseli oryginalnego rastra. Dzięki temu można przybliżać i przesuwać obraz, a ramki detekcji rysować bez dodatkowego przeliczania ich pozycji.

![Aplikacja po wczytaniu GeoTIFF](lab3/screenshots/app_preview.png)

*Rysunek 3. Aplikacja po wczytaniu przykładowego GeoTIFF: widoczne metadane, plik wejściowy i podgląd.*

## 4. Detekcja pojazdów

Wykorzystano model `yolo11n-obb.pt` z biblioteki Ultralytics. Jeżeli pliku modelu nie ma lokalnie, aplikacja próbuje pobrać go przy pierwszym uruchomieniu. Model jest przechowywany w pamięci aplikacji przez `st.cache_resource`, by nie ładować go ponownie przy każdym odświeżeniu interfejsu.

Zamiast przekazywać cały raster modelowi naraz, obraz dzielony jest na kafelki 1024 × 1024 piksele z zakładką 128 pikseli. Zmniejszenie całego rastra mogłoby sprawić, że samochody zajmowałyby zbyt mało pikseli do rozpoznania. Zakładka zmniejsza ryzyko pominięcia pojazdu leżącego na granicy dwóch kafelków. Detekcje są przesuwane z układu współrzędnych kafelka do układu całego obrazu. Dodatkowo środek obiektu służy do eliminowania powtórnych detekcji z sąsiednich kafelków.

Zachowano klasy `small vehicle` i `large vehicle`. Wyniki trafiają do `st.session_state`, więc pozostają dostępne po zmianie progu pewności. Suwak filtruje gotowe predykcje bez ponownego uruchamiania modelu. Ramki są rysowane na podglądzie, a tabela zawiera klasę, pewność, kolumnę i wiersz piksela oraz współrzędne mapy środka pojazdu.

![Wynik detekcji pojazdów](lab3/screenshots/detekcja.png)

*Rysunek 4. Wynik działania modelu przy progu pewności 0,25: aplikacja wskazała 669 pojazdów. Żółte obrócone ramki oznaczają wykrycia. Białe obszary odpowiadają fragmentom bez danych w rastrze.*

## 5. Środowisko i uruchamianie

Dla zadania utworzono odrębne środowisko w `lab3/.venv` z Pythonem 3.11. Zainstalowano PyTorch 2.5.1 z CUDA 12.1, ponieważ ta wersja obsługuje architekturę `sm_61` karty GeForce MX150. Wykonano test operacji na CUDA, który potwierdził, że środowisko może wykonać obliczenia na GPU. Zależności zapisano w `lab3/requirements.txt`, a instrukcję odtworzenia środowiska w `lab3/README.md`.

Aplikację uruchamia się z katalogu głównego repozytorium:

```bash
./lab3/.venv/bin/python -m streamlit run lab3/app.py
```

## 6. Podsumowanie i ograniczenia

W ramach zadania przygotowano aplikację do wczytywania i przeglądania rastrów GeoTIFF, odczytu metadanych, kafelkowania obrazu oraz prezentacji wyników detekcji pojazdów z odniesieniem do współrzędnych mapy. Kafelkowanie jest istotne, ponieważ zachowuje szczegółowość małych obiektów, a transformacja GeoTIFF umożliwia przejście od pikseli do położenia geograficznego.

Dołączone zrzuty pokazują wczytanie obrazu oraz wynik predykcji: przy widocznym progu aplikacja wykryła 669 pojazdów. Liczba i jakość wykryć zależą m.in. od pokrycia i jakości ortofotomapy, widoczności pojazdów oraz ustawionego progu pewności. W dostarczonym obrazie część obszaru nie ma danych w źródłowej usłudze HighResolution, co należy uwzględnić przy interpretacji wyniku.
