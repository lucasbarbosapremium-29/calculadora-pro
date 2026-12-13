# calculadora-pro
Calculadora Pro 3.0 MultiTools - Sistema multifuncional com ferramentas matemáticas, científicas, financeiras e logísticas, desenvolvido em Python e Streamlit por Lucas Barbosa. Copiar descrição
# Calculadora Pro 4.0 | Edição de arquivo único | Lucas Barbosa
# Execute: python -m streamlit run calculadora_pro_4.py

"""Regras de negócio: cálculos, validação e formatação brasileira."""
import ast
import math
import operator
import re
from decimal import Decimal

def br(value, digits=2):
    """Formata um número sem alterar seu valor interno."""
    if not math.isfinite(float(value)):
        raise ValueError("Resultado fora do limite numérico.")
    return f"{value:,.{digits}f}".translate(str.maketrans(".,", ",."))

def money(value):
    return "R$ " + br(value)

def compact(value, significant=12):
    """Exibe até 12 algarismos significativos, inclusive números pequenos."""
    if not math.isfinite(float(value)):
        raise ValueError("Resultado fora do limite numérico.")
    raw = format(value, f".{significant}g")
    if "e" in raw.lower():
        a, e = raw.lower().split("e")
        if -12 <= int(e) <= 16:
            raw = format(Decimal(raw), "f")
        else:
            return compact(float(a), significant) + "e" + str(int(e))
    whole, _, frac = raw.partition(".")
    result = f"{int(whole):,}".replace(",", ".")
    if whole.startswith("-") and int(whole) == 0:
        result = "-0"
    return result + ("," + frac.rstrip("0") if frac.rstrip("0") else "")

def parse_br(raw):
    """Recebe o formato brasileiro produzido pela interface."""
    text = str(raw).strip().replace("−", "-")
    if not re.fullmatch(r"[+-]?(?:\d+|\d{1,3}(?:\.\d{3})+)(?:,\d+)?", text):
        raise ValueError("Informe um número válido, por exemplo 1.250,50.")
    n = float(text.replace(".", "").replace(",", "."))
    if not math.isfinite(n) or abs(n) > 1e12:
        raise ValueError("Use um valor de até 1 trilhão em módulo.")
    return n

def factorial(x):
    if x != int(x) or not 0 <= x <= 100:
        raise ValueError("O fatorial aceita inteiros de 0 a 100.")
    return math.factorial(int(x))

FUNCS = {"sqrt": math.sqrt, "sin": lambda x: math.sin(math.radians(x)),
         "cos": lambda x: math.cos(math.radians(x)),
         "tan": lambda x: math.tan(math.radians(x)),
         "log": math.log10, "ln": math.log, "abs": abs, "factorial": factorial}
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.Pow: operator.pow}
NUMBER_TOKEN = re.compile(r"(?<![A-Za-z0-9_])\d[\d.]*(?:,\d*)?(?:[eE][+-]?\d+)?")

def normalize_expression(expression):
    if len(expression) > 240:
        raise ValueError("Expressão muito longa.")
    def normalize(match):
        token = match.group()
        # Pontos são separadores de milhares; vírgulas são decimais.
        mant, *exp = re.split("[eE]", token)
        if "." in mant and not re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d*)?", mant):
            raise ValueError("Use vírgula para decimais e ponto para milhares.")
        mant = mant.replace(".", "").replace(",", ".")
        whole, dot, frac = mant.partition(".")
        mant = str(int(whole)) + dot + frac
        return mant + ("e" + exp[0] if exp else "")
    expression = NUMBER_TOKEN.sub(normalize, expression)
    expression = (expression.replace("×", "*").replace("÷", "/").replace("−", "-")
                  .replace("^", "**").replace("π", "pi"))
    # Percentual pós-fixo: 100/10% = 100/(10/100), não 100/10/100.
    while "%" in expression:
        i = expression.index("%")
        left = expression[:i].rstrip()
        if left.endswith(")"):
            depth, j = 1, len(left)-2
            while j >= 0 and depth:
                if left[j] == ")": depth += 1
                elif left[j] == "(": depth -= 1
                j -= 1
            if depth: raise ValueError("Confira os parênteses.")
            start = j+1
            name = re.search(r"[A-Za-z]+$", left[:start])
            if name: start = name.start()
        else:
            atom = re.search(r"(?:\d+(?:\.\d*)?(?:[eE][+-]?\d+)?|pi|e)$", left)
            if not atom: raise ValueError("Informe um número antes de %.")
            start = atom.start()
        expression = left[:start] + "(" + left[start:] + "/100)" + expression[i+1:]
    return expression
