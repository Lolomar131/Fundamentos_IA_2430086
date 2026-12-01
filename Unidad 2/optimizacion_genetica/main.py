"""python3 main.py para la GUI; --sin-gui para cálculo/exportación."""
import argparse
from motor import FUNCIONES, Parametros, AlgoritmoGenetico


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sin-gui",action="store_true")
    parser.add_argument("--funcion",choices=FUNCIONES,default="max_ackley")
    parser.add_argument("--variables",type=int,default=2)
    parser.add_argument("--inferior",type=float)
    parser.add_argument("--superior",type=float)
    parser.add_argument("--tolerancia",type=float,default=.0001)
    parser.add_argument("--poblacion",type=int,default=80)
    parser.add_argument("--generaciones",type=int,default=120)
    parser.add_argument("--cruce",type=float,default=.4)
    parser.add_argument("--mutacion",type=float,default=.001)
    parser.add_argument("--elitismo",type=float,default=.02)
    parser.add_argument("--semilla",type=int,default=42)
    parser.add_argument("--salida",default="resultados_geneticos")
    args = parser.parse_args()
    if not args.sin_gui:
        from interfaz import abrir
        abrir()
        return
    f = FUNCIONES[args.funcion]
    n = f.dimensiones or args.variables
    if n<1:
        parser.error("Se requiere al menos una variable.")
    intervalo = (f.intervalo[0] if args.inferior is None else args.inferior,
                 f.intervalo[1] if args.superior is None else args.superior)
    try:
        motor = AlgoritmoGenetico(f.calcular,Parametros(tuple(intervalo for _ in range(n)),args.tolerancia,
            args.poblacion,args.generaciones,args.cruce,args.mutacion,args.elitismo,args.semilla,f.modo),
            nombre=f.nombre,formula=f.formula)
        historial = motor.ejecutar()
        motor.exportar(args.salida)
    except (ValueError,OSError) as exc:
        parser.error(str(exc))
    ultima = historial[-1]
    mejor = next(i for i in ultima.individuos if i.id==ultima.mejor_id)
    print(f"{f.nombre}\nf(x) = {mejor.aptitud_bruta:.10g}\nx = {mejor.x}\nGeneración: {ultima.numero}\nExportado en: {args.salida}")


if __name__ == "__main__":
    main()
