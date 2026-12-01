# Sprawozdanie – część A: GeoPandas

## 1. Cel ćwiczenia

Celem ćwiczenia było zapoznanie się z biblioteką GeoPandas oraz podstawowymi operacjami na danych przestrzennych. W ramach zadania utworzono geometrie, przeprowadzono analizę i czyszczenie danych pomiarowych oraz przygotowano wizualizację rozmieszczenia czujników PM2.5 na mapie.

## 2. A1 – Tworzenie geometrii przestrzennych

Za pomocą biblioteki Shapely utworzono dwa obiekty geometryczne: punkt reprezentujący Rynek w Opolu oraz poligon w kształcie kwadratu. Następnie obiekty umieszczono w strukturze GeoDataFrame z przypisanym układem współrzędnych EPSG:4326.

Sprawdzono typy utworzonych geometrii oraz układ odniesienia. Potwierdzono, że obiekty mają odpowiednio typ Point i Polygon.

![Rysunek 1 Wynik tworzenia geometrii punktowej i poligonowej](img/polygons.png)

*Rysunek 1. Wynik tworzenia geometrii punktowej i poligonowej.*

## 3. A2 – Wczytanie i analiza danych

Wczytano dane pomiarowe z pliku CSV zawierającego lokalizacje czujników oraz wartości stężenia pyłu PM2.5. Kolumnę z datą pomiaru zinterpretowano jako datę i czas.

Przeprowadzono analizę danych obejmującą statystyki opisowe, sprawdzenie brakujących wartości oraz identyfikację zduplikowanych rekordów. Wykryto nieprawidłowe wartości współrzędnych, braki danych oraz wartości PM2.5 oznaczone jako -999.

![Rysunek 2 Dane z CSV](img/csv_data.png)

*Rysunek 2. Dane z pliku CSV.*

## 4. A3 – Czyszczenie danych

Przygotowano kopię danych przeznaczoną do dalszej analizy. Usunięto zduplikowane rekordy oraz wiersze, w których brakowało współrzędnych geograficznych.

Następnie wykryto rekordy, w których szerokość i długość geograficzna zostały zamienione miejscami. Nieprawidłowe współrzędne poprawiono, a rekordy z ujemnymi wartościami PM2.5 usunięto jako zawierające niepoprawne pomiary.

Po zakończeniu czyszczenia zbiór zawierał 130 rekordów. Uzyskane współrzędne wskazywały na obszar Opola i okolic.

![Rysunek 3 Przefiltrowane Dane](img/fixed_data.png)

*Rysunek 3. Przefiltrowane dane.*

## 5. A4 – Utworzenie GeoDataFrame i wizualizacja

Na podstawie oczyszczonych danych utworzono GeoDataFrame. Geometrię punktową wygenerowano na podstawie długości i szerokości geograficznej, przypisując układ współrzędnych EPSG:4326.

Sprawdzono typ geometrii, układ współrzędnych oraz graniczne wartości współrzędnych. Następnie przygotowano interaktywną mapę rozmieszczenia czujników, na której kolor punktów przedstawiał wartość stężenia PM2.5.

Dodatkowo sprawdzono wpływ zamiany kolejności współrzędnych podczas tworzenia geometrii. Wykazano, że nieprawidłowa kolejność długości i szerokości geograficznej powoduje umieszczenie punktów poza obszarem Opola.

![Rysunek 4 Mapa Opola](img/opole_map.png)

*Rysunek 4. Mapa Opola.*

## 6. Rasterio – analiza zobrazowań Sentinel-2 i NDVI

### 6.1. Pozyskanie danych i przygotowanie rastrów

Dane satelitarne Sentinel-2 (pasma B04 – czerwone i B08 – bliska podczerwień) zostały pobrane z **Copernicus Browser** na podstawie granic administracyjnych Opola znajdujących się w folderze `lab2/lab_geo/dane`. W projekcie wykorzystano również przygotowany obraz kompozycji barwnej `true.tiff` oraz granice dzielnic zapisane w pliku `opole_districts.geojson`.

Następnie wczytano pliki GeoTIFF za pomocą Rasterio i sprawdzono metadane rastrów: układ współrzędnych, wymiary, rozdzielczość oraz wartość NoData. Oba pasma źródłowe miały układ EPSG:4326 i jednakowe wymiary 1250 × 1097 pikseli. Odczytane dane przekształcono do tablic NumPy.

### 6.2. Reprojekcja i obliczenie NDVI

Aby wykonywać obliczenia powierzchniowe w jednostkach metrycznych, oba pasma przeprojektowano do układu EPSG:2180. Przy użyciu funkcji `calculate_default_transform` i `reproject` utworzono dla nich wspólną siatkę o rozdzielczości 10 × 10 m. Do resamplingu zastosowano metodę biliniową, a niepoprawne piksele uwzględniano jako wartości NaN.

Na podstawie pasma B08 (NIR) i B04 (Red) obliczono wskaźnik NDVI według wzoru:

`NDVI = (B08 - B04) / (B08 + B04)`

Piksele, dla których suma pasm była równa zero lub dane były niedostępne, potraktowano jako brak danych. Wynik zapisano jako jednopasmowy GeoTIFF `ndvi_opole.tif` w układzie EPSG:2180.

### 6.3. Klasyfikacja pokrycia terenu

Wartości NDVI pogrupowano w cztery klasy: woda (NDVI < 0), zabudowa lub gleba (0–0,2), niska zieleń (0,2–0,5) oraz gęsta zieleń (co najmniej 0,5). Ponieważ piksel siatki 10 × 10 m ma powierzchnię 100 m², jego powierzchnia odpowiada 0,01 ha. Zliczenie pikseli w klasach pozwoliło oszacować powierzchnie: woda – 157,3 ha, zabudowa/gleba – 2131,7 ha, niska zieleń – 4663,8 ha, a gęsta zieleń – 8124,8 ha.

### 6.4. Statystyki dla dzielnic

Granice dzielnic wczytano z pliku GeoJSON i przeprojektowano do EPSG:2180, aby dopasować je do rastra NDVI. Dla każdej dzielnicy wycięto fragment rastra za pomocą `rasterio.mask.mask`, a następnie obliczono średnie NDVI, powierzchnię zieleni (NDVI ≥ 0,3) oraz jej procentowy udział w analizowanym fragmencie.

Najwyższą powierzchnię zieleni w zestawieniu uzyskały dzielnice Grudzice (1173,7 ha), Czarnowąsy (998,9 ha), Świerkle (841,0 ha) i Wrzoski (807,5 ha). Wartości zależą od zasięgu zobrazowania i od przyjętego progu NDVI, dlatego należy je interpretować jako wyniki analizy tego konkretnego rastra, a nie pełną inwentaryzację terenów zielonych.

![Średnie NDVI w dzielnicach Opola](img/ndvi_dzielnice.png)

*Rysunek 5. Średnie wartości NDVI w dzielnicach Opola. Obraz zapisano z wyniku komórki notatnika.*

## 7. Wnioski

Python wraz z bibliotekami GeoPandas i Rasterio umożliwił przygotowanie, czyszczenie i analizę danych wektorowych oraz rastrowych. GeoPandas pozwolił przekształcić pomiary z pliku CSV w obiekty geograficzne, analizować relacje między punktami i granicami dzielnic oraz przygotować mapy. Rasterio posłużyło do odczytu metadanych i pikseli GeoTIFF, reprojekcji pasm na wspólną siatkę, wyznaczenia NDVI, klasyfikacji pokrycia terenu oraz obliczenia statystyk strefowych. Połączenie tych bibliotek pozwala analizować zarówno lokalizacje pomiarów, jak i przestrzenny rozkład cech powierzchni ziemi.
