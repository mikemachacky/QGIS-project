"""Simple Cars Detector: upload a GeoTIFF, detect vehicles tile by tile and draw boxes."""

import base64
import io
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from PIL import Image
from rasterio.io import MemoryFile
from ultralytics import YOLO

DISPLAY_MAX_PX = 3000
PLOTLY_CONFIG = {"scrollZoom": True, "displaylogo": False}
BOX_COLOR = "#ffe600"
MODEL_FILE = "yolo11n-obb.pt"
VEHICLE_CLASSES = {"small vehicle", "large vehicle"}
TILE = 1024
OVERLAP = 128
MIN_CONF = 0.1


@st.cache_data
def read_geotiff(data: bytes) -> tuple[np.ndarray, dict]:
    """GeoTIFF bytes -> RGB image (H, W, 3, uint8) and basic metadata."""
    with MemoryFile(data) as memfile, memfile.open() as src:
        bands = src.read(list(range(1, min(src.count, 3) + 1)))
        meta = {
            "width": src.width,
            "height": src.height,
            "count": src.count,
            "dtype": src.dtypes[0],
            "crs": src.crs.to_string() if src.crs else None,
            "res": src.res,
            "transform": src.transform,
        }
    if bands.shape[0] == 1:
        bands = np.repeat(bands, 3, axis=0)
    return to_uint8(bands).transpose(1, 2, 0), meta


def to_uint8(bands: np.ndarray) -> np.ndarray:
    """Stretch non-8-bit data to 0-255 using the 2nd and 98th percentiles."""
    if bands.dtype == np.uint8:
        return bands
    low, high = np.nanpercentile(bands, (2, 98))
    stretched = (np.clip((bands - low) / max(high - low, 1e-9), 0, 1) * 255)
    return np.nan_to_num(stretched).astype(np.uint8)


@st.cache_data
def image_source(image: np.ndarray) -> tuple[str, float]:
    """Return a JPEG data URI scaled for display and its original-pixel scale."""
    picture = Image.fromarray(image)
    picture.thumbnail((DISPLAY_MAX_PX, DISPLAY_MAX_PX))
    buffer = io.BytesIO()
    picture.save(buffer, format="JPEG", quality=85)
    return (
        "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode(),
        image.shape[1] / picture.width,
    )


@st.cache_resource
def load_model() -> YOLO:
    """Load and retain the Ultralytics oriented-bounding-box model."""
    return YOLO(MODEL_FILE)


def tiles(width: int, height: int) -> list[tuple[int, int]]:
    """Top-left corners (column, row) of overlapping tiles covering the image."""
    step = TILE - OVERLAP
    return [
        (col, row)
        for row in range(0, max(height - OVERLAP, 1), step)
        for col in range(0, max(width - OVERLAP, 1), step)
    ]


def detect_tile(image: np.ndarray, col: int, row: int) -> list[dict]:
    """Detect vehicles in one tile and return corners in whole-image pixels."""
    tile = image[row : row + TILE, col : col + TILE]
    result = load_model().predict(
        tile[..., ::-1].copy(),
        imgsz=TILE,
        conf=MIN_CONF,
        agnostic_nms=True,
        verbose=False,
    )[0]
    if result.obb is None:
        return []

    boxes = []
    for corners, cls, score in zip(
        result.obb.xyxyxyxy.cpu().numpy(),
        result.obb.cls.tolist(),
        result.obb.conf.tolist(),
    ):
        label = result.names[int(cls)]
        cx, cy = corners.mean(axis=0)
        inner = (
            (col == 0 or cx >= OVERLAP / 2)
            and (row == 0 or cy >= OVERLAP / 2)
            and (col + TILE >= image.shape[1] or cx < TILE - OVERLAP / 2)
            and (row + TILE >= image.shape[0] or cy < TILE - OVERLAP / 2)
        )
        if label in VEHICLE_CLASSES and inner:
            boxes.append({"label": label, "score": float(score), "corners": corners + (col, row)})
    return boxes


def interactive_view(image: np.ndarray, boxes: list[dict]) -> go.Figure:
    """Zoomable image with oriented vehicle boxes, using original-image pixel axes."""
    source, scale = image_source(image)
    fig = go.Figure(
        go.Image(
            source=source,
            dx=scale,
            dy=scale,
            x0=scale / 2,
            y0=scale / 2,
            hoverinfo="skip",
        )
    )
    xs, ys = [], []
    for box in boxes:
        corners = box["corners"]
        xs += [*corners[:, 0], corners[0, 0], None]
        ys += [*corners[:, 1], corners[0, 1], None]
    fig.add_trace(
        go.Scatter(
            x=xs,
            y=ys,
            mode="lines",
            line={"color": BOX_COLOR, "width": 2},
            hoverinfo="skip",
        )
    )
    centres = np.array([box["corners"].mean(axis=0) for box in boxes]).reshape(-1, 2)
    fig.add_trace(
        go.Scatter(
            x=centres[:, 0].tolist(),
            y=centres[:, 1].tolist(),
            mode="markers",
            marker={"size": 10, "opacity": 0},
            customdata=[[box["label"], box["score"]] for box in boxes],
            hovertemplate="%{customdata[0]}<br>pewność: %{customdata[1]:.2f}<extra></extra>",
        )
    )
    fig.update_layout(
        height=750,
        margin={"l": 0, "r": 0, "t": 0, "b": 0},
        dragmode="pan",
        showlegend=False,
    )
    fig.update_xaxes(visible=False, range=[0, image.shape[1]])
    fig.update_yaxes(visible=False, range=[image.shape[0], 0], scaleanchor="x")
    return fig


def results_table(boxes: list[dict], transform) -> pd.DataFrame:
    """Return class, confidence, pixel centre and map coordinates for each detection."""
    rows = []
    for box in boxes:
        col, row = box["corners"].astype(float).mean(axis=0)
        x, y = transform * (col, row)
        rows.append(
            {
                "klasa": box["label"],
                "pewność": round(box["score"], 2),
                "kolumna": round(col),
                "wiersz": round(row),
                "x": round(x, 2),
                "y": round(y, 2),
            }
        )
    return pd.DataFrame(rows, columns=["klasa", "pewność", "kolumna", "wiersz", "x", "y"])


st.set_page_config(page_title="Simple Cars Detector", page_icon="🚗", layout="wide")
st.title("🚗 Simple Cars Detector")
st.write("Wgraj zdjęcie lotnicze lub ortofotomapę w formacie GeoTIFF i kliknij „Wykrywaj”.")


if not Path(MODEL_FILE).is_file():
    with st.spinner("Pobieram model YOLO11n-obb (wymagane połączenie z internetem)..."):
        try:
            load_model()
        except Exception as exc:
            st.warning(f"Nie udało się pobrać modelu. Możesz ponowić próbę przy wykrywaniu: {exc}")

uploaded = st.file_uploader("Plik GeoTIFF", type=["tif", "tiff"])
if uploaded is None:
    st.stop()

try:
    image, meta = read_geotiff(uploaded.getvalue())
except Exception as exc:
    st.error(f"Nie udało się wczytać pliku GeoTIFF: {exc}")
    st.stop()

with st.sidebar:
    st.header("Metadane")
    st.write(f"Rozmiar: {meta['width']} × {meta['height']} px, pasma: {meta['count']} ({meta['dtype']})")
    st.write(f"Układ współrzędnych: {meta['crs'] or 'brak'}")
    if meta["crs"]:
        st.write(f"Rozmiar piksela: {meta['res'][0]:.2f} × {meta['res'][1]:.2f}")
    upper_left = meta["transform"] * (0, 0)
    lower_right = meta["transform"] * (meta["width"], meta["height"])
    st.write("Lewy górny narożnik (x, y):", upper_left)
    st.write("Prawy dolny narożnik (x, y):", lower_right)

if st.session_state.get("file_id") != uploaded.file_id:
    st.session_state.file_id = uploaded.file_id
    st.session_state.boxes = None

if st.button("Wykrywaj", type="primary"):
    positions = tiles(meta["width"], meta["height"])
    progress = st.progress(0.0, text="Wczytuję model...")
    boxes = []
    try:
        for i, (col, row) in enumerate(positions, start=1):
            boxes.extend(detect_tile(image, col, row))
            progress.progress(
                i / len(positions),
                text=f"Kafelek {i} z {len(positions)}: wykryto {len(boxes)} pojazdów",
            )
        st.session_state.boxes = boxes
    except Exception as exc:
        st.error(f"Wykrywanie nie powiodło się: {exc}")
        st.stop()

boxes = st.session_state.boxes
if boxes is None:
    st.caption("Kliknij „Wykrywaj”, aby rozpocząć analizę obrazu.")
    st.plotly_chart(interactive_view(image, []), config=PLOTLY_CONFIG, width="stretch")
    st.stop()

conf = st.slider("Próg pewności", MIN_CONF, 0.95, 0.25, 0.05)
shown = [box for box in boxes if box["score"] >= conf]
st.subheader(f"Wykryte pojazdy: {len(shown)}")
st.caption("Kółko myszy przybliża i oddala, przeciąganie przesuwa obraz, podwójne kliknięcie wraca do całości.")
st.plotly_chart(interactive_view(image, shown), config=PLOTLY_CONFIG, width="stretch")
st.dataframe(results_table(shown, meta["transform"]), hide_index=True)
