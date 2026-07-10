from functools import lru_cache
import io
from pathlib import Path

import duckdb
import matplotlib
import pandas as pd

matplotlib.use("Agg")

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "backend" / "data"

CUBOS_PARQUET = DATA_DIR / "Cubos_completos_2020_2025.parquet"
PERSONAS_PARQUET = DATA_DIR / "procedimientos_personas.parquet"
CHOICES_PARQUET = DATA_DIR / "choices_etiquetas.parquet"
CLUES_INFO_PARQUET = DATA_DIR / "clues_info.parquet"
METAS_PARQUET = DATA_DIR / "metas.parquet"
MASTER_PPTX = DATA_DIR / "master_presentacion.pptx"

from .reporting.excel_export import crear_excel
from .reporting.pptx_report import crear_reporte_productividad


@lru_cache(maxsize=1)
def _connection() -> duckdb.DuckDBPyConnection:
    return duckdb.connect(database=":memory:")


@lru_cache(maxsize=1)
def _load_clues_info() -> pd.DataFrame:
    return pd.read_parquet(CLUES_INFO_PARQUET)


@lru_cache(maxsize=1)
def _load_metas() -> pd.DataFrame:
    return pd.read_parquet(METAS_PARQUET)


def cargar_choices() -> pd.DataFrame:
    return pd.read_parquet(CHOICES_PARQUET)


def _obtener_clues_relacionadas(clues_seleccionada: str, clues_info: pd.DataFrame) -> list[str]:
    fila = clues_info.loc[clues_info["clues_imb"] == clues_seleccionada, "clues_ssa_y_sme"]
    if fila.empty or pd.isna(fila.iloc[0]):
        return [clues_seleccionada]
    return [clues_seleccionada, fila.iloc[0]]


def _to_records(df: pd.DataFrame) -> list[dict]:
    clean = df.copy()
    for col in clean.columns:
        if pd.api.types.is_datetime64_any_dtype(clean[col]):
            clean[col] = clean[col].dt.strftime("%Y-%m-%d")
    return clean.where(pd.notnull(clean), None).to_dict(orient="records")


def _pivot_personas_anual(personas: pd.DataFrame) -> pd.DataFrame:
    if personas.empty:
        base = pd.DataFrame({"anio": [2024, 2025, 2026]})
        base["consulta_general"] = 0
        base["consulta_especialidad"] = 0
        base["procedimientos_qx"] = 0
        base["egresos"] = 0
        base["consulta_total"] = 0
        return base

    proc_map = {
        "general": "consulta_general",
        "especialidad": "consulta_especialidad",
        "qx": "procedimientos_qx",
        "egresos": "egresos",
        "consulta total": "consulta_total",
    }

    df = personas.copy()
    df["anio"] = df["fecha"].astype(float).astype(int)
    df["tipo_procedimiento"] = df["tipo_procedimiento"].map(proc_map).fillna(df["tipo_procedimiento"])
    pivot = (
        df.pivot_table(index="anio", columns="tipo_procedimiento", values="procedimientos", aggfunc="sum", fill_value=0)
        .reset_index()
    )

    out = pd.DataFrame({"anio": [2024, 2025, 2026]}).merge(pivot, on="anio", how="left").fillna(0)
    for col in ["consulta_general", "consulta_especialidad", "procedimientos_qx", "egresos", "consulta_total"]:
        if col not in out.columns:
            out[col] = 0

    # La fuente de personas puede no traer consulta_total consistente.
    out["consulta_total"] = out["consulta_general"] + out["consulta_especialidad"]
    return out


def _valor_anio(df: pd.DataFrame, anio: int, col: str) -> float:
    val = df.loc[df["anio"] == anio, col]
    if val.empty:
        return 0.0
    return float(val.iloc[0] or 0)


def _pct_delta(actual: float, base: float) -> float | None:
    if base == 0:
        return None
    return round(((actual - base) / base) * 100, 1)


def _mensual_series(historico: pd.DataFrame) -> list[dict]:
    if historico.empty:
        return []

    df = historico.copy()
    df["fecha"] = pd.to_datetime(df["fecha"])
    df["mes"] = df["fecha"].values.astype("datetime64[M]")
    monthly = (
        df.groupby("mes", as_index=False)
        .agg(
            consulta_total=("consulta_total", "sum"),
            procedimientos_qx=("procedimientos_qx", "sum"),
            egresos=("egresos", "sum"),
        )
        .sort_values("mes")
    )
    monthly["mes"] = monthly["mes"].dt.strftime("%Y-%m")
    return _to_records(monthly)


def _build_dashboard(historico: pd.DataFrame, personas: pd.DataFrame, metas: pd.DataFrame, clues: str) -> dict:
    serie_anual = _serie_anual(historico, metas, clues)
    anual_df = pd.DataFrame(serie_anual)
    personas_anual = _pivot_personas_anual(personas)

    metricas = [
        ("consulta_total", "Consultas totales", "meta_general", "meta_especialidad"),
        ("consulta_general", "Consulta general", "meta_general", None),
        ("consulta_especialidad", "Consulta especialidad", "meta_especialidad", None),
        ("procedimientos_qx", "Procedimientos quirurgicos", "meta_qx", None),
        ("egresos", "Egresos", "meta_egresos", None),
    ]

    cards = []
    productividad = []

    for key, titulo, meta_key_a, meta_key_b in metricas:
        v24 = _valor_anio(personas_anual, 2024, key)
        v25 = _valor_anio(personas_anual, 2025, key)
        v26 = _valor_anio(personas_anual, 2026, key)

        if v26 > 0:
            cards.append(
                {
                    "key": key,
                    "titulo": titulo,
                    "valor": int(v26),
                    "delta_vs_2025": _pct_delta(v26, v25),
                    "delta_vs_2024": _pct_delta(v26, v24),
                }
            )

        rows = []
        for anio in [2024, 2025, 2026]:
            avance = int(_valor_anio(personas_anual, anio, key))
            total = int(_valor_anio(anual_df, anio, key))
            meta = 0
            if anio == 2026:
                meta_a = int(_valor_anio(anual_df, anio, meta_key_a)) if meta_key_a else 0
                meta_b = int(_valor_anio(anual_df, anio, meta_key_b)) if meta_key_b else 0
                meta = meta_a + meta_b
            rows.append(
                {
                    "anio": anio,
                    "avance": avance,
                    "total": meta if anio == 2026 and meta > 0 else total,
                }
            )

        if any(r["avance"] > 0 for r in rows):
            productividad.append({"key": key, "titulo": titulo, "series": rows})

    return {
        "cards": cards,
        "productividad": productividad,
        "mensual": _mensual_series(historico),
    }


def _run_consultas(clues_seleccionada: str) -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    con = _connection()
    clues_info = _load_clues_info()
    clues_vector = _obtener_clues_relacionadas(clues_seleccionada, clues_info)

    historico_sql = """
        SELECT
            fecha,
            SUM(CAST(consultas_totales AS INT)) AS consulta_total,
            SUM(CAST(consultas_generales AS INT)) AS consulta_general,
            SUM(CAST(consultas_de_especialidad AS INT)) AS consulta_especialidad,
            SUM(CAST(procedimientos_quirurgicos AS INT)) AS procedimientos_qx,
            SUM(CAST(egresos AS INT)) AS egresos
        FROM parquet_scan(?)
        WHERE clues = ANY(?)
          AND fecha IS NOT NULL
        GROUP BY fecha
        ORDER BY fecha
        LIMIT 1000
    """

    personas_sql = """
        SELECT
            anio_insert AS fecha,
            tipo_procedimiento,
            procedimientos,
            personas
        FROM parquet_scan(?)
        WHERE id = ?
        ORDER BY tipo_procedimiento, fecha
    """

    historico = con.execute(historico_sql, [str(CUBOS_PARQUET), clues_vector]).fetchdf()
    personas = con.execute(personas_sql, [str(PERSONAS_PARQUET), clues_seleccionada]).fetchdf()
    return historico, personas, clues_vector


def _serie_anual(historico: pd.DataFrame, metas: pd.DataFrame, clues: str) -> list[dict]:
    if historico.empty:
        base = pd.DataFrame({"anio": [2024, 2025, 2026]})
    else:
        df = historico.copy()
        df["fecha"] = pd.to_datetime(df["fecha"])
        df["anio"] = df["fecha"].dt.year
        resumen = df.groupby("anio", as_index=False).agg(
            consulta_general=("consulta_general", "sum"),
            consulta_especialidad=("consulta_especialidad", "sum"),
            procedimientos_qx=("procedimientos_qx", "sum"),
            egresos=("egresos", "sum"),
        )
        base = pd.DataFrame({"anio": [2024, 2025, 2026]}).merge(resumen, on="anio", how="left").fillna(0)

    metas_filtrado = metas[metas["clues_imb"] == clues]
    meta_general = int(metas_filtrado["meta_general_anual"].fillna(0).sum()) if not metas_filtrado.empty else 0
    meta_esp = int(metas_filtrado["meta_especialidad_anual"].fillna(0).sum()) if not metas_filtrado.empty else 0
    meta_qx = int(metas_filtrado["meta_cirugia_anual"].fillna(0).sum()) if not metas_filtrado.empty else 0
    meta_egresos = int(metas_filtrado["meta_egresos_anual"].fillna(0).sum()) if not metas_filtrado.empty else 0

    items = []
    for _, row in base.iterrows():
        anio = int(row["anio"])
        items.append(
            {
                "anio": anio,
                "consulta_general": int(row.get("consulta_general", 0) or 0),
                "consulta_especialidad": int(row.get("consulta_especialidad", 0) or 0),
                "consulta_total": int((row.get("consulta_general", 0) or 0) + (row.get("consulta_especialidad", 0) or 0)),
                "procedimientos_qx": int(row.get("procedimientos_qx", 0) or 0),
                "egresos": int(row.get("egresos", 0) or 0),
                "meta_general": meta_general if anio == 2026 else None,
                "meta_especialidad": meta_esp if anio == 2026 else None,
                "meta_qx": meta_qx if anio == 2026 else None,
                "meta_egresos": meta_egresos if anio == 2026 else None,
            }
        )
    return items


def consultar_clues(clues_seleccionada: str) -> dict:
    historico, personas, clues_vector = _run_consultas(clues_seleccionada)
    metas = _load_metas()

    resumen = {
        "filas_historico": int(len(historico)),
        "filas_personas": int(len(personas)),
        "consulta_general_total": int(historico["consulta_general"].fillna(0).sum()) if not historico.empty else 0,
        "consulta_especialidad_total": int(historico["consulta_especialidad"].fillna(0).sum()) if not historico.empty else 0,
        "procedimientos_qx_total": int(historico["procedimientos_qx"].fillna(0).sum()) if not historico.empty else 0,
        "egresos_total": int(historico["egresos"].fillna(0).sum()) if not historico.empty else 0,
    }

    return {
        "clues": clues_seleccionada,
        "clues_relacionadas": clues_vector,
        "resumen": resumen,
        "serie_anual": _serie_anual(historico, metas, clues_seleccionada),
        "dashboard": _build_dashboard(historico, personas, metas, clues_seleccionada),
        "historico": _to_records(historico),
        "personas": _to_records(personas),
    }


def generar_excel_bytes(clues_seleccionada: str) -> bytes:
    historico, personas, _ = _run_consultas(clues_seleccionada)
    clues_info = _load_clues_info()
    workbook = crear_excel(clues_seleccionada, clues_info, historico, personas)

    buf = io.BytesIO()
    workbook.save(buf)
    return buf.getvalue()


def generar_pptx_bytes(clues_seleccionada: str) -> bytes:
    historico, personas, _ = _run_consultas(clues_seleccionada)
    clues_info = _load_clues_info()
    metas = _load_metas()

    presentacion = crear_reporte_productividad(
        codigo_clues=clues_seleccionada,
        clues_info=clues_info,
        metas=metas,
        historicos=historico,
        procedimientos_personas=personas,
        ruta_master=str(MASTER_PPTX),
    )

    buf = io.BytesIO()
    presentacion.save(buf)
    return buf.getvalue()
