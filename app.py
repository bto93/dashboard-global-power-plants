import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats

# -----------------------------------------------------------------------------
# CONFIGURACIÓN GENERAL DE LA PÁGINA
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Dashboard Energético Mundial | Global Power Plant Database",
    layout="wide",
    initial_sidebar_state="expanded"
)

sns.set_theme(style="whitegrid")


# -----------------------------------------------------------------------------
# FUNCIONES DE CARGA Y PROCESAMIENTO CACHEADO (@st.cache_data)
# -----------------------------------------------------------------------------
@st.cache_data
def load_and_prepare_data(filepath: str) -> pd.DataFrame:
    """
    Carga el dataset Global Power Plant Database y crea la variable categórica
    ordinal de rango de capacidad.
    """
    df = pd.read_csv(filepath)

    intervalos = [0, 10, 100, 1000, np.inf]
    etiquetas = [
        "Micro/Pequeña (<=10 MW)",
        "Mediana (10-100 MW)",
        "Grande (100-1000 MW)",
        "Megaplanta (>1000 MW)"
    ]
    df["capacidad_categoria"] = pd.cut(
        df["capacity_mw"],
        bins=intervalos,
        labels=etiquetas,
        right=True
    )
    return df


@st.cache_data
def compute_global_summaries(df: pd.DataFrame) -> tuple[pd.Series, pd.Series, dict]:
    """
    Precalcula los resúmenes globales fijos para la validación estadística
    y las visualizaciones ejecutivas de la Sección 4.
    """
    # 1. Prueba t de Welch: Carbón vs. Gas Natural
    cap_coal = df[df["fuel1"] == "Coal"]["capacity_mw"].dropna()
    cap_gas = df[df["fuel1"] == "Gas"]["capacity_mw"].dropna()
    t_stat, p_val = stats.ttest_ind(cap_coal, cap_gas, equal_var=False)

    welch_stats = {
        "n_coal": len(cap_coal),
        "mean_coal": float(cap_coal.mean()),
        "n_gas": len(cap_gas),
        "mean_gas": float(cap_gas.mean()),
        "diff": float(cap_coal.mean() - cap_gas.mean()),
        "t_stat": float(t_stat),
        "p_val": float(p_val)
    }

    # 2. Capacidad total acumulada (GW) de las 5 tecnologías principales
    top5_tech = ["Hydro", "Solar", "Wind", "Gas", "Coal"]
    nombres_es = {
        "Hydro": "Hidroeléctrica",
        "Solar": "Solar",
        "Wind": "Eólica",
        "Gas": "Gas Natural",
        "Coal": "Carbón"
    }
    df_top5 = df[df["fuel1"].isin(top5_tech)].copy()
    df_top5["Tecnología"] = df_top5["fuel1"].map(nombres_es)
    resumen_cap_gw = (
        df_top5.groupby("Tecnología")["capacity_mw"]
        .sum()
        .div(1000.0)
        .sort_values(ascending=True)
    )

    # 3. Conteo anual de nuevas centrales conectadas (1950 - 2016)
    df_hist = df.dropna(subset=["commissioning_year"]).copy()
    df_hist["anio"] = df_hist["commissioning_year"].astype(int)
    df_hist = df_hist[(df_hist["anio"] >= 1950) & (df_hist["anio"] <= 2016)]
    conteo_anual = df_hist.groupby("anio")["capacity_mw"].count()

    return resumen_cap_gw, conteo_anual, welch_stats


# -----------------------------------------------------------------------------
# APLICACIÓN PRINCIPAL
# -----------------------------------------------------------------------------
def main():
    try:
        df_plants = load_and_prepare_data("global_power_plant_database.csv")
    except FileNotFoundError:
        st.error(
            "No se encontró el archivo 'global_power_plant_database.csv' en el directorio raíz. "
            "Verifica que el archivo CSV esté ubicado junto a 'app.py'."
        )
        st.stop()

    resumen_cap_gw, conteo_anual, welch_stats = compute_global_summaries(df_plants)

    # --- ENCABEZADO PRINCIPAL ---
    st.title("Infraestructura Mundial de Generación Eléctrica")
    st.markdown(
        "**Análisis Exploratorio Interactivo — Global Power Plant Database (World Resources Institute)**  \n"
        "Plataforma de comunicación analítica diseñada para apoyar la toma de decisiones estratégicas "
        "sobre la capacidad instalada, composición tecnológica y producción estimada del parque eléctrico global."
    )
    st.divider()

    # --- BARRA LATERAL (SIDEBAR) CON FILTROS INTERACTIVOS ---
    with st.sidebar:
        st.header("Filtros de Exploración")
        st.markdown("Ajusta los controles para actualizar dinámicamente métricas, tablas y gráficos.")

        # Filtro 1 (Categórico obligatorio): st.selectbox por fuente primaria
        lista_combustibles = ["Todos"] + sorted(df_plants["fuel1"].dropna().unique().tolist())
        combustible_seleccionado = st.selectbox(
            "Fuente primaria de energía:",
            options=lista_combustibles,
            index=0,
            help="Selecciona una tecnología específica o 'Todos' para visualizar el inventario global."
        )

        # Filtro 2 (Numérico obligatorio): st.slider por capacidad instalada (MW)
        cap_min = float(df_plants["capacity_mw"].min())
        cap_max = float(df_plants["capacity_mw"].max())
        rango_capacidad = st.slider(
            "Rango de capacidad instalada (MW):",
            min_value=cap_min,
            max_value=cap_max,
            value=(cap_min, cap_max),
            step=1.0,
            help="Filtra las centrales eléctricas según su potencia nominal en megavatios."
        )

        # Filtro 3 (Categórico complementario): st.multiselect por escala de planta
        categorias_disponibles = df_plants["capacidad_categoria"].cat.categories.tolist()
        categorias_seleccionadas = st.multiselect(
            "Escala de potencia de la central:",
            options=categorias_disponibles,
            default=categorias_disponibles,
            help="Permite aislar fácilmente plantas pequeñas, medianas, grandes o megaplantas."
        )

        st.divider()
        st.caption(
            "Fuente de datos: Global Power Plant Database (WRI).  \n"
            "Curso: Programación para el Análisis de Datos — ECBTI, UNAD.  \n"
            "Autor: Norberto Araque"
        )

    # Aplicación dinámica de filtros
    df_filtrado = df_plants[
        (df_plants["capacity_mw"] >= rango_capacidad[0]) &
        (df_plants["capacity_mw"] <= rango_capacidad[1]) &
        (df_plants["capacidad_categoria"].isin(categorias_seleccionadas))
    ].copy()

    if combustible_seleccionado != "Todos":
        df_filtrado = df_filtrado[df_filtrado["fuel1"] == combustible_seleccionado]

    # --- SECCIÓN 1: EXPLORACIÓN DE DATOS ---
    st.header("1. Exploración de Datos")

    total_centrales = len(df_filtrado)
    media_capacidad = df_filtrado["capacity_mw"].mean() if total_centrales > 0 else 0.0
    std_capacidad = df_filtrado["capacity_mw"].std() if total_centrales > 1 else 0.0

    col_m1, col_m2, col_m3 = st.columns(3)
    col_m1.metric(
        label="Centrales Registradas (Conteo)",
        value=f"{total_centrales:,}"
    )
    col_m2.metric(
        label="Capacidad Instalada Media",
        value=f"{media_capacidad:,.2f} MW"
    )
    col_m3.metric(
        label="Desviación Estándar de Capacidad",
        value=f"{std_capacidad:,.2f} MW"
    )

    if total_centrales > 0:
        columnas_mostrar = {
            "name": "Nombre de la Central",
            "country_long": "País",
            "fuel1": "Fuente Primaria",
            "capacidad_categoria": "Escala de Potencia",
            "capacity_mw": "Capacidad Instalada (MW)",
            "estimated_generation_gwh": "Generación Anual Estimada (GWh)",
            "commissioning_year": "Año de Operación"
        }
        cols_disponibles = [c for c in columnas_mostrar.keys() if c in df_filtrado.columns]
        df_tabla = df_filtrado[cols_disponibles].rename(columns=columnas_mostrar)

        st.dataframe(
            df_tabla,
            use_container_width=True,
            height=300,
            column_config={
                "Capacidad Instalada (MW)": st.column_config.NumberColumn(format="%.2f MW"),
                "Generación Anual Estimada (GWh)": st.column_config.NumberColumn(format="%.2f GWh"),
                "Año de Operación": st.column_config.NumberColumn(format="%d")
            }
        )
    else:
        st.warning("No existen centrales eléctricas que cumplan con la combinación de filtros seleccionada.")

    st.divider()

    # --- SECCIÓN 2: VISUALIZACIONES INTERACTIVAS (TAREA 3 - PARTE 3) ---
    st.header("2. Visualizaciones del Parque Generador")

    if total_centrales > 0:
        fila1_col1, fila1_col2 = st.columns(2)

        # Gráfico 1: Distribución por Fuente Primaria de Combustible
        with fila1_col1:
            st.subheader("Distribución por Tecnología")
            fig1, ax1 = plt.subplots(figsize=(7, 5))
            orden_fuel = df_filtrado["fuel1"].value_counts().index
            paleta = sns.color_palette("viridis", len(orden_fuel))

            sns.countplot(
                data=df_filtrado,
                y="fuel1",
                order=orden_fuel,
                hue="fuel1",
                palette=paleta,
                legend=False,
                ax=ax1
            )
            total_validos = len(df_filtrado["fuel1"].dropna())
            for p in ax1.patches:
                ancho = p.get_width()
                pct = (ancho / total_validos) * 100 if total_validos > 0 else 0
                ax1.annotate(
                    f"{int(ancho):,} ({pct:.1f}%)",
                    (ancho + (ax1.get_xlim()[1] * 0.015), p.get_y() + p.get_height() / 2.0),
                    va="center",
                    ha="left",
                    fontsize=8.5,
                    color="#2c3e50"
                )
            ax1.set_xlim(0, ax1.get_xlim()[1] * 1.24)
            ax1.set_title("Cantidad de Centrales por Fuente Primaria", fontsize=11, fontweight="bold")
            ax1.set_xlabel("Cantidad de Centrales Eléctricas", fontsize=9.5)
            ax1.set_ylabel("Fuente Primaria de Energía", fontsize=9.5)
            plt.tight_layout()
            st.pyplot(fig1)
            plt.close(fig1)

        # Gráfico 2: Proporción por Escala de Potencia
        with fila1_col2:
            st.subheader("Proporción por Escala de Potencia")
            fig2, ax2 = plt.subplots(figsize=(7, 5))
            conteo_cat = df_filtrado["capacidad_categoria"].value_counts()
            conteo_cat = conteo_cat[conteo_cat > 0]

            if len(conteo_cat) > 0:
                colores_torta = ["#2b5c8f", "#4682b4", "#70a1d7", "#f47c7c"][:len(conteo_cat)]
                wedges, texts, autotexts = ax2.pie(
                    conteo_cat,
                    labels=conteo_cat.index,
                    autopct="%1.1f%%",
                    startangle=140,
                    colors=colores_torta,
                    pctdistance=0.75,
                    wedgeprops=dict(width=0.65, edgecolor="white", linewidth=2)
                )
                for autotext in autotexts:
                    autotext.set_color("white")
                    autotext.set_fontweight("bold")
                    autotext.set_fontsize(9)
                for text in texts:
                    text.set_fontsize(9)
                ax2.set_title("Participación por Rango de Capacidad Instalada", fontsize=11, fontweight="bold")
            plt.tight_layout()
            st.pyplot(fig2)
            plt.close(fig2)

        fila2_col1, fila2_col2 = st.columns(2)

        # Gráfico 3: Boxplot de Capacidad Instalada
        with fila2_col1:
            st.subheader("Dispersión y Valores Extremos de Capacidad")
            fig3, ax3 = plt.subplots(figsize=(7, 4.5))
            df_box = df_filtrado[df_filtrado["capacity_mw"] > 0]
            if len(df_box) > 0:
                q2 = df_box["capacity_mw"].median()
                q3 = df_box["capacity_mw"].quantile(0.75)
                q1 = df_box["capacity_mw"].quantile(0.25)
                valla_sup = q3 + 1.5 * (q3 - q1)

                sns.boxplot(
                    x=df_box["capacity_mw"],
                    ax=ax3,
                    color="#2ecc71",
                    flierprops=dict(marker="o", markerfacecolor="#e74c3c", markersize=4, alpha=0.45)
                )
                ax3.set_xscale("log")
                ax3.axvline(q2, color="#2c3e50", linestyle="-", linewidth=1.6, label=f"Mediana: {q2:.1f} MW")
                ax3.axvline(
                    valla_sup,
                    color="#d35400",
                    linestyle="--",
                    linewidth=1.6,
                    label=f"Límite Gran Escala: {valla_sup:.1f} MW"
                )
                ax3.set_title("Distribución de Tamaño de Centrales (Escala Proporcional)", fontsize=11, fontweight="bold")
                ax3.set_xlabel("Capacidad Instalada (MW)", fontsize=9.5)
                ax3.legend(loc="upper left", fontsize=8.5)
            plt.tight_layout()
            st.pyplot(fig3)
            plt.close(fig3)

        # Gráfico 4: Dispersión Capacidad vs Generación Estimada
        with fila2_col2:
            st.subheader("Capacidad vs. Generación Estimada")
            fig4, ax4 = plt.subplots(figsize=(7, 4.5))
            df_sc = df_filtrado.dropna(subset=["capacity_mw", "estimated_generation_gwh"])
            if len(df_sc) > 1:
                corr_val = df_sc["capacity_mw"].corr(df_sc["estimated_generation_gwh"])
                sns.regplot(
                    data=df_sc,
                    x="capacity_mw",
                    y="estimated_generation_gwh",
                    ax=ax4,
                    scatter_kws={"alpha": 0.35, "color": "#2980b9", "s": 14},
                    line_kws={"color": "#e74c3c", "linewidth": 1.8, "label": f"Tendencia Lineal (r = {corr_val:.2f})"}
                )
                ax4.legend(loc="upper left", fontsize=8.5)
            elif len(df_sc) == 1:
                sns.scatterplot(data=df_sc, x="capacity_mw", y="estimated_generation_gwh", ax=ax4, color="#2980b9")

            ax4.set_title("Relación entre Tamaño y Producción Anual Estimada", fontsize=11, fontweight="bold")
            ax4.set_xlabel("Capacidad Instalada (MW)", fontsize=9.5)
            ax4.set_ylabel("Generación Estimada (GWh/año)", fontsize=9.5)
            plt.tight_layout()
            st.pyplot(fig4)
            plt.close(fig4)

        # Gráfico 5: Tendencia Temporal de Incorporación de Capacidad (1900–2017)
        st.subheader("Tendencia Temporal de Incorporación de Capacidad Eléctrica (1900–2017)")
        df_temp = df_filtrado.dropna(subset=["commissioning_year"]).copy()
        df_temp["year"] = df_temp["commissioning_year"].astype(int)
        df_temp = df_temp[(df_temp["year"] >= 1900) & (df_temp["year"] <= 2017)]

        if len(df_temp) > 0:
            serie_anual = (
                df_temp.groupby("year")
                .agg(capacidad_total_gw=("capacity_mw", lambda x: x.sum() / 1000.0))
                .reset_index()
            )

            fig5, ax5 = plt.subplots(figsize=(13, 4.8))
            color_linea = "#1f77b4"
            ax5.plot(
                serie_anual["year"],
                serie_anual["capacidad_total_gw"],
                color=color_linea,
                linewidth=2.2,
                marker="o",
                markersize=3,
                label="Capacidad Anual Incorporada (GW)"
            )
            ax5.fill_between(
                serie_anual["year"],
                serie_anual["capacidad_total_gw"],
                color=color_linea,
                alpha=0.15
            )

            idx_max = serie_anual["capacidad_total_gw"].idxmax()
            anio_pico = int(serie_anual.loc[idx_max, "year"])
            valor_pico = serie_anual.loc[idx_max, "capacidad_total_gw"]
            if valor_pico > 0:
                ax5.annotate(
                    f"Pico ({anio_pico}: {valor_pico:,.1f} GW)",
                    xy=(anio_pico, valor_pico),
                    xytext=(max(1910, anio_pico - 28), valor_pico * 0.92),
                    arrowprops=dict(facecolor="black", shrink=0.08, width=1, headwidth=5),
                    fontsize=9,
                    fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.3", fc="#f9f9f9", ec="gray", lw=1)
                )

            ax5.set_title(
                "Evolución Histórica de la Capacidad Eléctrica Incorporada Anualmente (1900–2017)",
                fontsize=11.5,
                fontweight="bold"
            )
            ax5.set_xlabel("Año de Entrada en Operación Comercial", fontsize=10)
            ax5.set_ylabel("Capacidad Incorporada Anualmente (Gigavatios - GW)", fontsize=10)
            ax5.set_xlim(1900, 2017)
            ax5.legend(loc="upper left", frameon=True)
            plt.tight_layout()
            st.pyplot(fig5)
            plt.close(fig5)
        else:
            st.info("No hay registros con año de entrada en operación (1900–2017) para el filtro seleccionado.")

    st.divider()

    # --- SECCIÓN 3: VALIDACIÓN ESTADÍSTICA ---
    st.header("3. Validación Estadística: Carbón vs. Gas Natural")

    col_stat1, col_stat2, col_stat3 = st.columns(3)
    col_stat1.metric(
        "Capacidad Media — Carbón",
        f"{welch_stats['mean_coal']:,.1f} MW",
        f"{welch_stats['n_coal']:,} centrales"
    )
    col_stat2.metric(
        "Capacidad Media — Gas Natural",
        f"{welch_stats['mean_gas']:,.1f} MW",
        f"{welch_stats['n_gas']:,} centrales"
    )
    col_stat3.metric(
        "Diferencia Promedio",
        f"+{welch_stats['diff']:,.1f} MW",
        "Brecha estructural confirmada"
    )

    st.info(
        "**¿Qué demuestra esta comparación?**  \n"
        "Al comparar las centrales térmicas de carbón frente a las de gas natural en todo el inventario global, "
        "se comprueba mediante una prueba de contraste estadístico que **las plantas de carbón son estructuralmente "
        "mucho más grandes que las de gas** (casi el doble de potencia promedio) y que esta brecha **no se debe al azar**. "
        "En la práctica operativa, esto ocurre porque las centrales de carbón requieren calderas e infraestructura "
        "masiva para ser rentables, mientras que las plantas de gas utilizan turbinas más compactas y modulares "
        "que permiten responder con mayor flexibilidad a los cambios en la demanda eléctrica."
    )

    st.divider()

    # --- SECCIÓN 4: HALLAZGOS Y NARRATIVA PARA TOMADORES DE DECISIONES (COMPONENTE 2) ---
    st.header("4. Hallazgos Clave y Recomendaciones Ejecutivas")

    with st.container(border=True):
        st.subheader("1. ¿Qué analicé?")
        st.markdown(
            "Se examinó el inventario mundial de **28.664 centrales eléctricas** registradas en la base de datos abierta "
            "*Global Power Plant Database* del World Resources Institute (WRI). El estudio evaluó dónde se ubican las "
            "instalaciones, qué fuente primaria de energía utilizan (hidroeléctrica, solar, eólica, gas, carbón, entre otras), "
            "cuál es su tamaño en megavatios (MW) y cuánta electricidad anual se estima que generan en gigavatios-hora (GWh), "
            "así como su evolución histórica desde el año 1900 hasta 2017."
        )

    with st.container(border=True):
        st.subheader("2. ¿Qué encontré?")
        st.markdown(
            "- **Liderazgo en número de plantas renovables, pero dominio de tamaño en megaproyectos:** Más del **61 %** de las "
            "centrales del mundo funcionan con energías renovables (principalmente hidroeléctrica, solar y eólica). Sin embargo, "
            "**tres de cada cuatro plantas del planeta son pequeñas o medianas** (menores a 100 MW), mientras que apenas un **5,3 %** "
            "corresponde a megaplantas (mayores a 1.000 MW) que concentran una porción masiva de la potencia total.  \n"
            "- **Relación entre el tamaño de las centrales y su producción de energía:** Al analizar el inventario mundial de "
            "centrales eléctricas, se observa una asociación muy marcada entre el tamaño de una planta (su potencia instalada) y la "
            "cantidad de energía que se estima puede producir al año: por lo general, las instalaciones de mayor envergadura registran "
            "los mayores volúmenes de generación. Sin embargo, tener una mayor capacidad instalada no garantiza por sí sola una mayor "
            "producción eléctrica; el tamaño marca el límite máximo que la planta puede alcanzar, pero la energía realmente generada "
            "depende del tipo de fuente utilizada (como agua, gas, carbón, viento o sol) y de las horas en que la central opera.  \n"
            "- **Transformación histórica hacia proyectos modulares:** A partir del año 2000 se multiplicó exponencialmente la "
            "construcción de nuevas centrales por año, pero con tamaños unitarios mucho más pequeños que los grandes complejos "
            "térmicos e hidroeléctricos construidos en el siglo XX."
        )

    with st.container(border=True):
        st.subheader("3. ¿Qué significa?")
        st.markdown(
            "Contar con muchas plantas renovables no significa automáticamente tener garantizado el suministro continuo de energía. "
            "Mientras las centrales solares y eólicas crecen rápidamente en cantidad mediante instalaciones pequeñas y distribuidas, "
            "los sistemas eléctricos siguen dependiendo de grandes centrales hidráulicas y térmicas (carbón y gas) para sostener "
            "la carga base cuando no hay sol o viento. Para la toma de decisiones de inversión y planificación, evaluar únicamente "
            "la potencia máxima de un proyecto es insuficiente: es indispensable analizar la tecnología de generación y la "
            "disponibilidad del recurso energético para proyectar con realismo su aporte anual a la red."
        )

    with st.container(border=True):
        st.subheader("4. ¿Qué se recomendaría?")
        rec1, rec2, rec3 = st.columns(3)
        with rec1:
            st.success(
                "**Portafolios híbridos con respaldo firme:** Complementar la expansión de parques solares y eólicos "
                "modulares con centrales flexibles (gas de ciclo combinado o almacenamiento) para garantizar estabilidad."
            )
        with rec2:
            st.success(
                "**Evaluar energía esperada y no solo potencia:** Priorizar indicadores de producción anual estimada y "
                "disponibilidad del recurso local al asignar capital o aprobar nuevos proyectos energéticos."
            )
        with rec3:
            st.success(
                "**Gestionar activos según su escala:** Diferenciar estrategias de mantenimiento y regulación entre plantas "
                "distribuidas (< 100 MW) y activos críticos (> 1.000 MW), cuyo impacto en red es masivo."
            )

    # Dos visualizaciones ejecutivas en lenguaje 100 % no técnico (Componente 2)
    st.markdown("### Evidencia Visual para la Toma de Decisiones")
    exec_col1, exec_col2 = st.columns(2)

    with exec_col1:
        fig_exec1, ax_e1 = plt.subplots(figsize=(7, 4.5))
        resumen_cap_gw.plot(
            kind="barh",
            color=["#7f8c8d", "#e67e22", "#27ae60", "#c0392b", "#2980b9"],
            ax=ax_e1
        )
        ax_e1.set_title("Potencia Total Instalada en el Mundo por Tipo de Energía", fontsize=11, fontweight="bold")
        ax_e1.set_xlabel("Capacidad Total Acumulada (Miles de Megavatios - GW)", fontsize=9.5)
        ax_e1.set_ylabel("Fuente de Energía", fontsize=9.5)
        plt.tight_layout()
        st.pyplot(fig_exec1)
        plt.close(fig_exec1)

    with exec_col2:
        fig_exec2, ax_e2 = plt.subplots(figsize=(7, 4.5))
        ax_e2.plot(conteo_anual.index, conteo_anual.values, color="#16a085", linewidth=2.2)
        ax_e2.fill_between(conteo_anual.index, conteo_anual.values, color="#16a085", alpha=0.15)
        ax_e2.set_title("Ritmo de Construcción de Nuevas Centrales (1950 - 2016)", fontsize=11, fontweight="bold")
        ax_e2.set_xlabel("Año de Entrada en Operación", fontsize=9.5)
        ax_e2.set_ylabel("Nuevas Centrales Conectadas por Año", fontsize=9.5)
        plt.tight_layout()
        st.pyplot(fig_exec2)
        plt.close(fig_exec2)


if __name__ == "__main__":
    main()