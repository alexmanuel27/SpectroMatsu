# Interfaces del C12880MA revisadas — 16 de diciembre de 2026

Se revisaron repositorios, esquema y código públicos para entender cómo adquieren la salida VIDEO. Esta investigación no cambia el ADC ni el firmware de SpectroMatsu.

## GroupGets / Pure Engineering

La placa probablemente recordada es [groupgets/c12880ma](https://github.com/groupgets/c12880ma). El repositorio incluye un [esquema](https://github.com/groupgets/c12880ma/blob/master/hardware/c12880ma_breakout_full.PDF) y un [ejemplo Arduino](https://github.com/groupgets/c12880ma/blob/master/arduino_c12880ma_example/arduino_c12880ma_example.ino). También se contrastó la [ficha con el esquema reproducido en su página 3](https://img.quarktwin.com/product/pdf/ac13bcb5f6dc310d916febc0102158cc.pdf).

El esquema contiene alimentación con regulador conmutado y regulador lineal, un buffer analógico MCP6001, buffers digitales MC74VHC125 y drivers CAT4004 para iluminación. No incorpora un ADC externo; expone BUFFERED_VIDEO al controlador. Es una arquitectura semejante en sus bloques a SpectroMatsu, aunque cambian los componentes concretos y SpectroMatsu integra más periféricos.

En el bucle de 288 canales del ejemplo Arduino, se ejecuta `analogRead(SPEC_VIDEO)` y después se generan los siguientes cambios de CLK. La conversión usa el ADC del microcontrolador; el tiempo de lectura se intercala entre pulsos. Por tanto, este ejemplo tampoco demuestra una adquisición continua sincronizada a 200 kHz. El sensor sigue entregando VIDEO analógico; no debe interpretarse la etiqueta comercial «SPI» como la presencia de un ADC SPI en esta placa.

El esquema heredado lleva el título C12666MA aunque está distribuido en el repositorio C12880MA: no copiar automáticamente sus textos o huellas para el sensor actual.

## Otras implementaciones

| Proyecto | Adquisición documentada | Qué aporta |
| --- | --- | --- |
| [uutzinger/C12880MA](https://github.com/uutzinger/C12880MA) | ADC del Teensy 3.x, disparado por TRG y DMA; el autor indica hasta aproximadamente 800 kS/s. | Ejemplo de sincronización de muestras con el sensor. El README excluye Teensy 4.x. |
| [Helmholtz-UFZ/MiniSpecHardware](https://github.com/Helmholtz-UFZ/MiniSpecHardware) | AD7671 externo de 16 bits y 1 MSPS, con NUCLEO-L476RG. | Ejemplo de captura rápida con ADC dedicado. [Artículo con detalles](https://pmc.ncbi.nlm.nih.gov/articles/PMC11479284/). |
| [rfdougherty/spectrometer](https://github.com/rfdougherty/spectrometer) | ADC interno del ESP32-S3 y divisor resistivo para VIDEO; lectura individual coordinada por software. El autor informa unos 10 ms de lectura. | Referencia cercana al ESP32-S3 del LilyGo. El firmware no prueba cumplimiento de todos los tiempos del fabricante; el divisor es necesario antes de una entrada analógica de 3,3 V. |

## Precedente directo con ADS1115

El artículo de Tunens y colaboradores, [Optical fiber-based open source low cost portable spectrometer system, HardwareX 18 (2024), e00530](https://pmc.ncbi.nlm.nih.gov/articles/PMC11046214/), utiliza C12880MA + ADS1115 + Raspberry Pi. Publica ejemplos de medidas y comparaciones espectrales. Su código está alojado en OSF, no en el repositorio de GroupGets.

Se leyó, sin ejecutar, la [biblioteca pública libC12880MA.py](https://osf.io/nctjm/) de su [componente OSF](https://osf.io/2hxau/). Configura el ADS1115 en `Mode.SINGLE`, a 860 SPS. En `read_spectrometer()` la secuencia es:

1. Poner CLK alto.
2. Obtener `self.chan.value` del ADS1115.
3. Poner CLK bajo.

`start()` repite esa función 288 veces. El reloj queda alto durante la lectura del ADC: se estira cada pulso para esperar la conversión. Existe una variable `adc_delay = 2e-3`, pero no se usa en esa función; no debe afirmarse que el código añade expresamente una espera fija de 2 ms por píxel.

Esto proporciona un precedente concreto para probar el ADS1115. No demuestra una captura del barrido normal dentro de la especificación de reloj de 200 kHz–5 MHz del [C12880MA](https://www.hamamatsu.com/content/dam/hamamatsu-photonics/sites/documents/99_SALES_LIBRARY/ssd/c12880ma_c16767ma_kacc1226e.pdf). A [860 SPS máximos](https://www.ti.com/product/ADS1115), las 288 conversiones requieren como mínimo unos 0,335 s, sin contar comunicaciones, integración ni otras demoras.

La cuestión de banco es si esa lectura con pulsos extendidos mantiene la asignación de píxeles, señal, oscuro y repetibilidad necesarios para nuestro uso. También hay que comprobar saturación y dependencia con el orden de lectura, la integración y el tiempo empleado por el ADC. No se debe trasladar sin más al C12880MA de Alex la calibración píxel-longitud de onda incluida en el código de los autores: es específica de su unidad.

Se mantiene la decisión de Alex de conservar el ADS1115 para validación experimental. No se ha sustituido ningún componente por esta investigación.
