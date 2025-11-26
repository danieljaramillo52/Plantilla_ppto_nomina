import config_path_routes
import pandas as pd
from loguru import logger
import utils


@utils.registro_tiempo
def Run():

    # Procesar configuración
    config = utils.procesar_configuracion(nom_archivo_configuracion="config.yml")

    Lector_excel = utils.ExcelReader(path=config["path_insumos"])

    df_ppto = Lector_excel.lectura_insumos_excel(
        nom_insumo=config["base_ppto"]["nom_base"]
    )
    drivers = Lector_excel.lectura_simple_excel(
        nom_insumo=config["sabana_ppto"]["nom_base"],
        nom_hoja=config["sabana_ppto"]["nom_hoja"],
    )

    # Aplicar funciones
    df_cols_mod = utils.reemplazar_columnas_indeterminadas(df_ppto)
    df_cols_completas = utils.eliminar_primera_fila(df_cols_mod)
    df_transpuesto = utils.consolidar_columnas_numericas(df_cols_completas)

    # Tratar valores nulos cols conceptos
    df_transpuesto[config["base_ppto"]["cols_conceptos"]] = df_transpuesto[
        config["base_ppto"]["cols_conceptos"]
    ].fillna(0)

    # Creamos la instnacia para el proceso de transformar todos los datos.
    transformer = utils.DataTransformer(df_transpuesto)

    df_ppto_transform = transformer.transformar_datos(
        columnas_agrupacion=[*config["base_ppto"]["columnas_agrupacion"]],
        columnas_valores=config["base_ppto"]["cols_conceptos"],
        columna_mes=config["base_ppto"]["columna_mes"],
    )

    # Renombrar cols agrupación
    df_ppto_transform_renm = utils.renombrar_columnas_con_diccionario(
        base=df_ppto_transform,
        cols_to_rename=config["base_ppto"]["columnas_agrupacion"],
    )

    columnas_por_valor = config["base_ppto"]["columnas_por_valor"]
    for col, val in columnas_por_valor.items():
        df_ppto_transform_renm.loc[:, col] = val

    # Calculamos el acumulado
    cols_meses = [str(i) for i in range(1, 13, 1)]
    df_ppto_transform_renm["Acumulado"] = df_ppto_transform_renm[cols_meses].sum(axis=1)

    columnas_por_key = config["sabana_ppto"]["columnas_por_key"]
    for key, columns in columnas_por_key.items():
        df_ppto_transform_renm = utils.pd_left_merge(
            base_left=df_ppto_transform_renm,
            base_right=drivers[columns],
            key=key,
        )

    # Ajustar valores gerencia.
    dict_ceco_gerencia = utils.crear_diccionario_desde_dataframe(
        df=drivers, col_clave="Nro Ceco.1", col_valor="Gerencia"
    )
    df_ppto_transform_renm = utils.reemplazar_columna_en_funcion_de_otra(
        df=df_ppto_transform_renm,
        nom_columna_a_reemplazar="Gerencia",
        nom_columna_de_referencia="Nro Ceco",
        mapeo=dict_ceco_gerencia,
    )

    # Renombrar cols
    df_ppto_transform_def = utils.renombrar_columnas_con_diccionario(
        base=df_ppto_transform_renm,
        cols_to_rename=config["base_ppto"]["dict_cols_final"],
    )

    df_ppto_transform_def = utils.seleccionar_columnas_pd(
        df=df_ppto_transform_def,
        cols_elegidas=list(config["base_ppto"]["dict_cols_final"].values()),
    )

    df_ppto_transform_def.to_excel("Resultados/Ppto_transform.xlsx", index=False)

    print("Proceso finalizado")


if __name__ == "__main__":
    utils.logger_basic_config()
    Run()
