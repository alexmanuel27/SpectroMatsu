# Para qué sirve SpectroMatsu

La PCB es la electrónica de un espectrofotómetro portátil pensado para estudiar muestras de agua mediante la luz que transmiten. Integra el Hamamatsu C12880MA y se conecta al módulo LilyGo T-Display-S3 Touch, a una batería y a un LED externo. La cubeta, el recorrido óptico y la carcasa completan el instrumento.

La medida prevista es: LED blanco → cubeta → Hamamatsu → buffer TLV9001 → ADC ADS1115 → ESP32-S3 → pantalla y descarga Wi-Fi.

Primero se toma una señal oscura y un blanco; después se mide la muestra. Para cada longitud de onda se calcula A = −log10[(I_muestra − I_oscura)/(I_blanco − I_oscura)]. Las señales deben tener una exposición comparable o normalizada. Esto permite obtener transmitancia y absorbancia; relacionarlas con concentraciones exige un método y una calibración adecuados.

| Bloque | Función |
| --- | --- |
| U2 C12880MA y zócalo | Descompone la luz recibida y entrega señales analógicas secuenciales de 288 píxeles. Rango nominal 340–850 nm; la resolución óptica es aproximadamente 12 nm típica y 15 nm máxima, no 1 nm. |
| U5 TLV9001 | Seguidor de tensión para aislar la salida VIDEO de la carga del ADC. No añade ganancia en la conexión actual. |
| U10 ADS1115 | Convierte la señal analógica a digital y la comunica por I²C. La lectura espectral continúa siendo experimental. |
| U1 TXS0108E y U13 TLV803EA46 | Adaptación entre lógica de 3,3 y 5 V; U13 habilita el traductor cuando la alimentación está presente. |
| U7 CAT4104 y D1 | Control de corriente y encendido del LED blanco externo; configuración inicial de unos 20 mA. D1 es el conector, no el LED montado en esta PCB. |
| U11 TPS61088, L2 y U9 LT3045 | Elevan la batería de unos 3,7 V a unos 5,5 V y regulan a 5 V con bajo ruido. L1 y condensadores filtran la rama V_SPEC del sensor, buffer y ADC. |
| U3 LilyGo ESP32-S3 Touch | Control de tiempos, pantalla táctil, cálculo y Wi-Fi. Este diseño conserva LilyGo y batería; la propuesta posterior XIAO/teléfono fue retirada. |
| U4 W25Q16JV | Memoria flash SPI externa prevista para almacenamiento persistente. No es una EEPROM. |
| U8 DS3231M y BT1 | Reloj/calendario y pila de respaldo para conservar fecha y hora. BT1 no es la batería principal. |
| U6 MCP9808 | Medición de temperatura de la zona de la PCB. No mide directamente el agua sin un montaje térmico adecuado. |
| Módulo AS7331 | Medición de tres bandas UV: UVA, UVB y UVC. No amplía el Hamamatsu a un espectro UV continuo. |

En esta versión solo se monta iluminación blanca. U12, D2, R5 y R13 son DNP; la rama de iluminación UV queda sin montar. El LED blanco no proporciona una fuente válida para medir absorbancia UVB/UVC, por lo que el módulo AS7331 no constituye una modalidad UV de absorbancia completa en esta configuración. El rango útil del sistema también depende del espectro del LED, las ópticas y la relación señal/ruido.

## Estado real del software

El programa actual es un prototipo de interfaz: muestra menús, gráficos y permite descarga CSV por Wi-Fi. Los espectros se generan con `random()`; las muestras se guardan en un array de RAM y usan una fecha fija. No hay adquisición implementada del C12880MA/ADS1115, ni uso de la flash externa o del RTC para esas muestras. Ver `firmware/SpectroMatsu/src/ui/ScreenManager.cpp`, especialmente `_takeAndSaveSample`, y `src/graphics/GraphDrawer.cpp`. El README describe algunas funciones previstas como si ya estuvieran implementadas.

El eje 200–900 nm del programa es una escala de demostración; no representa el rango real del C12880MA. Será necesario usar la calibración píxel-longitud de onda del sensor y medir oscuro, blanco y muestra.

## Punto pendiente principal

El ADS1115 entrega como máximo 860 conversiones por segundo. El C12880MA especifica un reloj de 200 kHz a 5 MHz y una salida VIDEO al ritmo del reloj. Por tanto, el barrido normal no puede capturarse directamente píxel a píxel con ese ADC. Alex decidió conservarlo para pruebas en banco. Una investigación posterior localizó un artículo HardwareX de 2024 y su código público que realizan lectura lenta con ADS1115, manteniendo CLK alto durante cada conversión. Ese precedente permite diseñar una prueba concreta, pero no demuestra cumplimiento del reloj mínimo del fabricante. Véase [REFERENCIAS_ADC.md](REFERENCIAS_ADC.md) para fuentes y análisis de la temporización.

Actualización del PCB del 16-12-2026: corregidas las cinco incidencias DRC y mejorado localmente el TPS61088/C25. Resultado nativo: 0 ERC/DRC/conexiones pendientes/diferencias esquema-PCB. El objetivo adicional del comprobador para la pista U9–C26 sigue sin cumplirse (3,34 mm frente a 3 mm); esa zona del LT3045 no se ha modificado por petición de limitar el alcance. Véanse REVISION.md y VALIDATION.json. Validación de banco pendiente.

Fuentes oficiales: [Hamamatsu C12880MA](https://www.hamamatsu.com/content/dam/hamamatsu-photonics/sites/documents/99_SALES_LIBRARY/ssd/c12880ma_c16767ma_kacc1226e.pdf), [TI ADS1115](https://www.ti.com/product/ADS1115), [ams OSRAM AS7331](https://ams-osram.com/products/sensor-solutions/ambient-light-color-spectral-proximity-sensors/ams-as7331-spectral-uv-sensor). Para componentes y conexiones, consultar el esquema actual y la BOM del proyecto.
