# ⚡ ¿Cómo se produce la electricidad en el mundo? — Dashboard EDA

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://centrales-electricas-camilo.streamlit.app)

Dashboard interactivo en **Streamlit** que comunica, a una audiencia no técnica, los resultados del análisis exploratorio de datos (EDA) de la **Global Power Plant Database** del World Resources Institute.

🔗 **Dashboard publicado:** https://centrales-electricas-camilo.streamlit.app

---

## Descripción del proyecto

Este proyecto es la Tarea 4 (tarea final) del curso *Programación para el Análisis de Datos* de la UNAD. Transforma el EDA desarrollado en la Tarea 3 en un producto publicado en internet: **no es un análisis nuevo**, sino las mismas conclusiones presentadas de forma interactiva y en lenguaje sencillo para directivos o profesionales no especializados en datos.

Se usó la **Global Power Plant Database v1.1** (World Resources Institute, disponible en Kaggle), con **28.664 centrales eléctricas de 164 países**. Por cada planta se conoce su ubicación, su fuente de energía, su capacidad instalada (MW), su año de entrada en operación y su generación anual estimada (GWh). Se eligió porque permite entender un tema de alto impacto, la **transición energética**, y porque combina variables numéricas, categóricas, temporales y geográficas con problemas reales de calidad de datos.

El dashboard permite filtrar por tipo y fuente de energía, país, tamaño de la planta y año de entrada en operación. Muestra indicadores clave, una tabla filtrable y descargable, un mapa, gráficos de la Tarea 3 actualizables con los filtros, la validación estadística (prueba t de Welch) explicada en lenguaje claro y una narrativa de hallazgos y recomendaciones.

## Captura del dashboard

**Dashboard publicado en Streamlit Community Cloud:**

![Dashboard publicado](assets/captura_publicada.png)

![Pestaña de hallazgos](assets/captura_hallazgos.png)

![Pestaña de visualizaciones](assets/captura_visualizaciones.png)

## Hallazgos principales del EDA

1. **Más plantas renovables, pero más capacidad fósil:** el 66 % de las plantas son renovables, pero estas solo suman el 26 % de la capacidad instalada. Las fósiles suman el 66 %.
2. **Las plantas fósiles son unas 6 veces más grandes en promedio** que las renovables (429 frente a 73 MW). La diferencia es estadísticamente significativa (prueba t de Welch, p < 0,001).
3. **El tamaño no lo es todo:** a igual capacidad, las plantas nucleares y fósiles producen más energía al año que las solares y eólicas, que dependen del clima.
4. **Lo que se construye cambió:** cada año se agrega más capacidad, pero con plantas cada vez más pequeñas (la mediana bajó de ≈ 40–150 MW en 1960–1981 a ≈ 7–15 MW en 2012–2017), y la capacidad renovable nueva casi se triplicó entre 2000 y 2016.
5. **La calidad del dato importa:** se encontraron coordenadas imposibles, factores de planta mayores que 1 y una cobertura muy desigual entre países. Por ejemplo, Colombia tiene solo 21 plantas registradas.

## Estructura del repositorio

```
Tarea4_Dashboard/
├── app.py                           # Código principal del dashboard
├── hallazgos.md                     # Narrativa para audiencia no técnica (se muestra en el dashboard)
├── global_power_plant_database.csv  # Dataset (7,6 MB)
├── requirements.txt                 # Librerías necesarias
├── .streamlit/config.toml           # Tema visual
├── assets/                          # Capturas de pantalla
└── README.md
```

## Instalación y ejecución local

1. **Clonar el repositorio**
   ```bash
   git clone https://github.com/SuarezArango/Tarea4_Dashboard.git
   cd Tarea4_Dashboard
   ```
2. **(Opcional) Crear un entorno con Anaconda**
   ```bash
   conda create -n dashboard python=3.11 -y
   conda activate dashboard
   ```
3. **Instalar las dependencias**
   ```bash
   pip install -r requirements.txt
   ```
4. **Ejecutar el dashboard**
   ```bash
   streamlit run app.py
   ```
5. Abrir en el navegador: <http://localhost:8501>

> El dataset ya viene incluido. Si se quiere descargar de nuevo: [Kaggle – Global Power Plant Database](https://www.kaggle.com/datasets/eshaan90/global-power-plant-database). Debe guardarse como `global_power_plant_database.csv` en la carpeta del proyecto.

## Fuente de los datos

Byers, L., Friedrich, J., Hennig, R., Kressig, A., Li, X., McCormick, C., & Malaguzzi Valeri, L. (2018). *A global database of power plants* (v1.1.0) [Conjunto de datos]. World Resources Institute. https://www.wri.org/publication/global-power-plant-database

## Autor

**Camilo Suárez Arango**
Curso: Programación para el Análisis de Datos (203008069) · Grupo 203008069_2204
Escuela de Ciencias Básicas, Tecnología e Ingeniería (ECBTI) · Universidad Nacional Abierta y a Distancia – UNAD
Diciembre de 2026
