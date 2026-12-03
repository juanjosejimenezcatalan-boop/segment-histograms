# Guion de demostración

## Presentación de un minuto

1. **Problema.** «En un flujo de imagen médica, sacar un histograma de una región lleva tiempo; repetirlo para varias, con la misma escala y un CSV reutilizable, lleva más».
2. **Caso real.** Abre **Segment Histograms → Load public chest CT**. Enseña un corte y las máscaras pulmonares publicadas. El módulo compara ambos segmentos con 48 intervalos en unidades Hounsfield.
3. **Comparación.** Alterna **Voxel count** y **Percent of segment**. El primer modo muestra el tamaño de los recuentos; el segundo compara la forma de las distribuciones sin confundirla con el tamaño de cada región.
4. **Salida.** Pulsa **Export CSV**, enseña las columnas y una fila. Los datos se han calculado sobre la imagen; no son valores escritos para la demo. No interpretes las diferencias como un diagnóstico.

Usa el caso sintético como respaldo para comprobar el cálculo a ojo: A tiene 4 y 4 vóxeles, B tiene 1 y 3. No depende de la red. Si quieres empezar la entrevista con **MR Head**, descárgala antes en **Sample Data** y prepara dos regiones con **Segment Editor**. Las regiones pintadas a mano sirven para enseñar el flujo; los rangos definidos por umbral producen histogramas separados en parte por construcción. El TAC, con máscaras publicadas, es el ejemplo reproducible de punta a punta.

Datos de muestra: [SlicerLungCTAnalyzer](https://github.com/Slicer/SlicerLungCTAnalyzer/releases/tag/SampleData). No usar datos de pacientes ni material privado en la grabación.
