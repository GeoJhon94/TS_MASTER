# 0. DESCARGAR IMÁGENES DE SENTINEL 2

# -- ARTÍCULO DE REFERENCIA --
# El script permite calcular cuatro índices de agua: NDWI, AWEI_sh, AWEI_nsh y SMBWI
# Los tres primeros índices son los más utilizados para cartografiar cuerpos de agua, el SMBWI es el más reciente (2025)
# NDWI
# Normalized Difference Water Index (NDWI) = (B3 - B8) / (B3 + B8)

# AWEI_nsh
# Automated Water Extraction Index (Non-Shadow) = 4(B3 - B11) - (0.25B8 + 2.75B12)

# AWEI_sh
# Automated Water Extraction Index (Shadow) = B2 + 2.5B3 - 1.5(B8 + B11) - 0.25B12

# SMBWI
# https://www.mdpi.com/2072-4292/16/15/2749
# El índice permite cartografiar automáticamente cuerpos de aguua en zonas complejas (entornos urbanos, entornos con sombras y entornos con cobertura nubosa y de nieve)
# Sentinel Multi-Band Water Index (SMBWI) = B2 + 2.5B3 - 2(B8 + B8A + B9) - B11 - B12

# https://dataspace.copernicus.eu/ enlace para descargar (previa inscripción)
# Fecha 2026-01-09
# Zona Zaragoza, España
# Seleccionar downsampling y upsampling bicubic (Importante de acuerdo al papper)
# Al descargar seleccionar 10m de resolución (ya que la resolución mínima de las bandas es de 10m)
# Introducir tanto el script .py como los archivos .tiff descargados en la misma carpeta

# Abrir QGIS
# Abrir consola de python
# Cargar el script.py
# Ejecutar el script.py

# 1. IMPORTAR LIBRERÍAS NECESARIAS

import os # Para manejar rutas en python
import inspect # para manejar rutas en qgis
from qgis.gui import * # Para manejar la interzaz de usuario de QGIS
from qgis.core import * # Para manejar procesos de QGIS
from qgis.utils import iface # Para interactuar con la interfaz de QGIS
from qgis.analysis import QgsRasterCalculator, QgsRasterCalculatorEntry # Para realizar algebra de mapas (calcular índices)
from qgis.PyQt.QtWidgets import QDialog, QVBoxLayout, QListWidget, QDialogButtonBox, QAbstractItemView # Para crear ventanas
import processing # Para usar algoritmos de procesamiento

# He utilizado vscode para editar el código
# Este código se puede ejecutar en la consola de Python de QGIS sin necesidad de editarlo

def index_selection():
    # Crear la ventana
    dialog = QDialog(iface.mainWindow())
    dialog.setWindowTitle("Selector de Índices de Agua a calcular")
    layout = QVBoxLayout()

    # Crear la lista con selección múltiple
    list = QListWidget()
    options = ["NDWI", "AWEI_nsh", "AWEI_sh", "SMBWI"]
    list.addItems(options)
    # Habilitar selección múltiple (usar Ctrl o Shift para elegir varios)
    list.setSelectionMode(QAbstractItemView.ExtendedSelection) 
    layout.addWidget(list)

    # Añadir botones
    button = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    button.accepted.connect(dialog.accept)
    button.rejected.connect(dialog.reject)
    layout.addWidget(button)

    dialog.setLayout(layout)

    # Mostrar diálogo y capturar resultado
    if dialog.exec_() == QDialog.Accepted:
        return [item.text() for item in list.selectedItems()]
    return []

# Llamar a la función
selections = index_selection()
print(f"Índices a calcular: {selections}")

# 2. CONOCER LA RUTA DE LOS ARCHIVOS

current_dir = inspect.getfile(inspect.currentframe()) # obtener la ruta del script
current_folder = os.path.dirname(os.path.abspath(current_dir)) # obtener la carpeta
print(f'Current folder: {current_folder}') # imprimir la dirección de la carpeta

tiff_files = [f for f in os.listdir(current_folder) if f.lower().endswith('.tiff')] # obtener una lista con las imágenes descargadas
tiff_files.sort() # ordenar la lista de archivos

file_path = {}
for file in tiff_files: # iterar sobre la lista de archivos
    parts = file.split('_') # dividir el nombre del archivo por el guion bajo
    band_name = parts[-2] # obtener el nombre de la banda
    file_path[band_name] = os.path.join(current_folder, file) # guardar la ruta del archivo en un diccionario con el nombre de la banda como clave

# 3. DEFINIR LA FUNCIÓN DEL ÍNDICE

def index_calculation():
    # Definimos el orden de las capas
    bands_order = ['B02', 'B03', 'B08', 'B8A', 'B09', 'B11', 'B12']
    
    # Lista para almacenar las capas
    entries = []

    for name in bands_order:
        layers = QgsProject.instance().mapLayersByName(name)
        if layers:
            lyr = layers[0]
            layer = QgsRasterCalculatorEntry()
            # Para referirnos a las bandas debemos añadir @1
            layer.ref = f"{lyr.name()}@1"
            layer.raster = lyr
            layer.bandNumber = 1
            entries.append(layer)
        else:
            # Si falta una banda, avisamos para evitar que el script falle
            iface.messageBar().pushMessage("Error", f"No se encontró la capa: {name}", level=Qgis.Critical)
            return
    
    # Generamos la expresión para el cálculo del Sentinel Multi-Band Water Index (SMBWI)
    # entires[0] --> B2 Blue
    # entires[1] --> B3 Green
    # entires[2] --> B8 Near Infrared (NIR) 1
    # entires[3] --> B8A Near Infrared (NIR) 2
    # entires[4] --> B9 Water vapour
    # entires[5] --> B11 SWIR 1
    # entires[6] --> B12 SWIR 2
    
    expression_ndwi = '( ' + entries[1].ref + ' - ' + entries[2].ref + ' ) / ' + \
                    '( ' + entries[1].ref + ' + ' + entries[2].ref + ' )'
    expression_awei_nsh = '( 4 * ( ' + entries[1].ref + ' - ' + entries[5].ref + ' ) )' + \
                        ' - ( ( 0.25 * ' + entries[2].ref + ' ) + ( 2.75 * ' + entries[6].ref + ' ) )'
    expression_awei_sh = '( ' + entries[0].ref + ' )' + \
                     ' + ( 2.5 * ' + entries[1].ref + ' )' + \
                     ' - ( 1.5 * ( ' + entries[2].ref + ' + ' + entries[5].ref + ' ) )' + \
                     ' - ( 0.25 * ' + entries[6].ref + ' )'
    expression_smbwi = '( ' + entries[0].ref + ' )' + \
                ' + ( 2.5 * ' + entries[1].ref + ' )' + \
                ' - ( 2 * ( ' + entries[2].ref + ' + ' + entries[3].ref + ' + ' + entries[4].ref + ' ) )' + \
                ' - ( ' + entries[5].ref + ' )' + \
                ' - ( ' + entries[6].ref + ' )'
    
    # Referencia espacial (usamos la primera banda como base)
    ref_layer = entries[0].raster
    canvas_extent = ref_layer.extent()
    width = ref_layer.width()
    height = ref_layer.height()
    
    # Bucle para procesar cada índice seleccionado
    for s in selections:
        if s == "NDWI":
            expression = expression_ndwi
        elif s == "AWEI_nsh":
            expression = expression_awei_nsh
        elif s == "AWEI_sh":
            expression = expression_awei_sh
        elif s == "SMBWI":
            expression = expression_smbwi
    
        # Mostramos la formula al usario para que vea si está bien
        iface.messageBar().pushMessage("Warning", expression, level = Qgis.Critical, duration=5)
        
        # Creamos el nombre del fichero de salida
        outputFile = f'{current_folder}/{s}.tif'

         # Realizar el cálculo del índice utilizando QgsRasterCalculator
        calc = QgsRasterCalculator(expression,
                                outputFile,
                                'GTiff',
                                canvas_extent,
                                width,
                                height,
                                entries)
        calc.processCalculation()
        
        # Creamos la capa raster con el fichero y el nombre
        rasterNdvi = QgsRasterLayer(outputFile, s)
        
        if not rasterNdvi.isValid():
            iface.messageBar().pushMessage("Error", "Can't load ndvi layer", level=Qgis.Critical, duration=5)
        else:
            # Asignamos la hoja de estilos correspondientes
            # para facilitar la visualización
            rasterNdvi.loadNamedStyle(f'{current_folder}/style_{s}.qml')
            rasterNdvi.triggerRepaint()
            
            # Añadir capas al proyecto y hacer zoom
            QgsProject.instance().addMapLayers([rasterNdvi])
            new_extent = rasterNdvi.extent()
            iface.mapCanvas().zoomToFeatureExtent(new_extent)
            
        calc.processCalculation()
        
        # 1. Reclasificar: 1 si > 0, 0 si <= 0
        # Usamos una expresión booleana: (capa > 0) * 1
        path_reclass = f'{current_folder}/{s}_mask.tif'
        exp_reclass = f'("{s}@1" > 0) * 1'
        
        # Usamos la calculadora de processing para generar la máscara binaria
        params_reclass = {
            'EXPRESSION': exp_reclass,
            'LAYERS': [outputFile],
            'OUTPUT': path_reclass
        }
        processing.run("qgis:rastercalculator", params_reclass)

        # 2. Vectorizar (Raster a Vector)
        # Solo queremos los polígonos donde el valor es 1 (Agua)
        path_vector = f'{current_folder}/{s}_vector.gpkg'
        params_vec = {
            'INPUT': path_reclass,
            'BAND': 1,
            'FIELD_NAME': 'water',
            'OUTPUT': path_vector
        }
        processing.run("gdal:polygonize", params_vec)

        # 3. Cargar el vector al Canvas y filtrar solo los "1"
        vector_layer = QgsVectorLayer(path_vector, f"Agua_{s}", "ogr")
        
        if vector_layer.isValid():
            # Aplicamos un filtro para que solo muestre donde water = 1
            vector_layer.setSubsetString("DN = 1")
            
            # Opcional: Cambiar color a azul para el vector
            symbol = QgsFillSymbol.createSimple({'color': '0,0,255,255', 'outline_color': 'black'})
            vector_layer.renderer().setSymbol(symbol)
            
            QgsProject.instance().addMapLayer(vector_layer)
        
        # --- FIN DE LA NUEVA LÓGICA ---

# 4. CARGAR LOS TIF DE CADA BANDA EN QGIS

for band, path in file_path.items():
    raster_layer = QgsRasterLayer(path, band)
    if not raster_layer.isValid():
        print(f"Capa {band} No valida")
        iface.messageBar().pushMessage("Error", f"Capa {band} no válida", level=Qgis.Critical, duration=5)
    else:
        QgsProject.instance().addMapLayers([raster_layer])
        new_extent = raster_layer.extent()
        iface.mapCanvas().zoomToFeatureExtent(new_extent)

# 5. CALCULAR LOS ÍNDICES SELECCIONADOS

QTimer.singleShot(5000, index_calculation)