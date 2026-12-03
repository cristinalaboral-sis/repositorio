# 🌦️ Pipeline End-to-End de Predicción Climática en Argentina

**Data Science II: Machine Learning para la Ciencia de Datos — Coderhouse**

## Descripción del proyecto

Este proyecto implementa un pipeline de Ciencia de Datos para predecir la **temperatura máxima diaria del día siguiente (t+1)** en seis localidades de Argentina: CABA, Cariló, Córdoba, Mar del Plata, Mendoza y Pinamar.

Se utilizan datos históricos obtenidos mediante WeatherAPI, correspondientes al período comprendido entre el 1 de enero de 2025 y el 30 de noviembre de 2026.

El proyecto integra distintas etapas: obtención de datos mediante API, control de calidad, procesamiento, almacenamiento en SQLite, entrenamiento de un modelo de Machine Learning y evaluación de sus resultados.

## Arquitectura del pipeline

El desarrollo se organiza en las siguientes etapas:

1. **Ingesta:** conexión con WeatherAPI y descarga de datos históricos.
2. **Control de calidad:** revisión de registros, valores faltantes, duplicados e inconsistencias.
3. **Recuperación de datos:** detección y recuperación de fechas faltantes por localidad.
4. **Análisis de valores extremos:** identificación de posibles valores atípicos mediante el método IQR.
5. **Procesamiento:** transformación de datos utilizando Polars y DuckDB.
6. **Persistencia:** almacenamiento de los datos procesados en SQLite mediante SQLAlchemy.
7. **Machine Learning:** preparación de variables, creación de rezagos, entrenamiento de Random Forest y optimización mediante GridSearchCV.
8. **Evaluación:** comparación con un baseline de persistencia y análisis de resultados por localidad.

Los scripts principales están organizados en funciones para facilitar su reutilización, lectura y mantenimiento. También incorporan validaciones para detectar problemas en los archivos y datos utilizados.

## Stack tecnológico

- **Lenguaje:** Python.
- **Ingesta:** Requests, python-dotenv y WeatherAPI.
- **Procesamiento:** Polars y DuckDB.
- **Persistencia:** SQLAlchemy y SQLite.
- **Machine Learning:** Scikit-Learn, Pipeline, ColumnTransformer, TimeSeriesSplit y GridSearchCV.
- **Análisis de datos:** Pandas y NumPy.
- **Visualización:** Matplotlib, Seaborn y Jupyter Notebook.
- **Modelo:** Random Forest.
- **Serialización:** Joblib.

Las versiones de las dependencias utilizadas se encuentran especificadas en `requirements.txt`.

## Estructura del repositorio

```text
repositorio/
│
├── data/
│   ├── raw/
│   │   └── clima_historico_weatherapi.csv
│   │
│   └── processed/
│       ├── clima_procesado.csv
│       ├── clima_procesado.parquet
│       └── resumen_por_localidad.csv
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

**Archivos generados localmente:**

- `data/database/clima_argentina.db`: base de datos SQLite.
- `models/modelo_temp_max.joblib`: modelo entrenado.

Estos archivos se generan durante la ejecución del proyecto y están excluidos del seguimiento de Git mediante `.gitignore`. No es necesario subirlos al repositorio.

## Guía de instalación y reproducción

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

Crear un archivo `.env` a partir del archivo de ejemplo.

En Windows:

```powershell
copy .env.example .env
```

En Linux/macOS:

```bash
cp .env.example .env
```

Editar `.env` y colocar la clave de acceso:

```text
WEATHERAPI_KEY=tu_api_key_aqui
```

No compartir ni subir el archivo `.env` al repositorio.

## Ejecución del pipeline

Los scripts deben ejecutarse desde la carpeta principal del proyecto y respetando el orden de las etapas.

### Fase 1: Ingesta de datos

```bash
python src/01_conexion_weatherapi.py
python src/02_descarga_historico_weatherapi.py
python src/03_verificar_descarga.py
```

- `01_conexion_weatherapi.py`: verifica la conexión con WeatherAPI.
- `02_descarga_historico_weatherapi.py`: obtiene los datos históricos.
- `03_verificar_descarga.py`: permite revisar la descarga realizada.

### Fase 2: Recuperación y control de calidad

```bash
python src/04_recuperar_faltantes.py
python src/05_control_calidad.py
python src/06_analisis_valores_extremos.py
```

- `04_recuperar_faltantes.py`: detecta fechas faltantes por localidad y consulta la API únicamente cuando encuentra registros pendientes. Evita incorporar duplicados.
- `05_control_calidad.py`: revisa dimensiones, tipos de datos, valores faltantes, duplicados e inconsistencias.
- `06_analisis_valores_extremos.py`: identifica posibles valores extremos utilizando el método IQR y presenta un análisis por localidad.

El análisis de valores extremos es informativo: no elimina automáticamente los registros identificados.

### Fase 3: Procesamiento y persistencia

```bash
python src/07_procesamiento_polars_duckdb.py
python src/08_guardar_sqlite.py
python src/09_inspeccionar_sqlite.py
```

- `07_procesamiento_polars_duckdb.py`: procesa los datos y genera los archivos CSV, Parquet y el resumen por localidad.
- `08_guardar_sqlite.py`: almacena los datos procesados en la base SQLite y verifica la cantidad de registros.
- `09_inspeccionar_sqlite.py`: consulta la base de datos, verifica la tabla y muestra registros de ejemplo.

### Fase 4: Entrenamiento y evaluación

```bash
python src/train.py
python src/10_evaluacion_adicional.py
```

- `train.py`: prepara los datos, genera las variables predictoras, realiza la separación cronológica, optimiza y entrena el modelo Random Forest. Guarda el modelo y sus métricas.
- `10_evaluacion_adicional.py`: compara el modelo con un baseline de persistencia y presenta los resultados generales y por localidad.

### Análisis exploratorio visual

El notebook `notebooks/01_eda_visual.ipynb` complementa el pipeline mediante gráficos para explorar los datos climáticos.

Incluye distribuciones de temperaturas, comparaciones por localidad, evolución mensual, matriz de correlación y comparación entre valores reales y predichos.

Puede ejecutarse desde VS Code o Jupyter Notebook utilizando el entorno donde se instalaron las dependencias.

## Resultados y evaluación del modelo

Se comparó el modelo Random Forest optimizado con un baseline de persistencia, que utiliza la temperatura máxima del día actual para estimar la del día siguiente.

### Comparación general

| Modelo | R² | MAE (°C) | RMSE (°C) |
|---|---:|---:|---:|
| Random Forest Optimizado | 0.7449 | 2.3280 | 3.0331 |
| Baseline (Persistencia) | 0.6967 | 2.4969 | 3.3069 |

El modelo Random Forest obtuvo un mejor desempeño general, con una reducción aproximada del **6,76 % en el MAE** respecto del baseline.

### Desempeño por localidad

| Localidad | Registros de prueba | R² | MAE (°C) | RMSE (°C) | Mejora MAE |
|---|---:|---:|---:|---:|---:|
| CABA | 140 | 0.8081 | 1.8934 | 2.4111 | 8.63 % |
| Cariló | 140 | 0.6885 | 2.1502 | 2.7758 | 5.19 % |
| Córdoba | 140 | 0.5581 | 2.8002 | 3.6027 | 7.72 % |
| Mar del Plata | 140 | 0.6852 | 2.2650 | 2.9037 | 4.40 % |
| Mendoza | 140 | 0.6958 | 2.7093 | 3.5445 | 8.78 % |
| Pinamar | 140 | 0.6885 | 2.1501 | 2.7759 | 5.19 % |

### Conclusiones

- Random Forest superó al baseline en la evaluación general y en las seis localidades.
- CABA presentó el mejor desempeño, con un MAE de aproximadamente 1,89 °C.
- Córdoba presentó el menor R², lo que indica una mayor dificultad para explicar la variabilidad de las temperaturas máximas en esa localidad.
- La evaluación se realizó sobre 840 registros de prueba, distribuidos equitativamente entre las seis localidades.
- La separación cronológica permite evaluar el modelo utilizando registros posteriores a los empleados para el entrenamiento.

## Validación final del pipeline

Se realizaron ejecuciones de los scripts principales para comprobar el funcionamiento de las distintas etapas y verificar los archivos generados.

Los siguientes resultados corresponden a la ejecución realizada sobre el conjunto de datos del proyecto.

| Script | Validación realizada | Resultado observado |
|---|---|---|
| `04_recuperar_faltantes.py` | Detección de fechas faltantes | 4.194 registros existentes. No se detectaron fechas faltantes. |
| `05_control_calidad.py` | Calidad de los datos | Sin valores faltantes, duplicados ni inconsistencias detectadas. |
| `06_analisis_valores_extremos.py` | Análisis mediante IQR | Identificación de posibles valores extremos sin eliminarlos automáticamente. |
| `07_procesamiento_polars_duckdb.py` | Procesamiento | 4.194 registros procesados y archivos generados correctamente. |
| `08_guardar_sqlite.py` | Persistencia | 4.194 registros guardados y verificados en SQLite. |
| `09_inspeccionar_sqlite.py` | Inspección de la base | Tabla `clima_historico` encontrada y registros consultados correctamente. |
| `train.py` | Entrenamiento | 4.176 registros preparados y 840 registros utilizados para prueba. |
| `10_evaluacion_adicional.py` | Evaluación comparativa | Comparación entre Random Forest y baseline generada correctamente. |

### Resultados del entrenamiento

- Registros originales: 4.194.
- Registros utilizados para el modelo: 4.176.
- Registros descartados durante la preparación: 18.
- Registros de entrenamiento: 3.336.
- Registros de prueba: 840.
- Fecha de corte cronológica: 13/07/2026.
- R²: 0.7449.
- MAE: 2.3280 °C.
- RMSE: 3.0331 °C.

### Procedimiento para reproducir desde cero

Para reconstruir los archivos generados localmente:

1. Clonar el repositorio e instalar las dependencias.
2. Configurar las credenciales de WeatherAPI.
3. Ejecutar las etapas de ingesta y control de calidad.
4. Procesar los datos y generar nuevamente la base SQLite.
5. Entrenar el modelo para generar el archivo `.joblib`.
6. Ejecutar la evaluación adicional para generar los reportes comparativos.

La base de datos y el modelo se generan durante este procedimiento y no se incluyen en Git.

**Importante:** la recuperación de datos históricos depende de la disponibilidad del servicio y de los permisos del plan de WeatherAPI. Para reproducir el entrenamiento no es necesario volver a consultar la API si ya se cuenta con los archivos de datos requeridos.

## Archivos de resultados

Los reportes generados se guardan en `reports/`:

- `metricas_modelo.csv`: métricas del entrenamiento y evaluación.
- `comparacion_baseline.csv`: comparación general entre Random Forest y el baseline.
- `evaluacion_por_localidad.csv`: resultados desagregados por localidad.

El modelo entrenado se guarda localmente en `models/modelo_temp_max.joblib`.

## Consideraciones

Los datos utilizados provienen de WeatherAPI y corresponden a información histórica proporcionada por el servicio.

Los resultados dependen de las variables disponibles, el período analizado y las localidades seleccionadas.

El proyecto tiene fines educativos y de análisis de datos. Sus predicciones no deben interpretarse como pronósticos meteorológicos oficiales.

## Fuente de los datos

Los datos climáticos fueron obtenidos mediante la API de WeatherAPI, utilizando su servicio de consulta de datos históricos (History API).

- Fuente: https://www.weatherapi.com/
- Documentación: https://www.weatherapi.com/docs/
- Endpoint utilizado: `https://api.weatherapi.com/v1/history.json`
- Período consultado: 01/01/2025 al 30/11/2026.
- Cobertura geográfica: CABA, Cariló, Córdoba, Mar del Plata, Mendoza y Pinamar.
- Formato de almacenamiento original: CSV.

Se recopilaron variables como temperatura promedio, máxima y mínima, humedad, precipitaciones, viento, índice UV y probabilidad de lluvia.

La información corresponde a los registros históricos proporcionados por WeatherAPI y no debe interpretarse como una medición oficial de estaciones meteorológicas del Servicio Meteorológico Nacional.