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

def resolver(expression):
    try:
        tree = ast.parse(normalize_expression(expression.strip()), mode="eval")
    except SyntaxError as exc:
        raise ValueError("Confira os números, operadores e parênteses.") from exc
    if sum(1 for _ in ast.walk(tree)) > 120:
        raise ValueError("Expressão muito complexa.")
    def evaluate(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            value = node.value
        elif isinstance(node, ast.Name) and node.id in ("pi", "e"):
            value = math.pi if node.id == "pi" else math.e
        elif isinstance(node, ast.UnaryOp) and type(node.op) in (ast.UAdd, ast.USub):
            value = evaluate(node.operand) * (-1 if isinstance(node.op, ast.USub) else 1)
        elif isinstance(node, ast.BinOp) and type(node.op) in OPS:
            a, b = evaluate(node.left), evaluate(node.right)
            if isinstance(node.op, ast.Pow) and (abs(b) > 100 or abs(a) > 1e100):
                raise ValueError("Potência muito grande.")
            value = OPS[type(node.op)](a, b)
        elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
              and node.func.id in FUNCS and len(node.args) == 1 and not node.keywords):
            value = FUNCS[node.func.id](evaluate(node.args[0]))
        else:
            raise ValueError("Expressão inválida.")
        if isinstance(value, complex) or not math.isfinite(float(value)):
            raise ValueError("Resultado real inválido ou muito grande.")
        return value
    return evaluate(tree.body)

def field(key, label, kind="decimal", minimum=0, maximum=1e12, hint=None):
    return dict(key=key, label=label, kind=kind, min=minimum, max=maximum,
                hint=hint or ("Ex.: 1.250" if kind == "integer" else "Ex.: 1.250,50"))

def specs(fields, note=""):
    return {"fields": fields, "note": note}

def cash(key, label): return field(key, label, "money")
def qty(key, label, minimum=1, maximum=1e12):
    return field(key, label, "integer", minimum, maximum)
def pct(key, label, maximum=100): return field(key, label, "decimal", 0, maximum)

FINANCE = {
    "Desconto": specs([cash("v","Valor inicial (R$)"),pct("t","Desconto (%)")]),
    "Acréscimo": specs([cash("v","Valor inicial (R$)"),pct("t","Acréscimo (%)",100000)]),
    "Juros simples": specs([cash("v","Capital inicial (R$)"),pct("t","Taxa mensal (%)"),qty("n","Meses",1,600)]),
    "Juros compostos": specs([cash("v","Capital inicial (R$)"),pct("t","Taxa mensal (%)"),qty("n","Meses",1,600)]),
    "Parcelamento sem juros": specs([cash("v","Valor total (R$)"),qty("n","Parcelas",1,120)]),
    "Margem de lucro": specs([cash("v","Custo (R$)"),field("p","Preço de venda (R$)","money",0.01)]),
    "Markup": specs([cash("v","Custo (R$)"),pct("t","Markup sobre o custo (%)",100000)],"O markup é aplicado sobre o custo, e não sobre o preço de venda."),
    "Preço de venda pela margem": specs([cash("v","Custo (R$)"),pct("t","Margem desejada (%)",99.99)],"Modelo sem taxas adicionais: preço = custo ÷ (1 − margem)."),
}
DIMS = [field("c","Comprimento (cm)"),field("l","Largura (cm)"),field("a","Altura (cm)"),qty("n","Quantidade de volumes")]
LOGISTICS = {
    "Cálculo de frete": specs([field("d","Distância (km)"),cash("p","Custo por km (R$)"),cash("x","Pedágios e taxas (R$)")]),
    "Volume em m³": specs(DIMS),
    "Peso cubado": specs(DIMS+[field("f","Fator de cubagem (kg/m³)","decimal",1,hint="Ex.: 300")],"Confirme o fator de cubagem com a transportadora."),
    "Ocupação de estoque": specs([qty("c","Capacidade total"),qty("o","Posições ocupadas",0)]),
    "Consumo de combustível": specs([field("d","Distância (km)"),field("r","Rendimento (km/l)","decimal",0.01,hint="Ex.: 10,5"),cash("p","Preço do litro (R$)")]),
    "Custo por unidade": specs([cash("v","Custo total (R$)"),qty("n","Quantidade de produtos")]),
    "Estoque de segurança": specs([field("dm","Demanda máxima diária"),field("tm","Prazo máximo (dias)"),field("d","Demanda média diária"),field("t","Prazo médio (dias)")],"Método simplificado: demanda máxima × prazo máximo − demanda média × prazo médio."),
    "Ponto de pedido": specs([field("d","Demanda média diária"),field("t","Prazo de reposição (dias)"),qty("s","Estoque de segurança",0)],"Quantidade de reposição: consumo durante o prazo + estoque de segurança."),
    "Giro de estoque": specs([field("v","Saídas no período (unidades)"),field("e","Estoque médio (unidades)","decimal",0.000001),qty("n","Dias do período")],"Use saídas e estoque médio na mesma unidade e no mesmo período."),
    "Acuracidade de inventário": specs([qty("c","Itens ou posições conferidos"),qty("a","Itens ou posições corretos",0)],"Acuracidade = registros corretos ÷ registros conferidos."),
    "Curva ABC": {"fields": [], "abc": True, "note":"Classificação pelo valor de consumo. A até 80%, B até 95%, C restante; o item que cruza o limite permanece na classe anterior."},
}
UNITS = {
    "Peso": {"kg":1,"g":0.001,"mg":1e-6,"tonelada":1000,"libra":0.45359237},
    "Distância": {"metro":1,"km":1000,"cm":0.01,"mm":0.001,"milha":1609.344},
    "Temperatura": {"Celsius":1,"Fahrenheit":1,"Kelvin":1},
    "Volume": {"litro":1,"ml":0.001,"m³":1000},
    "Tempo": {"segundo":1,"minuto":60,"hora":3600,"dia":86400},
    "Área": {"m²":1,"cm²":0.0001,"km²":1e6,"hectare":10000},
    "Velocidade": {"km/h":1,"m/s":3.6,"mph":1.609344},
}
def validate(spec, values):
    result = {}
    for f in spec["fields"]:
        try:
            n = parse_br(values.get(f["key"], ""))
            if not f["min"] <= n <= f["max"]:
                raise ValueError(f"Use um valor entre {compact(f['min'])} e {compact(f['max'])}.")
            if f["kind"] == "integer":
                if not n.is_integer(): raise ValueError("Informe um número inteiro.")
                n = int(n)
            result[f["key"]] = n
        except ValueError as exc:
            raise ValueError(f"{f['label']}: {exc}") from exc
    return result

def calculate(group, op, raw, context=None):
    context = context or {}
    if group == "finance":
        x = validate(FINANCE[op], raw)
        v, t, n, p = (x.get(k,0) for k in ("v","t","n","p"))
        if op in ("Desconto","Acréscimo"):
            delta = v*t/100
            return [("Valor final",money(v-delta if op=="Desconto" else v+delta)),("Variação",money(delta))]
        if op in ("Juros simples","Juros compostos"):
            total = v*(1+t/100*n) if op=="Juros simples" else v*(1+t/100)**n
            return [("Montante final",money(total)),("Total de juros",money(total-v))]
        if op=="Parcelamento sem juros": return [("Valor médio por parcela",money(v/n))]
        if op=="Margem de lucro": return [("Lucro",money(p-v)),("Margem de lucro",br((p-v)/p*100)+"%")]
        if op=="Markup": return [("Preço de venda",money(v*(1+t/100)))]
        if op=="Preço de venda pela margem": return [("Preço de venda",money(v/(1-t/100)))]
    if group=="logistics":
        x=validate(LOGISTICS[op],raw)
        if op=="Cálculo de frete": return [("Frete estimado",money(x["d"]*x["p"]+x["x"]))]
        if op in ("Volume em m³","Peso cubado"):
            volume=x["c"]*x["l"]*x["a"]*x["n"]/1e6
            result=[("Volume total",br(volume,4)+" m³")]
            if op=="Peso cubado": result.append(("Peso cubado",br(volume*x["f"])+" kg"))
            return result
        if op=="Ocupação de estoque":
            free=x["c"]-x["o"]
            return [("Ocupação",br(x["o"]/x["c"]*100)+"%"),("Posições livres" if free>=0 else "Excesso de posições",br(abs(free),0))]
        if op=="Consumo de combustível":
            liters=x["d"]/x["r"]
            return [("Combustível necessário",br(liters)+" litros"),("Custo estimado",money(liters*x["p"]))]
        if op=="Custo por unidade": return [("Custo unitário",money(x["v"]/x["n"]))]
        if op=="Estoque de segurança":
            if x["dm"]<x["d"] or x["tm"]<x["t"]:
                raise ValueError("As máximas devem ser iguais ou maiores que as médias.")
            return [("Estoque de segurança",br(math.ceil(x["dm"]*x["tm"]-x["d"]*x["t"]),0)+" un.")]
        if op=="Ponto de pedido": return [("Estoque para emitir pedido",br(math.ceil(x["d"]*x["t"]+x["s"]),0)+" un.")]
        if op=="Giro de estoque":
            giro=x["v"]/x["e"]
            return [("Giro no período",br(giro)+" vezes"),("Dias médios de estoque",br(x["n"]/giro)+" dias" if giro else "Sem saídas")]
        if op=="Acuracidade de inventário":
            if x["a"]>x["c"]: raise ValueError("Corretos não pode superar conferidos.")
            return [("Acuracidade",br(x["a"]/x["c"]*100)+"%"),("Divergências",br(x["c"]-x["a"],0))]
    if group=="convert":
        v=validate(specs([field("v","Valor","decimal",-1e12)]),raw)["v"]
        a,b=context["origin"],context["target"]
        if op=="Temperatura":
            c={"Celsius":lambda v:v,"Fahrenheit":lambda v:(v-32)*5/9,"Kelvin":lambda v:v-273.15}[a](v)
            if c < -273.150000001: raise ValueError("Temperatura abaixo do zero absoluto.")
            result={"Celsius":lambda c:c,"Fahrenheit":lambda c:c*9/5+32,"Kelvin":lambda c:c+273.15}[b](c)
        else:
            if v<0: raise ValueError("Informe um valor não negativo.")
            result=v*UNITS[op][a]/UNITS[op][b]
        return [("Resultado",compact(result)+" "+b)]
    raise ValueError("Ferramenta não reconhecida.")

def abc(rows):
    if not isinstance(rows,list) or not 1<=len(rows)<=50:
        raise ValueError("Cadastre entre 1 e 50 produtos.")
    items=[]
    for i,row in enumerate(rows,1):
        name=str(row.get("name","")).strip()[:80]
        if not name: raise ValueError(f"Informe o nome do produto {i}.")
        qty=parse_br(row.get("qty","")); price=parse_br(row.get("price",""))
        if qty<0 or price<0: raise ValueError("Quantidade e custo não podem ser negativos.")
        items.append((name,qty*price))
    items.sort(key=lambda item:item[1],reverse=True)
    total=sum(v for _,v in items)
    if total<=0: raise ValueError("O valor total de consumo deve ser maior que zero.")
    cum=0; data=[]
    for name,value in items:
        share=value/total*100
        cls="A" if cum<80-1e-9 else "B" if cum<95-1e-9 else "C"
        cum+=share
        data.append({"Produto":name,"Valor":money(value),"Participação":br(share)+"%","Acumulado":br(min(cum,100))+"%","Classe":cls})
    return [("Valor total de consumo",money(total)),("Produtos",br(len(data),0))], data


"""Calculadora Pro 4.0 — MultiTools | Lucas Barbosa.
Execute: python -m streamlit run calculadora.py
"""
import csv
import html
import io
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st
from streamlit.components.v1 import declare_component
from types import SimpleNamespace
import tempfile
import hashlib
import os

engine = SimpleNamespace(br=br, money=money, compact=compact, parse_br=parse_br,
    resolver=resolver, field=field, specs=specs, FINANCE=FINANCE,
    LOGISTICS=LOGISTICS, UNITS=UNITS, calculate=calculate, abc=abc)


st.set_page_config(page_title="Calculadora Pro 4.0", page_icon="logo.png", layout="centered")
# Interface local embutida neste arquivo (não requer pastas adicionais).
INTERFACE_HTML = '<!doctype html>\n<html lang="pt-BR">\n<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n<style>\n:root{color-scheme:light;--bg:#fff;--fg:#13243b;--muted:#52647a;--border:#d8e0ea;--input:#f5f8fc;--accent:#075985;--action:#0369a1;--op:#dbeafe;--opfg:#164e63;--danger:#b91c1c}\n:root.dark{color-scheme:dark;--bg:#142238;--fg:#eef5ff;--muted:#a9bad0;--border:#334963;--input:#0c192c;--accent:#7dd3fc;--action:#0369a1;--op:#223e60;--opfg:#dbeafe;--danger:#fca5a5}\n*{box-sizing:border-box}body{margin:0;padding:3px 0 6px;color:var(--fg);font:15px system-ui,-apple-system,"Segoe UI",sans-serif}button,input{font:inherit}\n.panel{background:var(--bg);border:1px solid var(--border);border-radius:18px;padding:18px;display:grid;gap:14px}h2,p{margin:0}h2{font-size:18px;letter-spacing:-.02em}.hint{font-size:13px;color:var(--muted);line-height:1.45}\n.fields{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}.field{display:grid;gap:6px;min-width:0}label{font-weight:600;font-size:13px}\ninput{width:100%;min-width:0;border:1px solid var(--border);background:var(--input);color:var(--fg);border-radius:10px;padding:12px;outline:none;min-height:46px;font-variant-numeric:tabular-nums}input::placeholder{color:var(--muted);opacity:.8}input:focus{border-color:var(--accent);box-shadow:0 0 0 2px var(--accent)}button{cursor:pointer;border:1px solid var(--border);background:var(--input);color:var(--fg);border-radius:10px;min-height:45px;font-weight:650}button:focus-visible{outline:3px solid var(--accent);outline-offset:2px}button:active{transform:translateY(1px)}button.primary{background:var(--action);color:white;border-color:var(--action);min-height:48px}button.operator{background:var(--op);color:var(--opfg)}button.clear{color:var(--danger)}button:disabled{opacity:.6;cursor:wait}.actions{display:flex;gap:8px;flex-wrap:wrap}.actions button{flex:1;min-width:100px}.keys{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}.keys button{font-size:19px;min-height:51px}.keys.memory button{font-size:13px;min-height:35px}.keys.science button{font-size:16px;min-height:40px}.display{display:grid;gap:7px;padding:14px;border:1px solid var(--border);background:var(--input);border-radius:14px}.display input{text-align:right;font-size:clamp(22px,5vw,34px);font-weight:650;color:var(--accent);padding:10px 0;background:transparent;border:0;border-radius:4px}.previous{min-height:20px;text-align:right;color:var(--muted);font-size:13px;overflow-wrap:anywhere}.abc-row{display:grid;grid-template-columns:1.4fr 1fr 1fr 38px;gap:8px;align-items:end}.abc-row button{color:var(--danger);padding:0}.status{color:var(--danger);font-size:13px;min-height:0;overflow-wrap:anywhere}.status:empty{display:none}\n@media(max-width:480px){.panel{padding:12px;gap:12px}.fields{grid-template-columns:1fr}.abc-row{grid-template-columns:1fr 1fr 38px}.abc-row .field:first-child{grid-column:1/-1}.keys{gap:6px}.keys button{min-height:47px}}\n</style></head>\n<body><main id="app" class="panel" aria-label="Calculadora"></main>\n<script>\n"use strict";\nconst root=document.getElementById("app");\nlet args={},mode=null,expression=null,status=null,previous=null,memoryLabel=null,calculated=false,waiting=false,lastAck="",formFields={},rows=[],sequence=0;\nfunction post(type,data={}){window.parent.postMessage({isStreamlitMessage:true,type,...data},"*")}\nfunction height(){post("streamlit:setFrameHeight",{height:Math.ceil(document.body.getBoundingClientRect().height)+6})}\nnew ResizeObserver(height).observe(document.body);\nfunction submit(action,extra){if(waiting)return;waiting=true;root.querySelectorAll("button").forEach(b=>b.disabled=true);status.textContent="Calculando…";post("streamlit:setComponentValue",{dataType:"json",value:{id:Date.now()+"-"+(++sequence)+"-"+Math.random().toString(36).slice(2),action,...extra}})}\nfunction node(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e}\nfunction btn(label,cls,handler){const b=node("button",cls,label);b.type="button";b.addEventListener("click",handler);return b}\nfunction grouped(digits){return digits.replace(/\\B(?=(\\d{3})+(?!\\d))/g,".")}\nfunction scalar(s,kind,negative){\n  s=s.replace(/−/g,"-").replace(/[^0-9,.-]/g,"");\n  const sign=s.startsWith("-")?"-":"";\n  s=s.replace(/[-.]/g,"");\n  let [a,...rest]=s.split(",");\n  a=a.replace(/^0+(?=\\d)/,"");\n  const frac=rest.join("");\n  return sign+grouped(a|| (rest.length?"0":""))+(rest.length?","+frac:"");\n}\nfunction groupExpression(s){\n  s=s.replace(/[^0-9a-zA-Z.,+\\-−×÷*/^()%π ]/g,"");\n  return s.replace(/(?<![A-Za-z0-9_])\\d[\\d.]*(?:,\\d*)?(?:[eE][+-]?\\d+)?/g,t=>{\n    const m=t.match(/^([\\d.]+)(,\\d*)?([eE][+-]?\\d+)?$/);\n    if(!m)return t;\n    const a=m[1].replace(/\\./g,"").replace(/^0+(?=\\d)/,"");\n    return grouped(a)+(m[2]||"")+(m[3]||"");\n  }).slice(0,240)\n}\nfunction cursorFor(s,n){if(n<=0)return 0;let k=0;for(let i=0;i<s.length;i++){if(s[i]!==".")k++;if(k>=n)return i+1}return s.length}\nfunction reformat(input,format){const old=input.value,at=input.selectionStart??old.length,n=old.slice(0,at).replace(/\\./g,"").length;input.value=format(old);const pos=cursorFor(input.value,n);input.setSelectionRange(pos,pos)}\nfunction insert(input,value,format){const a=input.selectionStart??input.value.length,b=input.selectionEnd??a;input.setRangeText(value,a,b,"end");reformat(input,format)}\nfunction wire(input,format,kind,negative){\n  input.addEventListener("input",()=>{reformat(input,format);if(status)status.textContent=""});\n  input.addEventListener("beforeinput",e=>{\n    if(e.inputType==="insertText"&&(e.data==="."||e.data===",")){\n      e.preventDefault();\n      if(kind==="integer"){status.textContent="Este campo aceita apenas números inteiros. Corrija antes de calcular."}\n      const a=input.selectionStart??0,b=input.selectionEnd??a;\n      const before=input.value.slice(0,a);\n      if(kind==="expression"){\n        if(/[,][0-9]*$/.test(before))return;\n        insert(input,/\\d$/.test(before)?",":"0,",format)\n      }else if(!(input.value.slice(0,a)+input.value.slice(b)).includes(","))insert(input,",",format)\n    }\n    if(e.inputType==="deleteContentBackward"&&input.selectionStart===input.selectionEnd&&input.value[input.selectionStart-1]==="."){\n      e.preventDefault();const i=input.selectionStart;input.setRangeText("",Math.max(0,i-2),i,"end");reformat(input,format)\n    }\n    if(e.inputType==="deleteContentForward"&&input.selectionStart===input.selectionEnd&&input.value[input.selectionStart]==="."){\n      e.preventDefault();const i=input.selectionStart;input.setRangeText("",i,i+2,"end");reformat(input,format)\n    }\n  });\n  input.addEventListener("paste",e=>{\n    e.preventDefault();let text=e.clipboardData.getData("text").trim();\n    if(kind!=="expression"){\n      text=text.replace(/R\\$|\\s/g,"");\n      if(!text.includes(",")&&/^[-+]?\\d+\\.\\d{1,2}$/.test(text))text=text.replace(".",",");\n      else if(/^[-+]?\\d{1,3}(,\\d{3})+\\.\\d+$/.test(text))text=text.replace(/,/g,"").replace(".",",");\n      if(!/^[+-]?(?:\\d+|\\d{1,3}(?:\\.\\d{3})+)(?:,\\d+)?$/.test(text)){status.textContent="Cole apenas números no formato brasileiro.";return}\n    }\n    insert(input,text,format)\n  });\n}\nfunction numeric(f,initial=""){\n  const wrap=node("div","field"),label=node("label","",f.label),input=node("input");\n  input.type="text";input.inputMode=f.kind==="integer"?"numeric":"decimal";input.maxLength=50;input.autocomplete="off";input.placeholder=f.hint||"Ex.: 1.250,50";input.id="field-"+(++sequence);label.htmlFor=input.id;input.value=initial||"";wrap.append(label,input);\n  const fmt=s=>scalar(s,f.kind,f.min<0);wire(input,fmt,f.kind,f.min<0);\n  input.addEventListener("blur",()=>{if(f.kind==="money"&&/^-?\\d[\\d.]*(,\\d*)?$/.test(input.value)){let [a,b=""]=input.value.split(",");input.value=a+","+b.padEnd(2,"0")}});\n  return [wrap,input]\n}\nfunction fieldValues(){return Object.fromEntries(Object.entries(formFields).map(([key,input])=>[key,input.value]))}\nfunction buildForm(){\n  root.replaceChildren();formFields={};rows=[];\n  const form=node("form");form.style.display="grid";form.style.gap="14px";\n  const fields=node("div","fields");\n  for(const f of args.spec.fields){const [wrap,input]=numeric(f,(args.initial||{})[f.key]);fields.append(wrap);formFields[f.key]=input}\n  if(args.spec.abc){\n    const list=node("div");list.style.display="grid";list.style.gap="10px";\n    function add(initial={}){\n      if(rows.length>=50)return;\n      const row=node("div","abc-row"),wrap=node("div","field"),lab=node("label","","Produto"),name=node("input");\n      name.id="name-"+(++sequence);lab.htmlFor=name.id;name.placeholder="Ex.: Produto A";name.maxLength=80;name.value=initial.name||"";wrap.append(lab,name);\n      const [qw,qty]=numeric({label:"Consumo",kind:"decimal",min:0,hint:"Ex.: 1.000"},initial.qty);\n      const [pw,price]=numeric({label:"Custo (R$)",kind:"money",min:0},initial.price);\n      const obj={name,qty,price,row};\n      const remove=btn("×","clear",()=>{if(rows.length>1){rows=rows.filter(x=>x!==obj);row.remove();height()}});\n      remove.setAttribute("aria-label","Remover produto");row.append(wrap,qw,pw,remove);list.append(row);rows.push(obj);height()\n    }\n    form.append(list,btn("+ Adicionar produto","operator",()=>add()));\n    if(Array.isArray(args.initial)&&args.initial.length)args.initial.forEach(add);else {add();add()}\n  }else form.append(fields);\n  if(!args.spec.abc)form.append(node("p","hint","Preencha todos os campos. Se uma taxa ou custo não se aplica, digite 0."));\n  if(args.spec.note)form.append(node("p","hint",args.spec.note));\n  const actions=node("div","actions"),go=node("button","primary",args.group==="convert"?"Converter":"Calcular");go.type="submit";actions.append(go,btn("Limpar","",()=>{if(args.spec.abc){rows.forEach(r=>{r.name.value=r.qty.value=r.price.value=""})}else Object.values(formFields).forEach(i=>i.value="");status.textContent="";submit("clear",{})}));form.append(actions);\n  status=node("p","status");status.setAttribute("role","status");form.append(status);\n  form.addEventListener("submit",e=>{e.preventDefault();const values=args.spec.abc?rows.map(r=>({name:r.name.value,qty:r.qty.value,price:r.price.value})):fieldValues();submit("calculate",{values})});\n  root.append(form)\n}\nfunction buildCalculator(){\n  root.replaceChildren();const display=node("div","display");previous=node("div","previous",args.previous||"");expression=node("input");expression.type="text";expression.inputMode="text";expression.autocomplete="off";expression.spellcheck=false;expression.maxLength=240;expression.setAttribute("aria-label","Expressão matemática");expression.placeholder="0";expression.value=args.expression||"";calculated=Boolean(args.calculated);display.append(previous,expression);root.append(display);\n  expression.addEventListener("beforeinput",e=>{\n    if(calculated&&e.inputType==="insertText"&&e.data){\n      if(/^[\\d,.a-zA-Zπ(]$/.test(e.data)){expression.value="";previous.textContent=""}\n      else expression.setSelectionRange(expression.value.length,expression.value.length);\n      calculated=false\n    }\n  });\n  wire(expression,groupExpression,"expression",true);\n  expression.addEventListener("keydown",e=>{if(e.key==="Enter"||e.key==="="){e.preventDefault();press("=")}if(e.key==="Escape"){e.preventDefault();press("AC")}});\n  function press(k){\n    if(waiting)return;\n    if(["=","MC","MR","M+","M−","±"].includes(k)){submit(k,{expression:expression.value});return}\n    if(k==="AC"){expression.value="";previous.textContent="";calculated=false;status.textContent="";submit("AC",{});return}\n    expression.focus();\n    if(k==="⌫"){if(expression.selectionStart===expression.selectionEnd){let i=expression.selectionStart;expression.setRangeText("",Math.max(0,i-(expression.value[i-1]==="."?2:1)),i,"end")}else expression.setRangeText("",expression.selectionStart,expression.selectionEnd,"end");reformat(expression,groupExpression);calculated=false;return}\n    let v=({"√":"sqrt(","sen":"sin(","cos":"cos(","tan":"tan(","log":"log(","ln":"ln(","n!":"factorial(","abs":"abs(","x²":"^2","xʸ":"^"})[k]||k;\n    if(calculated){\n      if(!["+","−","×","÷","%","x²","xʸ"].includes(k)){expression.value="";previous.textContent=""}\n      expression.setSelectionRange(expression.value.length,expression.value.length);calculated=false\n    }\n    if(v===","){\n      const pos=expression.selectionStart;const before=expression.value.slice(0,pos);\n      if(/[,][0-9]*$/.test(before))return;\n      if(!/\\d$/.test(before))v="0,";\n    }\n    insert(expression,v,groupExpression)\n  }\n  function keys(values,cls){const wrap=node("div","keys "+cls);for(const k of values){const b=btn(k,k==="="? "primary":k==="AC"?"clear":["+","−","×","÷","%","√","x²","xʸ"].includes(k)?"operator":"",()=>press(k));b.addEventListener("pointerdown",e=>e.preventDefault());wrap.append(b)}root.append(wrap)}\n  keys(["MC","MR","M+","M−"],"memory");\n  if(args.scientific){keys(["√","x²","xʸ","π","sen","cos","tan","e","log","ln","n!","abs","(",")"],"science")}\n  keys(["AC","⌫","±","÷","7","8","9","×","4","5","6","−","1","2","3","+","0",",","%","="],"");\n  memoryLabel=node("p","hint","Memória: "+(args.memory||"0"));root.append(memoryLabel);\n  root.append(node("p","hint",args.scientific?"Use o teclado físico ou digital. Trigonometria em graus; % significa dividir por 100.":"Use o teclado físico ou digital. Enter calcula, Esc limpa. % significa dividir por 100."));\n  status=node("p","status");status.setAttribute("role","status");root.append(status)\n}\nwindow.addEventListener("message",e=>{\n  if(e.source!==window.parent||e.data?.type!=="streamlit:render")return;\n  args=e.data.args||{};document.documentElement.classList.toggle("dark",args.dark);\n  if(mode!==args.mode){mode=args.mode;if(args.mode==="calculator")buildCalculator();else buildForm()}\n  if(args.ack&&args.ack!==lastAck){\n    lastAck=args.ack;waiting=false;root.querySelectorAll("button").forEach(b=>b.disabled=false);status.textContent=args.error||"";\n    if(args.mode==="calculator"){\n      if(args.updateExpression){expression.value=args.expression||"";previous.textContent=args.previous||"";calculated=Boolean(args.calculated);expression.focus();expression.setSelectionRange(expression.value.length,expression.value.length)}\n      memoryLabel.textContent="Memória: "+(args.memory||"0")\n    }\n  }\n  height();\n});\npost("streamlit:componentReady",{apiVersion:1});height();\n</script></body></html>\n'
component_folder = Path(tempfile.gettempdir()) / ("multitools_v4_" + hashlib.sha256(INTERFACE_HTML.encode("utf-8")).hexdigest()[:16])
component_folder.mkdir(parents=True, exist_ok=True)
index_file = component_folder / "index.html"
if not index_file.exists() or index_file.read_text(encoding="utf-8") != INTERFACE_HTML:
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=component_folder, delete=False) as tmp:
        tmp.write(INTERFACE_HTML)
        tmp_path = tmp.name
    os.replace(tmp_path, index_file)
component = declare_component("multitools_br_v4", path=str(component_folder))

# A sessão mantém a memória, o histórico e os últimos valores enviados.
for key, value in {
    "history": [], "memory": 0, "expression": "", "previous": "",
    "calculated": False, "forms": {}, "results": {}, "acks": {}, "errors": {},
    "update_expression": False
}.items():
    if key not in st.session_state:
        st.session_state[key] = value
s = st.session_state

PAGES = ["Calculadora básica", "Calculadora científica", "Calculadora financeira",
         "Calculadora logística", "Conversor de unidades", "Histórico", "Como usar"]
with st.sidebar:
    st.image("logo.png", width=120)
    st.title("🧮 MultiTools")
    st.caption("Lucas Barbosa • Versão 4.0")
    page = st.radio("Ferramentas", PAGES)
    theme = st.radio("Aparência", ["Escuro", "Claro"])
    st.divider()
    st.caption("Números no padrão brasileiro • PT-BR")
    st.caption("Histórico e memória disponíveis durante a sessão.")

dark = theme == "Escuro"
background, text, panel, border, accent = (
    ("#0b1526","#edf5ff","#142238","#334963","#7dd3fc") if dark
    else ("#f3f6fa","#13243b","#ffffff","#d8e0ea","#075985")
)
st.markdown(f"""<style>
.stApp {{background:{background};color:{text}}}
[data-testid="stHeader"] {{background:{background}}}
[data-testid="stSidebar"] {{background:{panel}}}
[data-testid="stAppViewContainer"] .block-container {{max-width:850px;padding-top:3.2rem;padding-bottom:2rem}}
.stApp h1,.stApp h2,.stApp h3,.stApp p,.stApp label,.stApp small,
[data-testid="stMetricValue"],[data-testid="stMetricLabel"] {{color:{text} !important}}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {{color:{text}!important}}
[data-testid="stMetric"] {{background:{panel};border:1px solid {border};border-radius:14px;padding:14px}}
[data-testid="stMetricValue"] {{font-size:clamp(1.2rem,4vw,1.8rem);overflow-wrap:anywhere}}
.hero {{border-radius:18px;border:1px solid {border};background:{panel};padding:20px;margin-bottom:16px}}
.hero .eyebrow {{font-size:12px;font-weight:700;letter-spacing:2px;color:{accent};text-transform:uppercase}}
.hero .headline {{font-weight:750;font-size:clamp(23px,5vw,34px);letter-spacing:-1px;color:{text};margin:6px 0}}
.hero .sub {{font-size:14px;color:{text};opacity:.82}}
.result-grid {{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px;margin-bottom:12px}}
.result-box {{background:{panel};border:1px solid {border};border-left:4px solid {accent};border-radius:12px;padding:14px;min-width:0}}
.result-label {{color:{text};opacity:.85;font-size:13px}}
.result-value {{color:{accent};font-size:clamp(18px,4vw,28px);font-weight:750;overflow-wrap:anywhere;margin-top:5px;font-variant-numeric:tabular-nums}}
[data-testid="stSelectbox"] [data-baseweb="select"] > div {{background:{panel};color:{text};border-color:{border}}}
</style>""", unsafe_allow_html=True)
st.markdown(f"""<div class="hero"><div class="eyebrow">MultiTools • v4.0</div>
<div class="headline">{html.escape(page)}</div>
<div class="sub">Calculadora Pro | Desenvolvido por Lucas Barbosa</div></div>""", unsafe_allow_html=True)

def record(tool, calculation, result):
    try:
        now = datetime.now(ZoneInfo("America/Sao_Paulo"))
    except Exception:
        now = datetime.now()
    s.history.append({"Data e hora":now.strftime("%d/%m/%Y %H:%M:%S"),
                      "Ferramenta":tool,"Cálculo":calculation,"Resultado":result})
    # Limita o histórico em memória para manter a aplicação leve.
    if len(s.history) > 1000:
        del s.history[:-1000]

def csv_bytes(rows):
    stream = io.StringIO()
    if rows:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), delimiter=";")
        writer.writeheader()
        for row in rows:
            # Evita interpretação de texto introduzido pelo usuário como fórmula Excel.
            safe = {k:("'" + v if isinstance(v,str) and v.startswith(("=","+","-","@","\t","\r")) else v) for k,v in row.items()}
            writer.writerow(safe)
    return ("\ufeff" + stream.getvalue()).encode("utf-8")

def error_message(exc):
    if isinstance(exc, ZeroDivisionError):
        return "Não é possível dividir por zero."
    if isinstance(exc, OverflowError):
        return "Resultado muito grande."
    if isinstance(exc, ValueError):
        return "Confira o domínio matemático da operação." if str(exc)=="math domain error" else str(exc)
    return "Não foi possível calcular. Confira os valores informados."

def result_view(key):
    item = s.results.get(key)
    if not item:
        return
    st.markdown("#### Resultado")
    cards = "".join(
        f'<div class="result-box"><div class="result-label">{html.escape(label)}</div>'
        f'<div class="result-value">{html.escape(value)}</div></div>'
        for label, value in item["metrics"]
    )
    st.markdown(f'<div class="result-grid">{cards}</div>', unsafe_allow_html=True)
    if "Ocupação de estoque" in key:
        occupancy=float(item["metrics"][0][1].rstrip("%").replace(".","").replace(",","."))
        st.progress(min(occupancy/100,1.0))
        if occupancy>100:
            st.error("Capacidade excedida. Confira as posições disponíveis.")
    if item.get("table"):
        st.dataframe(item["table"], hide_index=True, use_container_width=True)
        st.download_button("Baixar curva ABC (CSV / Excel)", csv_bytes(item["table"]),
                           "curva_abc.csv","text/csv", key="abc-download")

def handle_form(group, operation, spec, context=None):
    context = context or {}
    key = f"{group}:{operation}:{context.get('origin','')}:{context.get('target','')}"
    event = component(mode="form", group=group, spec=spec, dark=dark,
                      initial=s.forms.get(key, [] if spec.get("abc") else {}),
                      ack=s.acks.get(key, ""), error=s.errors.get(key,""),
                      key="field-" + key, default=None)
    if isinstance(event,dict) and event.get("id") and event["id"]!=s.acks.get(key):
        s.acks[key]=event["id"]
        s.errors[key]=""
        try:
            if event.get("action")=="clear":
                s.forms.pop(key,None); s.results.pop(key,None)
            elif event.get("action")=="calculate":
                raw=event.get("values",{})
                s.forms[key]=raw
                if spec.get("abc"):
                    metrics, table=engine.abc(raw)
                    description=f"{len(raw)} produtos"
                else:
                    metrics=engine.calculate(group,operation,raw,context)
                    table=None
                    description=" | ".join(f"{f['label']}: {raw.get(f['key'],'')}" for f in spec["fields"])
                    if group=="convert": description += f" {context['origin']} → {context['target']}"
                s.results[key]={"metrics":metrics,"table":table}
                record(operation,description," | ".join(f"{label}: {v}" for label,v in metrics))
        except (ValueError, ZeroDivisionError, OverflowError, TypeError, KeyError) as exc:
            s.errors[key]=error_message(exc)
            s.results.pop(key,None)
        st.rerun()
    result_view(key)

if page in PAGES[:2]:
    scientific = page==PAGES[1]
    key = "scientific" if scientific else "basic"
    event = component(mode="calculator", scientific=scientific, dark=dark,
                      expression=s.expression, previous=s.previous, memory=engine.compact(s.memory),
                      calculated=s.calculated, ack=s.acks.get(key,""),
                      error=s.errors.get(key,""), updateExpression=s.update_expression,
                      key=key, default=None)
    if isinstance(event,dict) and event.get("id") and event["id"]!=s.acks.get(key):
        s.acks[key]=event["id"]; s.errors[key]=""; s.update_expression=False
        action, expression=event.get("action"),str(event.get("expression",""))
        try:
            # O interpretador aceita apenas operações matemáticas, não eval().
            if action=="AC":
                s.expression=""; s.previous=""; s.calculated=False; s.update_expression=True
            elif action=="MC":
                s.memory=0
            elif action=="MR":
                s.expression=engine.compact(s.memory); s.calculated=True; s.update_expression=True
            elif action in ("=","M+","M−","±"):
                value=engine.resolver(expression or "0")
                if action=="=":
                    result=engine.compact(value)
                    if expression.strip(): record(page,expression,result)
                    s.previous=expression + " ="; s.expression=result
                    s.calculated=True; s.update_expression=True
                elif action=="±":
                    s.expression=engine.compact(-value); s.calculated=False; s.update_expression=True
                else:
                    new=s.memory + (value if action=="M+" else -value)
                    engine.compact(new)
                    s.memory=new
                if action in ("M+","M−"):
                    s.expression=expression; s.calculated=False
        except (ValueError, ZeroDivisionError, OverflowError, SyntaxError, TypeError) as exc:
            s.errors[key]=error_message(exc)
        st.rerun()

elif page == PAGES[2]:
    op=st.selectbox("Escolha um cálculo financeiro",list(engine.FINANCE))
    handle_form("finance",op,engine.FINANCE[op])

elif page == PAGES[3]:
    op=st.selectbox("Escolha uma ferramenta logística",list(engine.LOGISTICS))
    handle_form("logistics",op,engine.LOGISTICS[op])

elif page == PAGES[4]:
    category=st.selectbox("Categoria",list(engine.UNITS))
    col1,col2=st.columns(2)
    units=list(engine.UNITS[category])
    origin=col1.selectbox("De",units,key="from:"+category)
    target=col2.selectbox("Para",units,index=1,key="to:"+category)
    spec=engine.specs([engine.field("v","Valor para converter","decimal",-1e12 if category=="Temperatura" else 0)])
    handle_form("convert",category,spec,{"origin":origin,"target":target})

elif page == PAGES[5]:
    st.metric("Cálculos registrados",engine.br(len(s.history),0))
    if s.history:
        st.dataframe(list(reversed(s.history)),hide_index=True,use_container_width=True)
        st.download_button("Baixar histórico CSV (Excel)",csv_bytes(s.history),"historico_calculadora.csv","text/csv")
        txt="\n".join(" | ".join(row.values()) for row in s.history)
        st.download_button("Baixar histórico TXT",txt,"historico_calculadora.txt","text/plain")
        if st.checkbox("Confirmo que quero limpar todo o histórico da sessão"):
            if st.button("Limpar histórico",type="primary"):
                s.history=[];st.rerun()
    else:
        st.info("Ainda não há cálculos registrados.")

else:
    st.markdown("""
**Como digitar valores**

- Os campos começam vazios. Digite 2800 e veja **2.800**.
- Use a vírgula como decimal: **1.250,50**. A tecla ponto do teclado numérico também insere vírgula.
- Em campos de dinheiro, os centavos aparecem ao sair do campo: **R$ 2.800,00**.
- Quantidades inteiras não aceitam casas decimais.
- Na calculadora básica e científica, pressione Enter para calcular ou use o teclado digital.
- Para 10%, digite 10% — significa 10 dividido por 100.

**Confira antes de usar**

| Ferramenta | Exemplo | Resultado esperado |
|---|---|---|
| Básica | 1.200 + 350 | 1.550 |
| Científica | sqrt(81) | 9 |
| Desconto | R$ 1.000 e 10% | R$ 900,00 |
| Frete | 100 km, R$ 4/km, taxas R$ 50 | R$ 450,00 |
| Conversão | 1 km → metro | 1.000 metros |

Os valores financeiros e logísticos são estimativas. Confira as premissas aplicáveis ao seu caso.
O histórico e a memória ficam na sessão; baixe o histórico antes de fechar ou recarregar o aplicativo.
    """)

st.divider()
st.caption("© 2026 Lucas Barbosa • Calculadora Pro 4.0 • Python + Streamlit")