from loguru import logger
import time
import yaml
import pandas as pd
import numpy as np
from typing import List

def registro_tiempo(original_func):
    def wrapper(*args, **kwargs):
        start_time = time.time()
        result = original_func(*args, **kwargs)
        end_time = time.time()
        execution_time = end_time - start_time
        logger.info(
            f"Tiempo de ejecución de {original_func.__name__}: {execution_time} segundos"
        )
        return result

    return wrapper

def logger_basic_config():
    # Reconfigurar el logger para agregar una línea en blanco después de cada mensaje
    # Configurar el logger con formato de hora y minuto
    logger.remove()
    logger.add(
        sink=lambda msg: print(msg, end="\n"),
        format="<green>{time:HH:mm}</green> | <level>{level}</level> | {message}",
    )
    
def procesar_configuracion(nom_archivo_configuracion: str) -> dict:
    """Lee un archivo YAML de configuración para un proyecto.

    Args:
        nom_archivo_configuracion (str): Nombre del archivo YAML que contiene
            la configuración del proyecto.

    Returns:
        dict: Un diccionario con la información de configuración leída del archivo YAML.
    """
    try:
        with open(nom_archivo_configuracion, "r", encoding="utf-8") as archivo:
            configuracion_yaml = yaml.safe_load(archivo)
        logger.success("Proceso de obtención de configuración satisfactorio")
    except Exception as e:
        logger.critical(f"Proceso de lectura de configuración fallido {e}")
        raise e

    return configuracion_yaml


class ExcelReader:
    def __init__(self, path: str):
        self.path = path

    @registro_tiempo
    def lectura_insumos_excel(
        self,
        nom_insumo: str,
        skiprows: int = None,
    ) -> pd.DataFrame:
        """
        Lee archivos de Excel especificando hoja y columnas.
        """
        try:
            logger.info(f"Inicio lectura {nom_insumo}")
            base_leida = pd.read_excel(
                self.path + nom_insumo,
                skiprows=skiprows,
                dtype=str,
                engine="openpyxl",
            )
            logger.success(f"Lectura de {nom_insumo}") 
            return base_leida
        except Exception as e:
            logger.error(f"Proceso de lectura fallido: {e}")
            raise Exception(f"Error al leer el archivo: {e}")
    
    def lectura_simple_excel(self, nom_insumo: str, nom_hoja: str) -> pd.DataFrame:
        """
        Lee un archivo de Excel únicamente utilizando el nombre de su hoja sin parámetros adicionales.
        """
        try:
            logger.info(f"Inicio lectura simple de {nom_insumo}")
            base_leida = pd.read_excel(
                self.path + nom_insumo,
                sheet_name=nom_hoja,
                dtype=str,
            )
            logger.success(f"Lectura simple de {nom_insumo} realizada con éxito")
            return base_leida
        except Exception as e:
            logger.error(f"Proceso de lectura fallido: {e}")
            raise Exception(f"Error al leer el archivo: {e}")


def seleccionar_columnas_pd(
        df: pd.DataFrame, cols_elegidas: List[str]
    ) -> pd.DataFrame | None:
        """
        Filtra y retorna las columnas especificadas del DataFrame.

        Parámetros:
        dataframe (pd.DataFrame): DataFrame del cual se filtrarán las columnas.
        cols_elegidas (list): Lista de nombres de las columnas a incluir en el DataFrame filtrado.

        Retorna:
        pd.DataFrame: DataFrame con las columnas filtradas.
        """
        try:
            # Verificar si dataframe es un DataFrame de pandas
            if not isinstance(df, pd.DataFrame):
                raise TypeError(
                    "El argumento 'dataframe' debe ser un DataFrame de pandas."
                )

            # Filtrar las columnas especificadas
            df_filtrado = df[cols_elegidas]

            # Registrar el proceso
            logger.info(f"Columnas filtradas: {', '.join(cols_elegidas)}")

            return df_filtrado

        except KeyError as ke:
            error_message = f"Error: Columnas especificadas no encontradas en el DataFrame: {str(ke)}"
            return df
        except Exception as e:
            logger.critical(f"Error inesperado al filtrar columnas: {str(e)}")
            
def reemplazar_columnas_indeterminadas(dataframe):
    """
    Reemplaza las columnas cuyo nombre comienza con "Unnamed" con los valores de la primera fila del DataFrame.
    Esto se utiliza para limpiar encabezados indeterminados en el archivo fuente.

    Args:
        dataframe (pd.DataFrame): El DataFrame original con columnas "Unnamed".

    Returns:
        pd.DataFrame: DataFrame con columnas renombradas.
    """
    dataframe.columns = [str(col) for col in dataframe.columns]
    for col in dataframe.columns:
        if col.startswith("Unnamed"):
            dataframe.rename(columns={col: dataframe[col].iloc[0]}, inplace=True)
    return dataframe

def reemplazar_columna_en_funcion_de_otra(
        df: pd.DataFrame,
        nom_columna_a_reemplazar: str,
        nom_columna_de_referencia: str,
        mapeo: dict,
    ) -> pd.DataFrame:
        """
        Reemplaza los valores en una columna en función de los valores en otra columna en un DataFrame.

        Args:
            df (pandas.DataFrame): El DataFrame en el que se realizarán los reemplazos.
            columna_a_reemplazar (str): El nombre de la columna que se reemplazará.
            columna_de_referencia (str): El nombre de la columna que se utilizará como referencia para el reemplazo.
            mapeo (dict): Un diccionario que mapea los valores de la columna de referencia a los nuevos valores.

        Returns:
            pandas.DataFrame: El DataFrame actualizado con los valores reemplazados en la columna indicada.
        """
        try:
            #logger.info(
            #    f"Inicio de remplazamiento de datos en {nom_columna_a_reemplazar}"
            #)
            df.loc[:, nom_columna_a_reemplazar] = np.where(
                df[nom_columna_de_referencia].isin(mapeo.keys()),
                df[nom_columna_de_referencia].map(mapeo),
                df[nom_columna_a_reemplazar],
            )
            logger.success(
                f"Proceso de remplazamiento en {nom_columna_a_reemplazar} exitoso"
            )
        except Exception as e:
            logger.critical(
                f"Proceso de remplazamiento de datos en {nom_columna_a_reemplazar} fallido."
            )
            raise e

        return df

def eliminar_primera_fila(dataframe):
    """
    Elimina la primera fila del DataFrame después de limpiar los encabezados.
    Esto se utiliza para eliminar filas innecesarias tras renombrar columnas.

    Args:
        dataframe (pd.DataFrame): El DataFrame original con la fila a eliminar.

    Returns:
        pd.DataFrame: DataFrame sin la primera fila.
    """
    return dataframe[1:].reset_index(drop=True)


def consolidar_columnas_numericas(dataframe):
    """
    Consolida columnas numéricas que comparten el mismo prefijo antes del punto.
    Suma los valores de dichas columnas en una sola columna con el nombre del prefijo.

    Args:
        dataframe (pd.DataFrame): El DataFrame original con columnas numéricas a consolidar.

    Returns:
        pd.DataFrame: DataFrame con las columnas consolidadas por prefijo.
    """
    numerical_cols = [
        col for col in dataframe.columns if col.replace(".", "").isdigit()
    ]
    consolidated_data = {}

    for col in numerical_cols:
        prefix = col.split(".")[0]
        if prefix not in consolidated_data:
            consolidated_data[prefix] = dataframe[col].astype(float)
        else:
            consolidated_data[prefix] += dataframe[col].astype(float)

    # Crear un nuevo DataFrame sin las columnas numéricas originales
    dataframe = dataframe.drop(columns=numerical_cols)
    for prefix, values in consolidated_data.items():
        dataframe[prefix] = values

    return dataframe


class DataTransformer:
    """
    Clase para transformar un DataFrame, siguiendo los principios SOLID al dividir responsabilidades.
    """

    # Constantes para valores por defecto
    DEFAULT_OFFICE_VALUE = "11"
    CUENTA_CONTABLE = "Cuenta contable"
    CANTIDAD = "cantidad"

    def __init__(self, dataframe):
        """
        Inicializa la clase con un DataFrame.

        Args:
            dataframe (pd.DataFrame): El DataFrame original a transformar.
        """
        self.dataframe = dataframe

    def melt_data(self, columnas_agrupacion, columnas_valores):
        """
        Convierte columnas específicas en filas usando la operación melt.

        Args:
            columnas_agrupacion (list): Columnas por las cuales agrupar los datos.
            columnas_valores (list): Columnas cuyos valores se distribuyen como filas.

        Returns:
            pd.DataFrame: DataFrame transformado con columnas derretidas en filas.
        """
        return self.dataframe.melt(
            id_vars=columnas_agrupacion,
            value_vars=columnas_valores,
            var_name=self.CUENTA_CONTABLE,
            value_name=self.CANTIDAD,
        )

    def fill_missing_offices(self, dataframe):
        """
        Rellena los valores faltantes en la columna "OFICINA VENTAS".

        Args:
            dataframe (pd.DataFrame): DataFrame a procesar.

        Returns:
            pd.DataFrame: DataFrame con valores faltantes rellenados.
        """
        if "OFICINA VENTAS" in dataframe.columns:
            dataframe["OFICINA VENTAS"] = dataframe["OFICINA VENTAS"].fillna(
                self.DEFAULT_OFFICE_VALUE
            )
        return dataframe

    def pivot_data(self, dataframe, columnas_agrupacion, columna_mes):
        """
        Realiza una operación de pivot para transformar los valores de "mes" en columnas.

        Args:
            dataframe (pd.DataFrame): DataFrame derretido con valores a pivotear.
            columnas_agrupacion (list): Columnas por las cuales agrupar los datos.
            columna_mes (str): Columna que contiene los valores únicos para pivotear.

        Returns:
            pd.DataFrame: DataFrame pivotado con valores únicos de "mes" como columnas.
        """
        return dataframe.pivot_table(
            index=columnas_agrupacion + [self.CUENTA_CONTABLE],
            columns=columna_mes,
            values=self.CANTIDAD,
            aggfunc="sum",
        ).reset_index()

    def transformar_datos(self, columnas_agrupacion, columna_mes, columnas_valores):
        """
        Orquesta las operaciones de transformación: melt, relleno y pivot.

        Args:
            columnas_agrupacion (list): Columnas por las cuales agrupar los datos.
            columna_mes (str): Columna que contiene los valores únicos para pivotear.
            columnas_valores (list): Columnas cuyos valores se distribuyen como filas.

        Returns:
            pd.DataFrame: DataFrame transformado completamente.
        """
        melted_data = self.melt_data(columnas_agrupacion, columnas_valores)
        filled_data = self.fill_missing_offices(melted_data)
        return self.pivot_data(filled_data, columnas_agrupacion[0:2], columna_mes)

def renombrar_columnas_con_diccionario(
        base: pd.DataFrame, cols_to_rename: dict
    ) -> pd.DataFrame:
        """Funcion que toma un diccionario con keys ( nombres actuales ) y values (nuevos nombres) para remplazar nombres de columnas en un dataframe.
        Args:
            base: dataframe al cual se le harán los remplazos
            cols_to_rename: diccionario con nombres antiguos y nuevos
        Result:
            base_renombrada: Base con las columnas renombradas.
        """
        base_renombrada = None

        try:
            base_renombrada = base.rename(columns=cols_to_rename, inplace=False)
            logger.success("Proceso de renombrar columnas satisfactorio: ")
        except Exception:
            logger.critical("Proceso de renombrar columnas fallido.")
            raise Exception

        return base_renombrada

def crear_diccionario_desde_dataframe(
        df: pd.DataFrame, col_clave: str, col_valor: str
    ) -> dict:
        """
        Crea un diccionario a partir de un DataFrame utilizando dos columnas especificadas.

        Args:
            df (pd.DataFrame): El DataFrame de entrada.
            col_clave (str): El nombre de la columna que se utilizará como clave en el diccionario.
            col_valor (str): El nombre de la columna que se utilizará como valor en el diccionario.

        Returns:
            dict: Un diccionario creado a partir de las columnas especificadas.
        """
        try:
            # Verificar si las columnas existen en el DataFrame
            if col_clave not in df.columns or col_valor not in df.columns:
                raise ValueError(
                    "Las columnas especificadas no existen en el DataFrame."
                )

            # Crear el diccionario a partir de las columnas especificadas
            resultado_dict = df.set_index(col_clave)[col_valor].to_dict()

            return resultado_dict

        except ValueError as ve:
            # Registrar un mensaje crítico si hay un error
            logger.critical(f"Error: {ve}")
            raise ve
        
def pd_left_merge(
        base_left: pd.DataFrame, base_right: pd.DataFrame, key: str
    ) -> pd.DataFrame:
        """Función que retorna el left join de dos dataframe de pandas.

        Args:
            base_left (pd.DataFrame): Dataframe que será la base del join.
            base_right (pd.DataFrame): Dataframe del cuál se extraerá la información    complementaria.
            key (str): Llave mediante la cual se va a realizar el merge o join.

        Returns:
            pd.DataFrame: Dataframe con el merge de las dos fuentes de datos.
        """

        # Validar que base_left y base_right sean DataFrames de pandas
        if not isinstance(base_left, (pd.DataFrame, pd.Series)):
            raise ValueError("El argumento base_left no es un DataFrame de pandas")
        if not isinstance(base_right, (pd.DataFrame, pd.Series)):
            raise ValueError("El argumento base_right no es un DataFrame de pandas")

        base = None

        try:
            base = pd.merge(left=base_left, right=base_right, how="left", on=key)
            logger.success("Proceso de merge satisfactorio")
        except pd.errors.MergeError as e:
            logger.critical(f"Proceso de merge fallido: {e}")
            raise e

        return base