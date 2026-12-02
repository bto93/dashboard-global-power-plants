# Infraestructura Mundial de Generación Eléctrica — Dashboard Interactivo

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://dashboard-global-power-plants-2xljs8xy2cuicpmxvj2urc.streamlit.app/)

## Descripción del Proyecto

Este proyecto tiene como propósito transformar el Análisis Exploratorio de Datos (EDA) desarrollado sobre el sector eléctrico global en una aplicación web interactiva orientada a audiencias no técnicas y tomadores de decisiones. A través de una interfaz visual intuitiva, el dashboard traduce hallazgos estadísticos complejos en indicadores claros sobre la capacidad instalada, la composición tecnológica y la producción energética estimada a nivel mundial.

Para el análisis se utilizó la **Global Power Plant Database**, compilada por el *World Resources Institute (WRI)* en colaboración con organizaciones internacionales de investigación energética, la cual reúne 28.664 centrales eléctricas georreferenciadas en todo el mundo. Se seleccionó este conjunto de datos por su relevancia estratégica para evaluar la transición hacia energías renovables (hidroeléctrica, solar y eólica) frente a tecnologías convencionales de origen fósil (carbón, gas natural y petróleo), permitiendo identificar disparidades de escala y patrones históricos de expansión energética entre 1900 y 2017.

La aplicación fue construida en Python con Streamlit e incorpora filtros dinámicos por fuente primaria de combustible, rango de potencia instalada (MW) y escala de central, actualizando en tiempo real métricas descriptivas, tablas exploratorias y cinco visualizaciones científicas. Adicionalmente, integra la validación estadística inferencial entre centrales térmicas de carbón y gas natural junto con una narrativa ejecutiva diseñada para respaldar decisiones de planificación e inversión sin requerir conocimientos especializados en estadística.

## Enlace al Dashboard Publicado

* **Dashboard interactivo en Streamlit Community Cloud:** [https://dashboard-global-power-plants-2xljs8xy2cuicpmxvj2urc.streamlit.app/](https://dashboard-global-power-plants-2xljs8xy2cuicpmxvj2urc.streamlit.app/)

## Captura de Pantalla del Dashboard

![Dashboard Energético Mundial en Funcionamiento](captura_dashboard.png)

## Hallazgos Principales del EDA

* **Predominio numérico de energías renovables frente al peso de las megaplantas:** Más del **61 %** de las centrales registradas operan con fuentes renovables (hidroeléctrica, solar y eólica); sin embargo, el **75,6 %** del inventario mundial corresponde a instalaciones pequeñas o medianas ($\le 100\text{ MW}$), mientras que apenas un **5,3 %** son megaplantas ($> 1.000\text{ MW}$) que concentran una porción masiva de la capacidad instalada total.
* **Fuerte asociación entre potencia instalada y generación anual estimada:** Se observa una correlación lineal positiva muy marcada ($r = 0{,}909$) entre la capacidad nominal de una central y su generación eléctrica estimada; no obstante, la potencia de placa define el límite máximo de diseño y la producción real depende del tipo de combustible y de la disponibilidad del recurso primario.
* **Brecha estructural confirmada entre centrales de carbón y gas natural:** La prueba *t* de Welch demuestra con significancia estadística ($p < 0{,}001$) que las centrales de carbón poseen una capacidad instalada promedio notablemente superior a las de gas natural, reflejando diferencias operativas entre complejos de carga base a gran escala y plantas modulares de despacho flexible.
* **Aceleración histórica hacia proyectos modulares:** A partir del año 2000 se multiplicó exponencialmente la cantidad de nuevas centrales conectadas cada año, pero con tamaños unitarios menores debido al despliegue global de parques solares fotovoltaicos y eólicos distribuidos.

## Instrucciones de Instalación y Ejecución Local

Para reproducir este proyecto en un entorno local, ejecute los siguientes pasos en su terminal:

1. **Clonar el repositorio público:**
   ```bash
   git clone [https://github.com/bto93/dashboard-global-power-plants.git](https://github.com/bto93/dashboard-global-power-plants.git)
   cd dashboard-global-power-plants
