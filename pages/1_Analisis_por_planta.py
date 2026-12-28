
import pandas as pd
import streamlit as st
import plotly.express as px

from modules.mrp_reader import cargar_mrp
from modules.github_storage import obtener_fecha_ultima_actualizacion


# =====================================================
# 1. CONFIGURACIÓN GENERAL
# =====================================================

CENTRO_PUNTA_TEATINOS = "E026"
RUTA_MRP = "data/MRP/Planificacion_MRP.xlsm"


# =====================================================
# 2. FECHA DE ÚLTIMA ACTUALIZACIÓN
# =====================================================

try:
    FECHA_ULTIMA_ACTUALIZACION = (
        obtener_fecha_ultima_actualizacion(RUTA_MRP)
    )
except Exception:
    FECHA_ULTIMA_ACTUALIZACION = "No disponible"


# =====================================================
# 3. DISEÑO GENERAL
# =====================================================

st.markdown("""
<style>

.stApp {
    background-color: #F4F7FB;
}

.main .block-container {
    max-width: 1600px;
    padding-top: 2rem;
    padding-bottom: 2rem;
}

div[data-testid="stMetric"] {
    background-color: white;
    border: 1px solid #E2E8F0;
    padding: 18px;
    border-radius: 12px;
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# 4. FUNCIONES AUXILIARES
# =====================================================

def normalizar_texto(serie):

    return (
        serie.fillna("")
        .astype(str)
        .str.strip()
        .str.upper()
    )


def convertir_numerico(df, columnas):

    df = df.copy()

    for columna in columnas:

        if columna in df.columns:

            df[columna] = pd.to_numeric(
                df[columna]
                .astype(str)
                .str.replace(",", ".", regex=False)
                .str.replace("%", "", regex=False)
                .str.replace(r"[^\d.\-]", "", regex=True),
                errors="coerce"
            )

    return df


def mostrar_tabla(df, columnas):

    disponibles = [
        columna
        for columna in columnas
        if columna in df.columns
    ]

    if df.empty:

        st.info(
            "No hay registros disponibles para mostrar."
        )

        return

    st.dataframe(
        df[disponibles],
        use_container_width=True,
        hide_index=True
    )


# =====================================================
# 5. TÍTULO DE LA PÁGINA
# =====================================================

st.title("Análisis por planta")

st.markdown(
    "Análisis de planificación, consumo y nivel de servicio "
    "de materias primas de Punta Teatinos."
)


# =====================================================
# 6. BOTÓN DE ACTUALIZACIÓN
# =====================================================

col_actualizar, col_estado = st.columns([1, 3])

with col_actualizar:

    if st.button(
        "🔄 Actualizar datos",
        use_container_width=True
    ):

        cargar_mrp.clear()
        st.cache_data.clear()
        st.rerun()


# =====================================================
# 7. CARGA DEL MRP DESDE GITHUB
# =====================================================

try:

    with st.spinner("Consultando información del MRP..."):

        datos_mrp, hojas_mrp = cargar_mrp()

except Exception as error:

    st.error(
        f"No fue posible cargar el MRP desde GitHub: {error}"
    )

    st.stop()


# =====================================================
# 8. VALIDACIÓN DE COLUMNAS
# =====================================================

COLUMNAS_NECESARIAS = [
    "Centro",
    "Material",
    "Descripción del material",
    "MMPP Activa",
    "NS",
    "NS Corregido",
    "Riesgo MMPP",
    "Consumo X̄",
    "Stock Actual",
    "Stock Óptimo",
    "Stock Seguridad",
    "Stock Máximo",
    "Cob. [Meses]",
    "Cobertura a [Días]"
]

faltantes = [
    columna
    for columna in COLUMNAS_NECESARIAS
    if columna not in datos_mrp.columns
]

if faltantes:

    st.error(
        "Faltan columnas necesarias en el MRP: "
        + ", ".join(faltantes)
    )

    st.stop()


# =====================================================
# 9. FILTRAR PUNTA TEATINOS (E026)
# =====================================================

datos_mrp = datos_mrp.copy()

datos_mrp["Centro"] = (
    datos_mrp["Centro"]
    .fillna("")
    .astype(str)
    .str.strip()
    .str.upper()
)

datos_punta_teatinos = datos_mrp[
    datos_mrp["Centro"] == CENTRO_PUNTA_TEATINOS
].copy()


if datos_punta_teatinos.empty:

    st.warning(
        "No se encontraron materias primas del centro E026 "
        "en el archivo MRP."
    )

    st.stop()


# =====================================================
# 10. FILTRAR MATERIAS PRIMAS ACTIVAS
# =====================================================

datos_punta_teatinos["MMPP Activa"] = (
    normalizar_texto(
        datos_punta_teatinos["MMPP Activa"]
    )
)

datos_activos = datos_punta_teatinos[
    datos_punta_teatinos["MMPP Activa"].isin(
        ["SI", "SÍ", "YES", "1", "TRUE", "X"]
    )
].copy()


if datos_activos.empty:

    st.warning(
        "Se encontraron registros E026, pero no se "
        "identificaron materias primas activas. "
        "Revisa la columna MMPP Activa."
    )

    st.write(
        "Valores encontrados:",
        datos_punta_teatinos["MMPP Activa"].value_counts()
    )

    st.stop()


# =====================================================
# 11. CONVERSIÓN DE COLUMNAS NUMÉRICAS
# =====================================================

COLUMNAS_NUMERICAS = [
    "Consumo X̄",
    "Stock Actual",
    "Stock Óptimo",
    "Stock Seguridad",
    "Stock Máximo",
    "Cob. [Meses]",
    "Cobertura a [Días]",
    "Sobrestock [%]",
    "Riesgo MMPP"
]

datos_activos = convertir_numerico(
    datos_activos,
    COLUMNAS_NUMERICAS
)

datos_activos["NS Corregido"] = (
    normalizar_texto(
        datos_activos["NS Corregido"]
    )
)

datos_activos["NS"] = (
    normalizar_texto(
        datos_activos["NS"]
    )
)


# =====================================================
# 12. ENCABEZADO PUNTA TEATINOS
# =====================================================

st.html("""
<div style="
    background: linear-gradient(
        110deg,
        #287DB8 0%,
        #1F5278 55%,
        #183D5A 100%
    );
    padding: 35px 32px;
    border-radius: 17px;
    margin-bottom: 15px;
    min-height: 190px;
    display: flex;
    flex-direction: column;
    justify-content: center;
    color: white;
">

    <div style="
        font-size: 13px;
        font-weight: 800;
        letter-spacing: 2px;
        color: #F0F5FA;
        margin-bottom: 22px;
    ">
        ANÁLISIS DE INVENTARIO Y NIVEL DE SERVICIO
    </div>

    <div style="
        color: white;
        font-size: 30px;
        font-weight: 800;
        margin-bottom: 22px;
    ">
        PUNTA TEATINOS
    </div>

    <div style="
        color: #F0F5FA;
        font-size: 15px;
    ">
        Centro SAP: E026
    </div>

</div>
""")


# =====================================================
# 13. FECHA DE ÚLTIMA ACTUALIZACIÓN
# =====================================================

st.markdown(
    f"""
    <div style="
        display: inline-block;
        background-color: #E5EFF8;
        color: #173F63;
        padding: 10px 16px;
        border-radius: 8px;
        font-size: 15px;
        font-weight: 600;
        margin-top: 2px;
        margin-bottom: 15px;
    ">
        📅 Última actualización: {FECHA_ULTIMA_ACTUALIZACION}
    </div>
    """,
    unsafe_allow_html=True
)


# =====================================================
# 14. DISTRIBUCIÓN DEL NIVEL DE SERVICIO
# =====================================================

st.divider()

col_grafico, col_resumen = st.columns(
    [1, 1],
    gap="medium"
)


# =====================================================
# 14.1 PREPARAR DATOS PARA LA FÓRMULA DE EXCEL
# =====================================================

# Fórmula original:
#
# (EB + 0.5 * SB) / (BB + EB + SB)
#
# Condiciones:
# Centro = E026
# MMPP Activa = Si
# NS Corregido = EB, SB o BB
# Riesgo MMPP como ponderador.


datos_ns = datos_punta_teatinos.copy()

datos_ns["Centro"] = (
    normalizar_texto(datos_ns["Centro"])
)

datos_ns["MMPP Activa"] = (
    normalizar_texto(datos_ns["MMPP Activa"])
)

datos_ns["NS Corregido"] = (
    normalizar_texto(datos_ns["NS Corregido"])
)

datos_ns["Riesgo MMPP"] = pd.to_numeric(
    datos_ns["Riesgo MMPP"],
    errors="coerce"
).fillna(0)


# Aplicar exactamente los filtros de Excel.

datos_ns = datos_ns[
    (datos_ns["Centro"] == "E026")
    &
    (datos_ns["MMPP Activa"] == "SI")
].copy()


# =====================================================
# 14.2 SUMAPRODUCTO EB
# =====================================================

riesgo_eb = datos_ns.loc[
    datos_ns["NS Corregido"] == "EB",
    "Riesgo MMPP"
].sum()


# =====================================================
# 14.3 SUMAPRODUCTO SB
# =====================================================

riesgo_sb = datos_ns.loc[
    datos_ns["NS Corregido"] == "SB",
    "Riesgo MMPP"
].sum()


# =====================================================
# 14.4 SUMAPRODUCTO BB
# =====================================================

riesgo_bb = datos_ns.loc[
    datos_ns["NS Corregido"] == "BB",
    "Riesgo MMPP"
].sum()


# =====================================================
# 14.5 NUMERADOR Y DENOMINADOR
# =====================================================

numerador = (
    riesgo_eb
    + 0.5 * riesgo_sb
)

riesgo_total_clasificado = (
    riesgo_bb
    + riesgo_eb
    + riesgo_sb
)


# =====================================================
# 14.6 NIVEL DE SERVICIO
# =====================================================

if riesgo_total_clasificado > 0:

    nivel_servicio = (
        numerador / riesgo_total_clasificado
    ) * 100

else:

    nivel_servicio = 0


# =====================================================
# 14.7 COBERTURA
# =====================================================

cobertura_dias = pd.to_numeric(
    datos_activos["Cobertura a [Días]"],
    errors="coerce"
)

alertas = int(
    (
        cobertura_dias.notna()
        & (cobertura_dias < 10)
    ).sum()
)


# =====================================================
# 15. GRÁFICO DE DONA PONDERADO POR RIESGO
# =====================================================

with col_grafico:

    st.subheader(
        "Distribución ponderada del nivel de servicio"
    )

    st.caption(
        "Distribución de Riesgo MMPP por clasificación "
        "según la ponderación del MRP."
    )

    grafico_df = pd.DataFrame({
        "Clasificación": ["EB", "SB", "BB"],
        "Riesgo ponderado": [
            riesgo_eb,
            riesgo_sb,
            riesgo_bb
        ]
    })

    grafico_df = grafico_df[
        grafico_df["Riesgo ponderado"] > 0
    ]

    if not grafico_df.empty:

        fig = px.pie(
            grafico_df,
            names="Clasificación",
            values="Riesgo ponderado",
            hole=0.48,
            color="Clasificación",
            color_discrete_map={
                "EB": "#16A34A",
                "SB": "#3B82F6",
                "BB": "#EF4444"
            }
        )

        fig.update_traces(
            textposition="inside",
            texttemplate="%{label}<br>%{percent:.1%}",
            textfont_size=12,
            marker=dict(
                line=dict(
                    color="white",
                    width=2
                )
            )
        )

        fig.update_layout(
            height=340,
            margin=dict(
                l=10,
                r=10,
                t=15,
                b=10
            ),
            legend=dict(
                orientation="v",
                yanchor="middle",
                y=0.5,
                xanchor="left",
                x=1
            ),
            showlegend=True
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
            config={"displayModeBar": False}
        )

    else:

        st.info(
            "No hay riesgos ponderados positivos en las "
            "clasificaciones BB, EB o SB."
        )


# =====================================================
# 16. RESUMEN DE INVENTARIO
# =====================================================

with col_resumen:

    st.subheader("Resumen de inventario")

    with st.container(border=True):

        st.metric(
            "Materias primas",
            f"{len(datos_activos):,}".replace(",", ".")
        )

    with st.container(border=True):

        st.metric(
            "Nivel de servicio",
            f"{nivel_servicio:.1f}%".replace(".", ",")
        )

        if riesgo_total_clasificado <= 0:

            st.warning(
                "No se pudo calcular el nivel de servicio "
                "porque la suma de Riesgo MMPP para EB, SB "
                "y BB es cero."
            )

    with st.container(border=True):

        st.metric(
            "Materias con cobertura menor a 10 días",
            alertas
        )


# =====================================================
# 17. CINCO MATERIAS PRIMAS CON MENOR STOCK
# =====================================================

st.divider()

st.subheader("Materias primas con menor stock")

st.caption(
    "Se muestran las cinco materias primas activas "
    "con menor cantidad disponible en stock actual."
)

menor_stock = datos_activos.dropna(
    subset=["Stock Actual"]
).copy()

menor_stock = menor_stock.sort_values(
    by="Stock Actual",
    ascending=True
).head(5)

mostrar_tabla(
    menor_stock,
    [
        "Material",
        "Descripción del material",
        "UM",
        "Stock Actual",
        "Stock Seguridad",
        "Stock Óptimo",
        "Cobertura a [Días]"
    ]
)


# =====================================================
# 18. CINCO MATERIAS PRIMAS CON MENOR CONSUMO
#     Y MAYOR COBERTURA
# =====================================================

st.divider()

st.subheader(
    "Materias primas con menor consumo y mayor cobertura"
)

st.caption(
    "Se priorizan las materias primas con menor consumo "
    "promedio y, en caso de empate, mayor cobertura."
)

menor_consumo = datos_activos.dropna(
    subset=[
        "Consumo X̄",
        "Cobertura a [Días]"
    ]
).copy()

menor_consumo = menor_consumo.sort_values(
    by=[
        "Consumo X̄",
        "Cobertura a [Días]"
    ],
    ascending=[
        True,
        False
    ]
).head(5)

mostrar_tabla(
    menor_consumo,
    [
        "Material",
        "Descripción del material",
        "UM",
        "Consumo X̄",
        "Stock Actual",
        "Cobertura a [Días]",
        "Cob. [Meses]"
    ]
)


# =====================================================
# 19. ALERTAS DE MATERIAS PRIMAS
#     CON MENOS DE 10 DÍAS DE COBERTURA
# =====================================================

st.divider()

st.subheader("Alertas de cobertura de inventario")

materias_criticas = datos_activos[
    datos_activos["Cobertura a [Días]"].notna()
    &
    (
        datos_activos["Cobertura a [Días]"] < 10
    )
].copy()

materias_criticas = materias_criticas.sort_values(
    by="Cobertura a [Días]",
    ascending=True
)

if not materias_criticas.empty:

    st.error(
        f"⚠️ ¡ATENCIÓN! Se identificaron "
        f"{len(materias_criticas)} materias primas "
        "con menos de 10 días de cobertura."
    )

    for _, fila in materias_criticas.iterrows():

        with st.container(border=True):

            st.markdown(
                f"### 🔴 Material {fila['Material']}"
            )

            st.write(
                fila["Descripción del material"]
            )

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Cobertura",
                f"{fila['Cobertura a [Días]']:.2f} días"
            )

            col2.metric(
                "Stock actual",
                (
                    f"{fila['Stock Actual']:,.2f}"
                    if pd.notna(fila["Stock Actual"])
                    else "Sin información"
                )
            )

            col3.metric(
                "Consumo promedio",
                (
                    f"{fila['Consumo X̄']:,.2f}"
                    if pd.notna(fila["Consumo X̄"])
                    else "Sin información"
                )
            )

            if (
                "Comentario" in fila.index
                and pd.notna(fila["Comentario"])
                and str(fila["Comentario"]).strip()
            ):

                st.caption(
                    f"Comentario: {fila['Comentario']}"
                )

else:

    st.success(
        "No se identificaron materias primas "
        "con menos de 10 días de cobertura."
    )


# =====================================================
# 20. BUSCADOR INDIVIDUAL DE MATERIAS PRIMAS
# =====================================================

st.divider()

st.subheader("Consulta individual de materias primas")

materiales_disponibles = sorted(
    datos_activos["Material"]
    .dropna()
    .astype(str)
    .unique()
    .tolist()
)

if materiales_disponibles:

    material_seleccionado = st.selectbox(
        "Selecciona una materia prima",
        options=materiales_disponibles,
        index=None,
        placeholder="Buscar por código de material..."
    )

    if material_seleccionado:

        detalle = datos_activos[
            datos_activos["Material"].astype(str)
            == material_seleccionado
        ]

        if not detalle.empty:

            fila = detalle.iloc[0]

            st.markdown(
                f"### {fila['Descripción del material']}"
            )

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Stock actual",
                (
                    f"{fila['Stock Actual']:,.2f}"
                    if pd.notna(fila["Stock Actual"])
                    else "Sin información"
                )
            )

            col2.metric(
                "Consumo promedio",
                (
                    f"{fila['Consumo X̄']:,.2f}"
                    if pd.notna(fila["Consumo X̄"])
                    else "Sin información"
                )
            )

            col3.metric(
                "Cobertura en días",
                (
                    f"{fila['Cobertura a [Días]']:.2f}"
                    if pd.notna(fila["Cobertura a [Días]"])
                    else "Sin información"
                )
            )

            mostrar_tabla(
                detalle,
                datos_activos.columns.tolist()
            )


# =====================================================
# 21. PIE DE PÁGINA
# =====================================================

st.divider()

st.markdown(
    """
    <div style="
        text-align:center;
        color:#8492A6;
        font-size:12px;
        padding:15px;
    ">
        ENAEX CHILE | PUNTA TEATINOS | CENTRO E026
        <br>
        Dashboard de gestión de materias primas
    </div>
    """,
    unsafe_allow_html=True
)
