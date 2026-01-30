def CuantiaBalanceada(C3, C4):
    
    # Calculando la parte condicional
    if (0.85 - (0.05 * (C4 - 280) / 70)) < 0.65:
        ajuste = 0.65
    else:
        if C4 <= 280:
            ajuste = 0.85
        else:
            ajuste = 0.85 - (0.05 * (C4 - 280) / 70)

    # Calculando el valor final
    resultado = ajuste * 0.85 * C4 * (6117 / (C3 + 6117)) / C3
    return resultado

# Ejemplo de uso

