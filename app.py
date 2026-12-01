"""
Dashboard interactivo – Centrales eléctricas del mundo
Tarea 4 · Programación para el Análisis de Datos (203008069) · UNAD
Autor: Camilo Suárez Arango

Extensión comunicativa del EDA de la Tarea 3 sobre la
Global Power Plant Database (World Resources Institute / Kaggle).
Ejecutar localmente con:  streamlit run app.py
"""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np
import pandas as pd
import seaborn as sns
import streamlit as st
from scipy import stats

# --------------------------------------------------------------------------- #
# Configuración general
# --------------------------------------------------------------------------- #
st.set_page_config(
    page_title="Centrales eléctricas del mundo | Dashboard EDA",
    page_icon="⚡",
    layout="wide",
)
sns.set_theme(style="whitegrid", context="notebook")

BASE = Path(__file__).parent
RUTA_DATOS = BASE / "global_power_plant_database.csv"
RUTA_HALLAZGOS = BASE / "hallazgos.md"

COLORES = {"Fósil": "#8c564b", "Renovable": "#2ca02c", "Nuclear": "#9467bd", "Otra": "#7f7f7f"}
ORDEN_TIPOS = ["Fósil", "Renovable", "Nuclear", "Otra"]

# Nombres en español para una audiencia no técnica
NOMBRES_COMBUSTIBLE = {
    "Hydro": "Hidroeléctrica", "Solar": "Solar", "Wind": "Eólica", "Biomass": "Biomasa",
    "Geothermal": "Geotérmica", "Wave and Tidal": "Mareomotriz", "Coal": "Carbón",
    "Gas": "Gas", "Oil": "Petróleo", "Petcoke": "Coque de petróleo",
    "Cogeneration": "Cogeneración", "Nuclear": "Nuclear", "Waste": "Residuos",
    "Storage": "Almacenamiento", "Other": "Otra",
}
TIPO_POR_COMBUSTIBLE = {
    "Hidroeléctrica": "Renovable", "Solar": "Renovable", "Eólica": "Renovable",
    "Biomasa": "Renovable", "Geotérmica": "Renovable", "Mareomotriz": "Renovable",
    "Carbón": "Fósil", "Gas": "Fósil", "Petróleo": "Fósil", "Coque de petróleo": "Fósil",
    "Cogeneración": "Fósil", "Nuclear": "Nuclear",
}


# --------------------------------------------------------------------------- #
# Carga y preparación de datos (mismas decisiones de limpieza de la Tarea 3)
# --------------------------------------------------------------------------- #
@st.cache_data(show_spinner="Cargando datos de centrales eléctricas…")
def cargar_datos(ruta: Path) -> pd.DataFrame:
    df = pd.read_csv(ruta, low_memory=False)

    # 1. Coordenadas imposibles -> NaN (17 plantas en China)
    invalidas = (df["latitude"].abs() > 90) | (df["longitude"].abs() > 180)
    df.loc[invalidas, ["latitude", "longitude"]] = np.nan

    # 2. Combustible faltante y nombres en español
    df["combustible"] = df["fuel1"].map(NOMBRES_COMBUSTIBLE).fillna("Desconocido")
    df["tipo_energia"] = df["combustible"].map(TIPO_POR_COMBUSTIBLE).fillna("Otra")

    # 3. Variables derivadas
    df["anio_operacion"] = np.floor(df["commissioning_year"])  # años con decimales = promedio de unidades
    df["factor_planta"] = (df["estimated_generation_gwh"] * 1000 / (df["capacity_mw"] * 8760)).clip(upper=1)
    df["categoria_tamano"] = pd.cut(
        df["capacity_mw"], bins=[0, 10, 100, 1000, np.inf], right=False,
        labels=["Pequeña (<10 MW)", "Mediana (10–100 MW)", "Grande (100–1000 MW)", "Muy grande (≥1000 MW)"],
    )
    return df.rename(columns={"country_long": "pais", "name": "nombre", "capacity_mw": "capacidad_mw",
                              "estimated_generation_gwh": "generacion_estimada_gwh"})


def formato_num(x: float, dec: int = 1) -> str:
    """Número con separador de miles al estilo colombiano (1.234,5)."""
    if pd.isna(x):
        return "—"
    return f"{x:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def mostrar(fig, **kwargs):
    """Muestra la figura en Streamlit y la cierra para no acumular figuras en memoria (sugerencia IA 1.1)."""
    st.pyplot(fig, **kwargs)
    plt.close(fig)


# Marcas legibles en ejes logarítmicos: "1 MW", "10 MW", "1.000 MW" (sugerencia IA 2.5)
FORMATO_MW = FuncFormatter(lambda v, _: f"{v:,.0f} MW".replace(",", "."))
FORMATO_GWH = FuncFormatter(lambda v, _: f"{v:,.0f} GWh".replace(",", ".") if v >= 1 else f"{v:g} GWh")

if not RUTA_DATOS.exists():  # sugerencia IA 4.3
    st.error("No se encontró el archivo de datos `global_power_plant_database.csv`. "
             "Descárguelo de Kaggle y colóquelo junto a `app.py` (ver README).")
    st.stop()

df = cargar_datos(RUTA_DATOS)

# Valores iniciales de los filtros (permiten restablecerlos con un botón – sugerencia IA 2.1)
FILTROS_INICIALES = {
    "f_tipos": ORDEN_TIPOS, "f_combustibles": [], "f_paises": [],
    "f_tamano": (1, 25000), "f_anios": (1890, 2018), "f_sin_anio": True,
}


def restablecer_filtros():
    """Borra el estado de los filtros: al recrearse, cada widget vuelve a su valor inicial."""
    for clave in FILTROS_INICIALES:
        st.session_state.pop(clave, None)

# --------------------------------------------------------------------------- #
# Sidebar – filtros
# --------------------------------------------------------------------------- #
with st.sidebar:
    st.header("🎛️ Filtros")
    st.caption("Todos los indicadores y gráficos se actualizan con estos filtros.")

    tipos_sel = st.multiselect(
        "Tipo de energía", ORDEN_TIPOS, default=FILTROS_INICIALES["f_tipos"], key="f_tipos",
        help="Fósil: carbón, gas, petróleo. Renovable: agua, sol, viento, biomasa, geotermia.",
    )
    combustibles_disp = sorted(df.loc[df["tipo_energia"].isin(tipos_sel), "combustible"].unique())
    if "f_combustibles" in st.session_state:  # quita fuentes que ya no pertenecen al tipo elegido
        st.session_state["f_combustibles"] = [c for c in st.session_state["f_combustibles"] if c in combustibles_disp]
    combustibles_sel = st.multiselect(
        "Fuente específica (opcional)", combustibles_disp, key="f_combustibles",
        placeholder="Todas las fuentes del tipo elegido",
    )
    paises_sel = st.multiselect(
        "País (opcional)", sorted(df["pais"].dropna().unique()), default=[], key="f_paises",
        placeholder="Todos los países",
    )

    cap_min, cap_max = st.select_slider(
        "Tamaño de la planta (MW)",
        options=[1, 5, 10, 20, 50, 100, 250, 500, 1000, 2500, 5000, 10000, 25000],
        value=FILTROS_INICIALES["f_tamano"], key="f_tamano",
        help="Escala no lineal: la mayoría de plantas son pequeñas y unas pocas son gigantes.",
    )
    anio_min, anio_max = st.slider(
        "Año de entrada en operación", min_value=1890, max_value=2018, value=FILTROS_INICIALES["f_anios"], key="f_anios",
    )
    incluir_sin_anio = st.checkbox(
        "Incluir plantas sin año registrado", value=True, key="f_sin_anio",
        help="El 48 % de las plantas no tiene año de entrada en operación.",
    )

    st.button("↺ Restablecer filtros", on_click=restablecer_filtros)

    st.divider()
    st.caption("Fuente: Global Power Plant Database v1.1 – World Resources Institute (Kaggle).")

# Aplicación de filtros
mask = df["tipo_energia"].isin(tipos_sel)
if combustibles_sel:
    mask &= df["combustible"].isin(combustibles_sel)
if paises_sel:
    mask &= df["pais"].isin(paises_sel)
mask &= df["capacidad_mw"].between(cap_min, cap_max)
en_rango_anio = df["anio_operacion"].between(anio_min, anio_max)
mask &= en_rango_anio | (df["anio_operacion"].isna() & incluir_sin_anio)
dff = df[mask]

# --------------------------------------------------------------------------- #
# Encabezado
# --------------------------------------------------------------------------- #
st.title("⚡ ¿Cómo se produce la electricidad en el mundo?")
st.markdown(
    "Dashboard interactivo del análisis exploratorio de la **Global Power Plant Database**: "
    "**28.664 centrales eléctricas de 164 países**, con su tamaño, fuente de energía, año de construcción "
    "y producción estimada. Use los filtros de la izquierda para explorar."
)

if dff.empty:
    st.warning("Ninguna planta cumple los filtros seleccionados. Amplíe los rangos o quite algún filtro.")
    st.stop()

tab_hallazgos, tab_explorar, tab_graficos, tab_prueba, tab_acerca = st.tabs(
    ["💡 Hallazgos", "🔎 Exploración de datos", "📊 Visualizaciones", "🧪 Validación estadística", "ℹ️ Acerca del análisis"]
)

# --------------------------------------------------------------------------- #
# Funciones de gráficos (basados en la Parte 3 de la Tarea 3)
# --------------------------------------------------------------------------- #
def grafico_barras_combustible(data: pd.DataFrame):
    conteo = data["combustible"].value_counts()
    colores = [COLORES[TIPO_POR_COMBUSTIBLE.get(c, "Otra")] for c in conteo.index]
    fig, ax = plt.subplots(figsize=(8, max(3, 0.38 * len(conteo))))
    ax.barh(conteo.index[::-1], conteo.values[::-1], color=colores[::-1])
    for i, v in enumerate(conteo.values[::-1]):
        ax.text(v, i, f" {formato_num(v, 0)}", va="center", fontsize=9)
    ax.set_title("¿Cuántas plantas hay de cada fuente de energía?")
    ax.set_xlabel("Número de plantas")
    ax.set_ylabel("")
    fig.tight_layout()
    return fig


def grafico_caja_tamano(data: pd.DataFrame):
    orden = [t for t in ORDEN_TIPOS if t in data["tipo_energia"].unique()]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    sns.boxplot(data=data, x="tipo_energia", y="capacidad_mw", order=orden,
                hue="tipo_energia", palette=COLORES, legend=False, ax=ax)
    ax.set_yscale("log")
    ax.yaxis.set_major_formatter(FORMATO_MW)
    ax.set_title("¿Qué tan grandes son las plantas de cada tipo?")
    ax.set_xlabel("Tipo de energía")
    ax.set_ylabel("Tamaño de la planta (escala que crece de 10 en 10)")
    fig.tight_layout()
    return fig


def grafico_dispersion(data: pd.DataFrame):
    d = data[data["generacion_estimada_gwh"] > 0]
    fig, ax = plt.subplots(figsize=(8, 5))
    sns.scatterplot(data=d, x="capacidad_mw", y="generacion_estimada_gwh", hue="tipo_energia",
                    hue_order=[t for t in ORDEN_TIPOS if t in d["tipo_energia"].unique()],
                    palette=COLORES, alpha=0.4, s=12, edgecolor=None, ax=ax)
    if not d.empty:
        x_ref = np.logspace(0, np.log10(d["capacidad_mw"].max() + 1), 50)
        ax.plot(x_ref, x_ref * 8760 / 1000, "k--", lw=1, label="Máximo posible (24 h los 365 días)")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.xaxis.set_major_formatter(FORMATO_MW)
    ax.yaxis.set_major_formatter(FORMATO_GWH)
    ax.set_title("Plantas más grandes producen más energía… pero no todas por igual")
    ax.set_xlabel("Tamaño de la planta (escala que crece de 10 en 10)")
    ax.set_ylabel("Energía producida al año (escala que crece de 10 en 10)")
    ax.legend(title="Tipo de energía", markerscale=2, fontsize=8)
    fig.tight_layout()
    return fig


def grafico_tendencia(data: pd.DataFrame):
    d = data[data["anio_operacion"].between(1950, 2017)]
    anual = (d.groupby(["anio_operacion", "tipo_energia"])["capacidad_mw"].sum()
             .unstack(fill_value=0) / 1000)
    fig, ax = plt.subplots(figsize=(10, 4.5))
    for tipo in [t for t in ORDEN_TIPOS if t in anual.columns]:
        ax.plot(anual.index, anual[tipo], label=tipo, color=COLORES[tipo], lw=2)
    ax.set_title("Capacidad nueva puesta en operación cada año, por tipo de energía")
    ax.set_xlabel("Año de entrada en operación")
    ax.set_ylabel("Capacidad nueva (GW)")
    ax.legend(title="Tipo de energía")
    fig.tight_layout()
    return fig


def grafico_paises(data: pd.DataFrame, n: int = 10):
    top = data.groupby("pais")["capacidad_mw"].sum().nlargest(n).index
    d = (data[data["pais"].isin(top)].groupby(["pais", "tipo_energia"])["capacidad_mw"].sum()
         .div(1000).unstack(fill_value=0).reindex(top))
    d = d[[t for t in ORDEN_TIPOS if t in d.columns]]
    fig, ax = plt.subplots(figsize=(8, 5))
    d.plot(kind="bar", stacked=True, color=[COLORES[c] for c in d.columns], ax=ax, width=0.75)
    ax.set_title(f"Países con mayor capacidad instalada (top {len(top)}) y de dónde viene su energía")
    ax.set_xlabel("")
    ax.set_ylabel("Capacidad instalada (GW)")
    ax.set_xticklabels([("EE. UU." if p == "United States of America" else p) for p in d.index],
                       rotation=35, ha="right")
    ax.legend(title="Tipo de energía")
    fig.tight_layout()
    return fig


def grafico_plantas_vs_capacidad(data: pd.DataFrame):
    """Gráfico de la narrativa: % de plantas vs % de capacidad por tipo."""
    g = data.groupby("tipo_energia").agg(plantas=("capacidad_mw", "size"), capacidad=("capacidad_mw", "sum"))
    g = (100 * g / g.sum()).reindex([t for t in ORDEN_TIPOS if t in g.index])
    fig, ax = plt.subplots(figsize=(8, 4))
    x = np.arange(len(g))
    ax.bar(x - 0.2, g["plantas"], 0.4, label="% del número de plantas", color="#9ecae1")
    ax.bar(x + 0.2, g["capacidad"], 0.4, label="% de la capacidad total (MW)", color="#08519c")
    for i, (p, c) in enumerate(zip(g["plantas"], g["capacidad"])):
        ax.text(i - 0.2, p + 1, f"{p:.0f}%", ha="center", fontsize=9)
        ax.text(i + 0.2, c + 1, f"{c:.0f}%", ha="center", fontsize=9)
    ax.set_xticks(x, g.index)
    ax.set_ylabel("Porcentaje del total")
    ax.set_ylim(0, max(g.max()) * 1.18)
    ax.set_title("Hay más plantas renovables, pero la mayor parte de la energía instalada sigue siendo fósil")
    ax.legend()
    fig.tight_layout()
    return fig


# --------------------------------------------------------------------------- #
# Pestaña: Hallazgos (narrativa para audiencia no técnica)
# --------------------------------------------------------------------------- #
with tab_hallazgos:
    st.info("Esta sección resume el análisis completo de las 28.664 plantas y **no cambia con los filtros**. "
            "Para explorar con filtros, use las demás pestañas.", icon="ℹ️")
    with st.expander("📖 Cómo leer este dashboard (glosario rápido)"):
        st.markdown("""
- **Capacidad o tamaño de una planta (MW, megavatios):** la máxima electricidad que puede producir en un instante.
  Como referencia, 1 MW alcanza aproximadamente para cientos de hogares.
- **GW (gigavatios):** 1.000 MW. **GWh:** energía producida en el año.
- **Fósil:** carbón, gas y petróleo. **Renovable:** agua, sol, viento, biomasa y calor de la Tierra.
- **Factor de planta:** qué parte del año produciría la planta si funcionara a plena capacidad (de 0 a 1).
- **Promedio vs. tamaño típico (mediana):** el promedio se infla con unas pocas plantas gigantes; la mediana
  indica el tamaño de una planta "del montón".
""")
    narrativa = RUTA_HALLAZGOS.read_text(encoding="utf-8") if RUTA_HALLAZGOS.exists() else ""
    bloques = narrativa.split("<!-- GRAFICO_1 -->")
    st.markdown(bloques[0])
    if len(bloques) > 1:
        parte_2 = bloques[1].split("<!-- GRAFICO_2 -->")
        col_graf, _ = st.columns([2, 1])
        with col_graf:
            mostrar(grafico_plantas_vs_capacidad(df), width="stretch")
        st.markdown(parte_2[0])
        if len(parte_2) > 1:
            col_graf2, _ = st.columns([2, 1])
            with col_graf2:
                mostrar(grafico_tendencia(df), width="stretch")
            st.markdown(parte_2[1])

# --------------------------------------------------------------------------- #
# Pestaña: Exploración de datos
# --------------------------------------------------------------------------- #
with tab_explorar:
    st.subheader("Indicadores clave según los filtros activos")
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Plantas (conteo)", formato_num(len(dff), 0),
              delta=f"{100 * len(dff) / len(df):.1f} % del total", delta_color="off")
    c2.metric("Tamaño promedio", f"{formato_num(dff['capacidad_mw'].mean())} MW")
    c3.metric("Desviación estándar", f"{formato_num(dff['capacidad_mw'].std())} MW",
              help="Qué tanto varía el tamaño de una planta a otra. Un valor alto indica plantas muy diferentes entre sí.")
    c4.metric("Tamaño típico (mediana)", f"{formato_num(dff['capacidad_mw'].median())} MW",
              help="La mitad de las plantas es más pequeña que este valor. Es menos sensible a los gigantes que el promedio.")
    c5.metric("Capacidad total", f"{formato_num(dff['capacidad_mw'].sum() / 1000)} GW")

    st.markdown("##### Tabla de plantas")
    columnas = {"nombre": "Planta", "pais": "País", "combustible": "Fuente", "tipo_energia": "Tipo",
                "capacidad_mw": "Capacidad (MW)", "anio_operacion": "Año operación",
                "generacion_estimada_gwh": "Generación estimada (GWh/año)", "factor_planta": "Factor de planta"}
    tabla = dff[list(columnas)].rename(columns=columnas).sort_values("Capacidad (MW)", ascending=False)
    tabla["Año operación"] = tabla["Año operación"].map(lambda a: "Sin dato" if pd.isna(a) else str(int(a)))
    st.dataframe(
        tabla, width="stretch", hide_index=True, height=380,
        column_config={
            "Capacidad (MW)": st.column_config.NumberColumn(format="%.1f"),
            "Generación estimada (GWh/año)": st.column_config.NumberColumn(format="%.1f"),
            "Factor de planta": st.column_config.ProgressColumn(
                min_value=0, max_value=1, format="%.2f",
                help="Proporción del año en que la planta produciría a plena capacidad."),
        },
    )
    st.download_button("⬇️ Descargar datos filtrados (CSV)", tabla.to_csv(index=False).encode("utf-8"),
                       file_name="centrales_filtradas.csv", mime="text/csv")

    st.markdown("##### Resumen por tipo de energía")
    resumen = (dff.groupby("tipo_energia")["capacidad_mw"]
               .agg(Plantas="count", Promedio_MW="mean", Desviación_MW="std", Mediana_MW="median", Total_GW="sum"))
    resumen["Total_GW"] = resumen["Total_GW"] / 1000
    resumen.index.name = "Tipo de energía"
    st.dataframe(resumen.round(1), width="stretch")

    mapa = dff.dropna(subset=["latitude", "longitude"])
    if len(mapa) > 5000:  # sugerencia IA 1.4: aligerar el mapa
        mapa = mapa.nlargest(5000, "capacidad_mw")
    if not mapa.empty:
        st.markdown("##### ¿Dónde están las plantas?")
        if len(mapa) == 5000:
            st.caption("Para que el mapa cargue rápido se muestran las 5.000 plantas de mayor tamaño según los filtros.")
        st.map(mapa.rename(columns={"latitude": "lat", "longitude": "lon"}).assign(
            color=mapa["tipo_energia"].map({"Fósil": "#8c564bAA", "Renovable": "#2ca02cAA",
                                            "Nuclear": "#9467bdAA", "Otra": "#7f7f7fAA"})),
            color="color", size=3000, width="stretch")
        st.caption("Café: fósil · Verde: renovable · Morado: nuclear · Gris: otra.")

# --------------------------------------------------------------------------- #
# Pestaña: Visualizaciones
# --------------------------------------------------------------------------- #
with tab_graficos:
    st.caption("Gráficos de la Parte 3 de la Tarea 3, ahora actualizables con los filtros del panel izquierdo.")
    col_a, col_b = st.columns(2)
    with col_a:
        mostrar(grafico_barras_combustible(dff), width="stretch")
        st.caption("Cuenta plantas, no energía: muchas plantas solares pequeñas pesan igual que una gran térmica.")
    with col_b:
        mostrar(grafico_caja_tamano(dff), width="stretch")
        st.caption("La línea dentro de cada caja es el tamaño típico; los puntos sueltos son plantas excepcionalmente grandes.")

    col_c, col_d = st.columns(2)
    with col_c:
        mostrar(grafico_dispersion(dff), width="stretch")
        st.caption("Cada punto es una planta. Las nucleares y fósiles quedan más cerca de la línea punteada: "
                   "aprovechan más su capacidad que las solares o eólicas, que dependen del clima.")
    with col_d:
        mostrar(grafico_paises(dff), width="stretch")
        st.caption("Barras apiladas: cuánta capacidad de cada tipo tiene cada país.")

    if dff["anio_operacion"].between(1950, 2017).any():
        mostrar(grafico_tendencia(dff), width="stretch")
        st.caption("Solo incluye plantas que siguen operando y tienen año registrado. "
                   "La caída de 2016–2017 se debe a que los datos llegan hasta 2017–2018, no a una caída real.")

# --------------------------------------------------------------------------- #
# Pestaña: Validación estadística
# --------------------------------------------------------------------------- #
with tab_prueba:
    st.subheader("¿Las plantas fósiles son realmente más grandes que las renovables?")
    st.markdown(
        "Para saber si la diferencia de tamaño que se ve en los gráficos es **real** o podría deberse "
        "**al azar**, se comparó el tamaño promedio de los dos grupos con una prueba estadística "
        "(*prueba t de Welch*, la misma de la Tarea 3)."
    )

    fosil = dff.loc[dff["tipo_energia"] == "Fósil", "capacidad_mw"]
    renov = dff.loc[dff["tipo_energia"] == "Renovable", "capacidad_mw"]

    if len(fosil) >= 2 and len(renov) >= 2:
        t_stat, p_val = stats.ttest_ind(fosil, renov, equal_var=False)
        razon = fosil.mean() / renov.mean()

        m1, m2, m3 = st.columns(3)
        m1.metric("Tamaño promedio – Fósil", f"{formato_num(fosil.mean())} MW", help=f"{len(fosil):,} plantas")
        m2.metric("Tamaño promedio – Renovable", f"{formato_num(renov.mean())} MW", help=f"{len(renov):,} plantas")
        m3.metric("¿Cuántas veces más grande es la fósil?", f"{formato_num(razon)} veces")

        if p_val < 0.05:
            mayor, menor = ("fósiles", "renovables") if razon > 1 else ("renovables", "fósiles")
            prob = "menos de 1 en 1.000" if p_val < 0.001 else f"{formato_num(p_val * 100)} %"
            st.success(
                f"**Sí, la diferencia es real.** Con los filtros actuales, las plantas {mayor} son en promedio "
                f"**{formato_num(max(razon, 1 / razon))} veces más grandes** que las {menor}. "
                f"La probabilidad de ver una diferencia así solo por casualidad es de **{prob}**."
            )
        else:
            st.info(
                "**Con los filtros actuales no hay evidencia suficiente** para afirmar que un tipo de planta "
                "sea más grande que el otro: la diferencia observada podría deberse al azar "
                f"(probabilidad del {formato_num(p_val * 100, 0)} %)."
            )
    else:
        st.warning("Para hacer la comparación, los filtros deben incluir al menos 2 plantas fósiles y 2 renovables.")

    st.markdown("""
#### ¿Qué significa esto en la práctica?
- Una planta fósil típica (carbón, gas) es **mucho más grande** que una renovable típica (solar, eólica).
- Por eso, **para reemplazar la energía de una planta fósil se necesitan varias plantas renovables**, y más aún
  porque el sol y el viento no están disponibles todo el día.
- Eso implica más terreno, más permisos y **más redes de transmisión** para conectar muchas plantas pequeñas.
""")
    with st.expander("Detalle técnico (para analistas)"):
        st.markdown("""
- **Prueba:** t de Welch (`scipy.stats.ttest_ind`, `equal_var=False`), porque los grupos tienen tamaños y
  varianzas muy distintas (Levene p < 0,001 en la Tarea 3).
- **Hipótesis:** H₀: μ_fósil = μ_renovable · H₁: μ_fósil ≠ μ_renovable · α = 0,05.
- **Resultado con todo el dataset (Tarea 3):** fósil 429,4 MW (n = 8.216) vs renovable 72,6 MW (n = 19.028);
  t ≈ 45,4; p < 0,001 → se rechaza H₀. El resultado se mantiene en escala logarítmica.
- **Precauciones:** con muestras tan grandes casi cualquier diferencia resulta significativa, por eso se reporta
  también el tamaño del efecto (≈ 6 veces en la media, ≈ 10 veces en la mediana). La prueba asume independencia
  entre plantas, lo que puede no cumplirse para plantas del mismo país o fuente de datos.
""")
        if len(fosil) >= 2 and len(renov) >= 2:
            st.write(f"Con los filtros actuales: t = {t_stat:.2f}, p = {p_val:.2e}, "
                     f"n fósil = {len(fosil):,}, n renovable = {len(renov):,}.")

# --------------------------------------------------------------------------- #
# Pestaña: Acerca del análisis
# --------------------------------------------------------------------------- #
with tab_acerca:
    st.subheader("Acerca del análisis")
    st.markdown("""
**Datos:** *Global Power Plant Database* v1.1 del World Resources Institute (WRI), publicada en Kaggle.
Reúne información de más de 800 fuentes oficiales y abiertas sobre 28.664 centrales eléctricas en 164 países.

**Limpieza aplicada (heredada de la Tarea 3):**
- 17 plantas con coordenadas imposibles se excluyen del mapa.
- Los años de operación con decimales (promedio de varias unidades) se truncan al año entero.
- El factor de planta (energía producida ÷ máximo posible) se limita a 1, porque 1.670 registros daban valores imposibles.
- Las fuentes de energía se tradujeron al español y se agruparon en Fósil, Renovable, Nuclear y Otra
  (la cogeneración se cuenta como fósil).

**Limitaciones que conviene tener presentes:**
- La generación de energía es **estimada** por el WRI, no medida, para la mayoría de las plantas.
- El 48 % de las plantas no tiene año de entrada en operación y no se incluyen plantas ya cerradas.
- La cobertura es desigual: EE. UU. aporta el 28 % de los registros, mientras que países como Colombia
  tienen solo 21 plantas registradas (principalmente las grandes hidroeléctricas y térmicas).

**Autor:** Camilo Suárez Arango · Programación para el Análisis de Datos (203008069) · ECBTI – UNAD · Diciembre de 2026
""")
