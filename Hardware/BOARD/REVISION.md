# Revisión del diseño original — 15 de diciembre de 2026

Diseño: **Ing. Alex M. Rivera**.

PCB de **dos capas de cobre (F.Cu/B.Cu)**, con pistas por ambas caras y vías pasantes. Se conserva el contorno original, LilyGo, ADS1115, memoria, RTC y alimentación TPS61088 → LT3045. Esta revisión corrige el circuito existente. Alex ha decidido conservar el ADS1115 y validar su estrategia de lectura en banco. Solo se monta el LED blanco en esta versión.

## Estado actual — corrección local del TPS61088, 16 de diciembre de 2026

Alex autorizó resolver cinco DRC y mejorar el trazado del TPS61088 y C25 sin modificar el resto. **Resultado nativo KiCad 9.0.7: 0 ERC, 0 DRC, 0 conexiones pendientes y 0 diferencias esquema/PCB.** No se cambian las reglas, las exclusiones ni el esquema.

- C25 queda junto a VOUT: **U11.14–C25.1 = 1,18 mm**, con retorno a la cara inferior por una vía próxima.
- R19/C17/C18 forman una red COMP compacta a la derecha del regulador, separada del nodo SW. **U11.18–R19.1 = 3,10 mm**, frente a unos 7,27 mm de pista COMP antes. Se conservan valores y encapsulados.
- R4 y R7 pasan a B.Cu para liberar la zona COMP; el divisor toma la salida en la región de los condensadores de salida y la pista FB vuelve por B.Cu.
- C8 pasa a B.Cu junto al regulador. BOOT y FSW usan enlaces locales en la cara inferior para dejar libre el recorrido de potencia.
- L2–SW usa ahora un tramo de **0,8 mm**, con escapes de **0,35 mm** en los pines; VOUT llega a C11/C13 mediante un recorrido de **0,6 mm** tras el escape local. L2, C11, C13, C16 y U11 mantienen sus posiciones.
- Se añaden tres vías de masa en el pad expuesto de U11 y retornos locales de COMP/C25. MODE (pad 13) se conecta directamente a masa y usa unión sólida local; se elimina el alivio térmico incompleto.
- La derivación de batería junto a C14 se centra entre sus pads y se ajusta localmente a 0,20 mm. El escape SHIFT_EN junto a U13 pasa a 0,20 mm. Se resuelven las cuatro incidencias de separación sin reducir la regla de 0,20 mm.

Comprobación de alcance por UUID y contenido: **57 huellas completamente idénticas**, 58 posiciones conservadas; solo se recolocan C8, C25, R4, R7, R19, C17 y C18, todos del TPS61088. U11 conserva su posición y cambia únicamente la conexión local de masa del pad 13. Los segmentos modificados/eliminados/añadidos están dentro de la zona de la fuente, salvo el escape autorizado de U13. Se conservan todas las vías anteriores y se añaden 12 locales. Esquema, configuración del proyecto y contorno comprobados idénticos por contenido. Pistas nuevas sin bloqueo.

`check_design.py` supera ERC/DRC/paridad, redes críticas, huella, dos capas y los seis primeros recorridos. **El script completo sigue fallando únicamente en el recorrido previo U9 IN–C26: 3,34 mm frente a su objetivo de 3 mm.** No se modifica esa pista del LT3045 ni se relaja el comprobador, para respetar el alcance pedido. Es un criterio adicional de longitud, no una incidencia DRC. La estabilidad y el ruido reales de la fuente siguen pendientes de banco. Sin commit ni push.

## Revisión anterior del ruteo manual de Alex, 16 de diciembre de 2026

Revisión sin modificar el PCB ni el esquema. KiCad 9.0.7: **0 incidencias ERC, 0 conexiones pendientes, 0 diferencias esquema/PCB y 5 incidencias DRC**. Las pruebas de redes críticas, dos capas y huella del zócalo pasan; `check_design.py` completo **no pasa** por las incidencias DRC. La PCB sigue pendiente de revisión antes de fabricar.

| Incidencia | Ubicación | Separación actual / requerida |
| --- | --- | --- |
| Pista +3.7V próxima a BOOST_SS | C14 pad 1; pista en x72,33 y40,90 mm | 0,195 / 0,200 mm |
| Pista +5.5V próxima a GND | C25 pad 2; tramo en x81,10 y38,85 mm | 0,184 / 0,200 mm |
| Pista SHIFT_EN próxima a GND | U13 pad 1; tramo en x57,754 y19,45 mm | 0,1789 / 0,200 mm |
| Segundo tramo +5.5V próximo a GND | C25 pad 2; tramo en x80,32 y38,07 mm | 0,184 / 0,200 mm |
| Alivio térmico incompleto | U11 pad 13 MODE/GND | Un radio de cobre de dos exigidos |

Revisión de trazado de potencia: COMP suma aproximadamente **7,27 mm** de pista F.Cu, frente a los 2,95 mm del estado anterior. C25 está ahora a unos **5 mm** de los pines de salida de U11; revisar su retorno y acercarlo al circuito integrado para desacoplo de alta frecuencia. El recorrido U9 IN–C26 es de **3,34 mm**, frente al objetivo previo de 3 mm. Estas observaciones no prueban inestabilidad; la estabilidad, transitorios y ruido requieren validación en banco. No se han reducido las reglas de separación ni corregido automáticamente los trazados.

El comprobador de recorridos usa centros de pads y uniones exactas entre extremos; algunas rutas nuevas contactan dentro del pad o en el interior de otra pista y no son reconocidas por ese algoritmo. No interpretar su aviso de ruta directa ausente como una conexión abierta: el DRC nativo confirma cero conexiones pendientes.

El propósito del equipo y el estado real del firmware quedan explicados en [FUNCIONAMIENTO.md](FUNCIONAMIENTO.md).

## Retirada previa del ruteo bloqueado, 16 de diciembre de 2026

A petición de Alex se eliminan **67 segmentos de pista y 15 vías bloqueadas**. Alex continuará el ruteo manualmente. Se verifican sin cambios las 65 huellas, los 406 segmentos y las 23 vías sin bloqueo, y la configuración del proyecto. Se recalculan los planos de cobre. El esquema se conserva.

La PCB queda **con ruteo pendiente**: KiCad informa 24 conexiones abiertas y cuatro incidencias DRC (tres extremos de pista sin conectar y un alivio térmico incompleto). No se vuelven a trazar las conexiones retiradas. Las verificaciones satisfactorias de los apartados posteriores corresponden al estado anterior a esta retirada; no describen el archivo actual. `VALIDATION.json` registra el estado actual y conserva la validación previa como historial. Recargar desde disco antes de continuar en KiCad.

## Zócalo del Hamamatsu

La referencia del modelo original corresponde al **Mill-Max 110-xx-316-41-105000**, zócalo SMT de 16 posiciones, dos filas de ocho contactos a paso 2,54 mm y separación entre contactos de 7,62 mm. El sensor ocupa diez contactos distribuidos sobre siete columnas; las posiciones sobrantes no se conectan.

La huella activa es ahora `SpectroMatsu:C12880MA_MillMax16_SMD`. Su numeración corresponde al sensor montado por arriba. Se corrigieron los pares espejados 1↔10, 2↔9, 3↔8, 4↔7 y 5↔6. El pin 8 queda sin conexión eléctrica. El pin 5 y la carcasa quedan a masa. El pin 1 se señala en serigrafía.

El plano del zócalo especifica lands de 0,138 × 0,061 pulgadas: **3,5056 × 1,5494 mm**. El land se extiende 0,018 pulgadas hacia dentro y 0,120 hacia fuera respecto al contacto, por lo que su centro se desplaza 0,051 pulgadas hacia fuera. Los centros de las filas de lands quedan separados **10,2108 mm**, aunque los contactos donde entra el sensor están a **7,62 mm**. No deben confundirse esas dos cotas. Antes de fabricar, comprobar el zócalo real sobre una impresión a escala 1:1.

Fuentes: [Hamamatsu, página 6](https://www.hamamatsu.com/content/dam/hamamatsu-photonics/sites/documents/99_SALES_LIBRARY/ssd/c12880ma_c16767ma_kacc1226e.pdf), [Mill-Max, catálogo página 104, serie 110…105](https://www.mill-max.com/sites/default/files/external/catalog/2018-12/088-145.pdf#page=17).

## Cambios eléctricos

| Bloque | Corrección |
| --- | --- |
| U5 TLV9001 | VIDEO al pin 1, entrada no inversora; salida 4 realimentada al pin 3. |
| U10 ADS1115 | VDD y su desacoplo pasan a V_SPEC, aproximadamente 5 V, igual que el buffer. Se conservan I²C de 5 V y dirección 0x48. |
| U1 TXS0108E | OE mediante SHIFT_EN desde U13, supervisor TLV803EA46DBZR. R17 de 10 kΩ lo eleva a 3,3 V cuando el supervisor libera su salida. No se ocupa GPIO21. |
| U2 C12880MA | GAIN se renombra TRG, salida del sensor; tipos de pin y huella corregidos. |
| U7 CAT4104 | VIN a 5 V, GND directo, EN/PWM al GPIO1; RSET mediante 6,34 kΩ a masa. Un canal, unos 20 mA. |
| U12 y LED UV | U12, D2, R5 y R13 se marcan DNP para la versión de LED blanco. |
| U11 TPS61088 | L2 entre entrada de batería y SW; bootstrap C8 entre BOOT y SW; SS con C14; COMP con R19/C17/C18; C9 de 4,7 µF en VCC. |
| Ajuste del elevador | R7=200 kΩ y R4=56,2 kΩ: unos 5,49 V nominales en PWM. Se añaden capacidad de entrada y dos condensadores de salida. |
| U9 LT3045 | SET con 49,9 kΩ y 4,7 µF; OUTS unido a la salida; PGFB a IN. C2 y C12 de 22 µF nominales cada uno en salida. |
| Inductores | L2 pasa a Coilcraft XAL5030-472MEC, de potencia. L1 conserva la referencia comprada, pero se identifica correctamente como **100 nH**, no 100 µH. |

La lista CSV corresponde a los designadores actuales; incluye encapsulados, referencias verificadas y componentes DNP. Los pasivos sin MP se especifican por valor, tolerancia y encapsulado. Hay componentes adicionales y otros valores respecto a la compra antigua. El XHP35.2 de la lista antigua no se monta. El LED blanco externo es **Nichia NF2W757G-F1 Optisolis, 5000 K**, en una placa portadora separada, y se conecta por D1 (pad 1=cátodo, pad 2=ánodo). Esta versión lo alimenta inicialmente a unos 20 mA. [Datos de Nichia](https://led-ld.nichia.co.jp/en/product/led_product_data.html?kbn=0&type=NF2W757G-F1+%28Optisolis%29).

**D1 en la BOM identifica el conector de la placa**, JST S2B-EH(LF)(SN), no el LED externo. Los conectores originales son huellas JST EH de **2,50 mm**, aunque sus antiguos valores decían 2 mm. Se corrige esa descripción sin mover sus pads: comprobar el paso de los conectores comprados antes de montarlos.

## Fuente y lectura: límites de la comprobación

La compensación propuesta del TPS61088 usa R19=4,99 kΩ, C17=47 nF y C18=330 pF. Se conserva para la prueba del prototipo. C11, C13 y C26 suman ahora 66 µF nominales en la red de salida del elevador, además del desacoplo de alta frecuencia. **El cálculo preliminar anterior no valida esta configuración ni sus parásitos reales.** Comprobar capacidad efectiva, arranque y respuesta a escalón con la carga prevista; no se afirma un margen de fase medido. [Modelo y requisitos de trazado de TI](https://www.ti.com/lit/ds/symlink/tps61088.pdf).

C26 se especifica como 22 µF/25 V X7R en 1210, con la misma referencia Murata utilizada para los otros condensadores grandes. Debe conservar al menos 4,7 µF efectivos a 5,5 V. El LT3045 requiere ese mínimo en la entrada; una pieza de 1 µF no sería adecuada como único desacoplo local. C2+C12 deben conservar al menos 10 µF efectivos en salida. [LT3045, páginas 13 y 18](https://www.analog.com/media/en/technical-documentation/data-sheets/LT3045.pdf).

No se garantiza un consumo de 85 mA en esta arquitectura con LilyGo y pantalla. Ese presupuesto pertenecía a la propuesta XIAO retirada. Medir el consumo de esta placa y su arranque con su alimentación original.

El ADS1115 sigue limitado a 860 muestras/s. El reloj mínimo especificado del C12880MA es 200 kHz. No se afirma que un barrido continuo pueda adquirirse con este ADC ni que pausar el reloj cumpla las especificaciones. Alex ha elegido conservarlo para validar una estrategia experimental en banco; hasta entonces, la lectura espectral permanece sin demostrar. El firmware existente no implementa esa validación.

El firmware reserva **GPIO21 para BOARD_TOUCH_RST** y GPIO16 para BOARD_TOUCH_IRQ. U13 permite respetar esas funciones: monitoriza 5 V con umbral de 4,63 V y libera OE tras unos 200 ms. Es una salida de drenador abierto elevada a 3,3 V, por lo que no aplica 5 V al pin OE. C21 desacopla el supervisor. [Ficha y pinout DBZ estándar: 1=GND, 2=RESET, 3=VDD](https://www.ti.com/lit/ds/symlink/tlv803e.pdf).

Antes de insertar el sensor caro: probar la fuente con carga ficticia, comprobar 4,75–5,25 V en los dos contactos VS del zócalo, continuidad de masa y orientación física. Verificar que la alimentación no esté intercambiada con los contactos de señal. Después comprobar CLK/ST y la secuencia automática de SHIFT_EN. No excitar externamente VIDEO/TRG/EOS: son salidas del sensor. Los pull-ups internos del traductor pueden elevar TRG/EOS cuando el sensor está ausente; eso no demuestra un error de alimentación.

## Segunda revisión del trazado y desacoplo

Se recuperó la PCB corregida como archivo principal después de encontrar una versión antigua junto al esquema actualizado. La copia encontrada se conservó temporalmente antes de sustituirla por indicación de Alex.

- **TPS61088:** L2 y C16 se acercan y unen con cobre de 1 mm; el nodo SW usa una conexión corta de 0,8 mm y derivaciones cortas en los pines. La red COMP pasa al lado derecho de U11, sin atravesar SW por la otra cara. C8 y R9 quedan en B.Cu, próximos a SW/BOOT/FSW, con vías locales. C14 se acerca a SS, debajo del regulador. C24 desacopla VIN; C25 es el desacoplo de alta frecuencia en la salida. Los retornos de C25 y C11 se conectan directamente a PGND. C11/C13 y la alimentación de U9 tienen recorridos más anchos. R4/R7 quedan en la cara inferior, en una zona alejada de SW.
- **LT3045:** C26, de 22 µF/25 V, desacopla la entrada localmente. C12 se acerca a OUT; OUTS llega por una pista separada hasta el condensador. Se conservan C2 y C12, 44 µF nominales en total, y se une directamente el retorno de CSET con el de COUT. Su capacidad efectiva sigue pendiente de comprobación.
- **Buffer:** U5 se gira para acercar C19 a V+. La realimentación es corta y la señal hacia el ADC usa un recorrido dedicado. VIDEO permanece separado de la fuente conmutada.
- **Traductor:** C22 y C23 desacoplan VCCA y VCCB junto a U1, con vías de masa propias.
- **Otros bloques:** C20 pasa a 1 µF y se acerca al CAT4104. C4 se acerca al RTC; C27 y C28 añaden desacoplo local al MCP9808 y a la memoria.
- **Fabricación:** se mantienen dos capas y el contorno original. U2 se identifica como huella SMT; el sensor y el zócalo son dos piezas físicas distintas para la compra. Los condensadores adicionales también figuran en el esquema y la BOM.

## Comprobación previa a la retirada del ruteo bloqueado

- **KiCad 9.0.7: 0 incidencias ERC, 0 incidencias DRC, 0 conexiones pendientes, 0 diferencias entre esquema y PCB.** No se han añadido exclusiones de DRC para conseguir ese resultado.
- `python3 Hardware/BOARD/check_design.py`: PASS. Comprueba las redes críticas, los siete nuevos desacoplos, los pines del zócalo, las dos capas y las longitudes máximas de sus pistas locales.
- Planos de masa recalculados y unidos mediante vías; retornos locales añadidos al ADC, LED, reguladores y conectores.
- Potencia: preferencia de 0,5 mm para las redes de 5 V y 0,8 mm para la batería, con escapes cortos más estrechos en los circuitos integrados y 1 mm entre L2 y C16. Vías pasantes de 0,6/0,3 mm.
- PCB principal sincronizada, 65 referencias en esquema y BOM. PDF actualizado. `VALIDATION.json` identifica mediante SHA-256 los archivos comprobados. Sin cambios de firmware, commit ni push.

| Recorrido medido sobre las pistas | Antes | Ahora |
| --- | ---: | ---: |
| U11 COMP → R19 | 13,09 mm, dos vías | 2,95 mm, F.Cu |
| U5 V+ → C19 | 9,35 mm | 2,06 mm, F.Cu |
| U1 VCCA → C22 | sin condensador local | 2,46 mm, F.Cu |
| U1 VCCB → C23 | sin condensador local | 4,91 mm, F.Cu |
| U11 VIN → C24 | sin condensador local | 1,55 mm, F.Cu |
| U11 VOUT → C25 | sin condensador local de alta frecuencia | 1,23 mm, F.Cu |
| U9 IN → C26 | sin condensador local | 2,84 mm, F.Cu |

Se conserva el contorno original de **75,4 × 58,5 mm**, con dos capas de cobre. La geometría del zócalo se contrasta con los planos enlazados, pero sigue pendiente comprobar la pieza comprada y los módulos sobre una impresión 1:1. Los modelos 3D heredados sirven como referencia visual, no como prueba de encaje.

Las pruebas de fuente, ruido y adquisición con ADS1115 descritas arriba siguen pendientes de banco. El resultado CAD no certifica el funcionamiento del instrumento. Al abrir el proyecto en KiCad, recargar los archivos actualizados antes de guardar una ventana que conserve la versión anterior.

## Cierre previo del ruteo — 16 de diciembre de 2026 (histórico)

Se completa el archivo principal a partir de las posiciones y modificaciones actuales de Alex. Se cierran las ocho conexiones pendientes encontradas: unión L2–C16, continuidad de la salida del elevador y polarización de su divisor, enlace I²C de 3,3 V y retornos de masa. Se retiran dos pequeños restos de pista B.Cu que pertenecían al antiguo recorrido SDA, ya sustituido por el recorrido F.Cu.

Se elimina el cruce entre la alimentación de 5 V y C10 mediante un tramo B.Cu y dos vías de potencia de **0,8/0,4 mm**. Se corrigen las separaciones junto a U13 y al conector AS7331. El buffer y ADC reciben retornos de masa directos; las regiones aisladas se unen a la cara opuesta. El LT3045 conserva una pista independiente OUTS–C12 y una alimentación de entrada corta con escape de 0,25 mm y tramo de potencia de 0,5 mm.

**Resultado final: 0 incidencias ERC, 0 incidencias DRC, 0 conexiones pendientes y 0 diferencias entre esquema y PCB.** `check_design.py` pasa también las comprobaciones de dos capas, huella del zócalo, redes críticas y longitudes locales. Los hashes de `VALIDATION.json` corresponden al archivo completado el 16 de diciembre. Las pruebas físicas y de banco descritas arriba siguen pendientes. Sin commit ni push.
