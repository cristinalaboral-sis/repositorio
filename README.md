# 🌦️ Pipeline End-to-End de Predicción Climática en Argentina

**Data Science II: Machine Learning para la Ciencia de Datos — Coderhouse**

---

## Descripción del Proyecto

Este proyecto implementa un pipeline de Ciencia de Datos para predecir la **temperatura máxima diaria del día siguiente (t+1)** en seis localidades de Argentina: CABA, Cariló, Córdoba, Mar del Plata, Mendoza y Pinamar.

Se utilizan datos históricos de WeatherAPI correspondientes al período comprendido entre el 1 de enero de 2025 y el 30 de noviembre de 2026.

El proyecto integra las etapas de ingesta de datos mediante API, procesamiento, control de calidad, almacenamiento en una base de datos SQLite, entrenamiento de un modelo de Machine Learning y evaluación de sus resultados.

---

## Arquitectura del Pipeline

El proyecto está organizado en las siguientes etapas:

1. **Ingesta:** conexión con WeatherAPI y descarga de datos históricos.
2. **Control de calidad:** verificación de registros, recuperación de fechas faltantes y análisis de valores extremos.
3. **Procesamiento:** transformación de los datos utilizando Polars y DuckDB.
4. **Persistencia:** almacenamiento de los datos procesados en SQLite mediante SQLAlchemy.
5. **Machine Learning:** preparación de variables, creación de rezagos, entrenamiento de Random Forest y optimización mediante GridSearchCV.
6. **Evaluación:** comparación del modelo con un baseline de persistencia y análisis de resultados por localidad.

---

## Stack Tecnológico

- **Lenguaje:** Python 3.12+
- **Ingesta:** Requests, python-dotenv y WeatherAPI.
- **Procesamiento:** Polars y DuckDB.
- **Persistencia:** SQLAlchemy 2.0 y SQLite.
- **Machine Learning:** Scikit-Learn, Pipeline, ColumnTransformer, TimeSeriesSplit y GridSearchCV.
- **Serialización:** Joblib.
- **Análisis de datos:** Pandas, NumPy, Matplotlib y Seaborn.
- **Visualización:** Jupyter Notebook.

---

## Estructura del Repositorio

```text
├── data/
│   ├── raw/
│   │   └── clima_historico_weatherapi.csv
│   ├── processed/
│   │   ├── clima_procesado.parquet
│   │   ├── clima_procesado.csv
│   │   └── resumen_por_localidad.csv
│   └── database/
│       └── clima_argentina.db
│
├── models/
│   └── modelo_temp_max.joblib
│
├── notebooks/
│   └── 01_eda_visual.ipynb
│
├── reports/
│   ├── metricas_modelo.csv
│   ├── comparacion_baseline.csv
│   └── evaluacion_por_localidad.csv
│
├── src/
│   ├── 01_conexion_weatherapi.py
│   ├── 02_descarga_historico_weatherapi.py
│   ├── 03_verificar_descarga.py
│   ├── 04_recuperar_faltantes.py
│   ├── 05_control_calidad.py
│   ├── 06_analisis_valores_extremos.py
│   ├── 07_procesamiento_polars_duckdb.py
│   ├── 08_guardar_sqlite.py
│   ├── 09_inspeccionar_sqlite.py
│   ├── 10_evaluacion_adicional.py
│   └── train.py
│
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

## Guía de Instalación y Reproducción

### 1. Clonar el repositorio

```bash
git clone https://github.com/cristinalaboral-sis/repositorio.git
cd repositorio
```

### 2. Crear y activar un entorno virtual

```bash
python -m venv venv
```

En Windows:

```powershell
venv\Scripts\activate
```

En Linux/macOS:

```bash
source venv/bin/activate
```

### 3. Instalar las dependencias

```bash
python -m pip install -r requirements.txt
```

### 4. Configurar las credenciales de WeatherAPI

Crear un archivo `.env` en la carpeta principal del proyecto, tomando como referencia `.env.example`.

En Windows:

```powershell
copy .env.example .env
```

En Linux/macOS:

```bash
cp .env.example .env
```

Editar el archivo `.env` y colocar la clave de acceso:

```text
WEATHERAPI_KEY=tu_api_key_aqui
```

No compartir ni subir el archivo `.env` al repositorio.

---

## Ejecución del Pipeline

Los scripts deben ejecutarse en el siguiente orden.

### Fase 1: Ingesta y recuperación de datos

```bash
python src/01_conexion_weatherapi.py
python src/02_descarga_historico_weatherapi.py
python src/03_verificar_descarga.py
python src/04_recuperar_faltantes.py
```

El script `04_recuperar_faltantes.py` se ejecuta cuando la verificación detecta fechas faltantes.

### Fase 2: Control de calidad, procesamiento y persistencia

```bash
python src/05_control_calidad.py
python src/06_analisis_valores_extremos.py
python src/07_procesamiento_polars_duckdb.py
python src/08_guardar_sqlite.py
python src/09_inspeccionar_sqlite.py
```

### Fase 3: Machine Learning y evaluación

```bash
python src/train.py
python src/10_evaluacion_adicional.py
```

El entrenamiento genera el modelo y sus métricas. La evaluación adicional compara sus predicciones con un baseline de persistencia y analiza el desempeño por localidad.

### Análisis exploratorio visual

El notebook `notebooks/01_eda_visual.ipynb` complementa el pipeline mediante gráficos para explorar los datos climáticos y visualizar el desempeño del modelo.

Incluye:

- Distribución de temperaturas máximas.
- Comparación de temperaturas máximas por localidad.
- Evolución mensual de las temperaturas máximas.
- Matriz de correlación entre variables climáticas.
- Comparación de temperaturas reales y predichas por el modelo.

Para ejecutarlo, abrir el archivo desde VS Code o Jupyter Notebook y ejecutar sus celdas. Se debe seleccionar un entorno de Python que tenga instaladas las dependencias del proyecto.

---

## Resultados y Evaluación del Modelo

### Comparación global vs. baseline

Se comparó el modelo Random Forest optimizado con un método de referencia (baseline de persistencia), que utiliza la temperatura máxima del día actual para estimar la del día siguiente.

| Modelo | R² | MAE (°C) | RMSE (°C) |
| :--- | :---: | :---: | :---: |
| **Random Forest Optimizado** | **0.7449** | **2.33** | **3.03** |
| Baseline (Persistencia) | 0.6967 | 2.50 | 3.31 |

Random Forest obtuvo un mejor desempeño general, con una reducción aproximada del 6.76 % en el MAE respecto del baseline.

### Desempeño por localidad

| Localidad | Registros Test | R² | MAE (°C) | RMSE (°C) | Mejora MAE |
| :--- | :---: | :---: | :---: | :---: | :---: |
| CABA | 140 | 0.8081 | 1.89 | 2.41 | 8.63 % |
| Mendoza | 140 | 0.6958 | 2.71 | 3.54 | 8.78 % |
| Cariló | 140 | 0.6885 | 2.15 | 2.78 | 5.19 % |
| Pinamar | 140 | 0.6885 | 2.15 | 2.78 | 5.19 % |
| Mar del Plata | 140 | 0.6852 | 2.27 | 2.90 | 4.40 % |
| Córdoba | 140 | 0.5581 | 2.80 | 3.60 | 7.72 % |

### Conclusiones

- Random Forest superó al baseline en la evaluación general y en las seis localidades.
- CABA presentó el mejor desempeño, con un MAE de 1.89 °C.
- Córdoba presentó el menor R², lo que indica una mayor dificultad para explicar la variabilidad de las temperaturas máximas en esa localidad.
- La evaluación se realizó sobre 840 registros de prueba, distribuidos equitativamente entre las seis localidades.
- La comparación demuestra que el modelo aporta una mejora respecto de una predicción sencilla basada en la temperatura del día anterior.

Los resultados corresponden a una separación cronológica de entrenamiento y prueba, evitando utilizar información futura para entrenar el modelo.

---

## Archivos de resultados

Los reportes generados se guardan en la carpeta `reports/`:

- `metricas_modelo.csv`: métricas del entrenamiento y evaluación del modelo.
- `comparacion_baseline.csv`: comparación general entre Random Forest y el baseline.
- `evaluacion_por_localidad.csv`: resultados desagregados por localidad.

El modelo entrenado se guarda en `models/modelo_temp_max.joblib`.

---

## Consideraciones

Los datos utilizados provienen de WeatherAPI y corresponden a información histórica proporcionada por el servicio. Los resultados del modelo dependen de las variables disponibles, el período analizado y las localidades seleccionadas.

El proyecto tiene fines educativos y de análisis de datos. Sus predicciones no deben interpretarse como pronósticos meteorológicos oficiales.

---

## Fuente de los Datos

Los datos climáticos utilizados en este proyecto fueron obtenidos mediante la API de **WeatherAPI**, utilizando su servicio de consulta de datos históricos (*History API*).

- **Fuente:** [WeatherAPI](https://www.weatherapi.com/)
- **Documentación:** [WeatherAPI – History API](https://www.weatherapi.com/docs/#history)
- **Endpoint utilizado:** `https://api.weatherapi.com/v1/history.json`
- **Período consultado:** 01/01/2025 al 30/11/2026.
- **Cobertura geográfica:** CABA, Cariló, Córdoba, Mar del Plata, Mendoza y Pinamar.
- **Formato de almacenamiento original:** CSV.

Se recopilaron variables como temperatura promedio, máxima y mínima, humedad, precipitaciones, viento, índice UV y probabilidad de lluvia.

Los datos fueron consultados mediante solicitudes a la API y posteriormente procesados para su análisis y modelado. La información corresponde a los registros históricos proporcionados por WeatherAPI y no debe interpretarse como una medición oficial de estaciones meteorológicas del Servicio Meteorológico Nacional.
