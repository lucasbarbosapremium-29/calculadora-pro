import streamlit as st
import math
import ast
import operator
import html
from datetime import datetime

# ==========================================
# CONFIGURAÇÃO DO SISTEMA
# ==========================================

st.set_page_config(
    page_title="Calculadora Pro 3.0",
    page_icon="🧮",
    layout="centered"
)

# ==========================================
# MEMÓRIA DO SISTEMA
# ==========================================

padrao = {
    "expressao": "",
    "historico": [],
    "memoria": 0.0,
    "ultima_conta": "",
    "calculado": False
}

for chave, valor in padrao.items():
    if chave not in st.session_state:
        st.session_state[chave] = valor

# ==========================================
# MENU LATERAL
# ==========================================

st.sidebar.title("🧮 MultiTools")

st.sidebar.caption(
    "Desenvolvido por Lucas Barbosa"
)

pagina = st.sidebar.radio(
    "Escolha uma ferramenta",
    [
        "Calculadora básica",
        "Calculadora científica",
        "Calculadora financeira",
        "Calculadora logística",
        "Conversor de unidades",
        "Histórico"
    ]
)

tema = st.sidebar.radio(
    "Aparência",
    ["Escuro", "Claro"]
)

# ==========================================
# CORES E TEMAS
# ==========================================

if tema == "Escuro":
    fundo = "#0f172a"
    painel = "#1e293b"
    texto = "#f8fafc"
    visor = "#020617"
    borda = "#334155"
    destaque = "#38bdf8"
else:
    fundo = "#f1f5f9"
    painel = "#ffffff"
    texto = "#0f172a"
    visor = "#ffffff"
    borda = "#cbd5e1"
    destaque = "#0369a1"

# ==========================================
# DESIGN PROFISSIONAL
# ==========================================

st.markdown(f"""
<style>

.stApp {{
    background: {fundo};
    color: {texto};
}}

[data-testid="stSidebar"] {{
    background: {painel};
}}

.stApp p,
.stApp label,
.stApp h2,
.stApp h3,
.stApp small {{
    color: {texto} !important;
}}

h1 {{
    color: {destaque} !important;
    text-align: center;
    font-size: 32px !important;
}}

.block-container {{
    max-width: 650px;
    padding-top: 2rem;
    padding-bottom: 2rem;
}}

.stButton {{
    width: 100%;
}}

.stButton button {{
    width: 100% !important;
    min-height: 52px;
    background: {painel};
    color: {texto};
    border: 1px solid {borda};
    border-radius: 12px;
    font-weight: bold;
    transition: 0.15s;
}}

.stButton button p {{
    font-size: 20px !important;
}}

.stButton button:hover {{
    background: #0284c7;
    color: white !important;
    border-color: #38bdf8;
}}

.stButton button:hover p {{
    color: white !important;
}}

.st-key-igual button {{
    background: #059669 !important;
}}

.st-key-limpar button {{
    background: #dc2626 !important;
}}

.st-key-igual button p,
.st-key-limpar button p {{
    color: white !important;
}}

.st-key-somar button,
.st-key-subtrair button,
.st-key-multiplicar button,
.st-key-dividir button {{
    background: #0369a1 !important;
}}

.st-key-somar button p,
.st-key-subtrair button p,
.st-key-multiplicar button p,
.st-key-dividir button p {{
    color: white !important;
}}

[data-testid="stVerticalBlock"] {{
    gap: 0.5rem;
}}

.visor {{
    background: {visor};
    border: 1px solid {borda};
    padding: 20px;
    border-radius: 18px;
    text-align: right;
    margin-bottom: 12px;
}}

.conta {{
    color: #94a3b8;
    font-size: 17px;
    min-height: 25px;
}}

.resultado {{
    color: {destaque};
    font-size: 40px;
    font-weight: bold;
    overflow-wrap: anywhere;
}}

</style>
""", unsafe_allow_html=True)

# ==========================================
# OPERAÇÕES MATEMÁTICAS
# ==========================================

operacoes = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos
}

funcoes = {
    "sqrt": math.sqrt,
    "sin": lambda x: math.sin(math.radians(x)),
    "cos": lambda x: math.cos(math.radians(x)),
    "tan": lambda x: math.tan(math.radians(x)),
    "log": math.log10,
    "ln": math.log,
    "abs": abs,
    "factorial": lambda x: math.factorial(int(x))
    if 0 <= x <= 100 and x == int(x)
    else math.nan
}

# ==========================================
# INTERPRETADOR DE EXPRESSÕES
# ==========================================

def avaliar(no):

    if isinstance(no, ast.Constant):
        if type(no.value) in (int, float):
            return no.value

    if isinstance(no, ast.BinOp):

        a = avaliar(no.left)
        b = avaliar(no.right)

        if isinstance(no.op, ast.Pow):
            if abs(b) > 100 or abs(a) > 1e100:
                raise ValueError("Potência muito grande")

        resultado = operacoes[type(no.op)](a, b)

        if not math.isfinite(resultado):
            raise ValueError("Resultado inválido")

        return resultado

    if isinstance(no, ast.UnaryOp):
        return operacoes[type(no.op)](
            avaliar(no.operand)
        )

    if isinstance(no, ast.Call):

        if isinstance(no.func, ast.Name):

            nome = no.func.id

            if nome in funcoes and len(no.args) == 1:
                return funcoes[nome](
                    avaliar(no.args[0])
                )

    if isinstance(no, ast.Name):

        if no.id == "pi":
            return math.pi

        if no.id == "e":
            return math.e

    raise ValueError("Expressão inválida")


def resolver(expressao):

    conta = (
        expressao
        .replace("×", "*")
        .replace("÷", "/")
        .replace("−", "-")
        .replace("^", "**")
        .replace("π", "pi")
        .replace("%", "/100")
    )

    arvore = ast.parse(conta, mode="eval")

    resultado = avaliar(arvore.body)

    if not math.isfinite(resultado):
        raise ValueError("Resultado inválido")

    return resultado

# ==========================================
# HISTÓRICO DE CÁLCULOS
# ==========================================

def registrar(conta, resultado):

    horario = datetime.now().strftime(
        "%d/%m/%Y %H:%M:%S"
    )

    st.session_state.historico.append(
        f"{horario} | {conta} = {resultado}"
    )

# ==========================================
# FUNÇÃO PRINCIPAL
# ==========================================

def calcular():

    try:

        expressao = st.session_state.expressao

        if not expressao:
            return

        resultado = resolver(expressao)

        resultado = f"{resultado:.12g}"

        registrar(expressao, resultado)

        st.session_state.ultima_conta = (
            expressao + " ="
        )

        st.session_state.expressao = resultado

        st.session_state.calculado = True

    except ZeroDivisionError:

        st.session_state.expressao = (
            "Divisão por zero"
        )

        st.session_state.calculado = True

    except Exception:

        st.session_state.expressao = "Erro"

        st.session_state.calculado = True

# ==========================================
# CONTROLE DO TECLADO
# ==========================================

def pressionar(tecla):

    atual = st.session_state.expressao

    if tecla == "AC":

        st.session_state.expressao = ""
        st.session_state.ultima_conta = ""
        st.session_state.calculado = False
        return

    if tecla == "⌫":

        st.session_state.expressao = atual[:-1]
        st.session_state.calculado = False
        return

    if tecla == "=":

        calcular()
        return

    if tecla == "MC":

        st.session_state.memoria = 0.0
        return

    if tecla == "MR":

        st.session_state.expressao = (
            f"{st.session_state.memoria:.12g}"
        )

        st.session_state.calculado = True
        return

    if tecla in ["M+", "M−"]:

        try:

            valor = resolver(atual or "0")

            if tecla == "M+":
                st.session_state.memoria += valor
            else:
                st.session_state.memoria -= valor

        except Exception:
            st.session_state.expressao = "Erro"

        return

    if tecla == "±":

        try:
            valor = resolver(atual or "0")
            st.session_state.expressao = f"{-valor:.12g}"
        except Exception:
            st.session_state.expressao = "Erro"

        return

    if atual in ["Erro", "Divisão por zero"]:
        atual = ""

    especiais = {
        "√": "sqrt(",
        "sen": "sin(",
        "cos": "cos(",
        "tan": "tan(",
        "log": "log(",
        "ln": "ln(",
        "n!": "factorial(",
        "abs": "abs(",
        "x²": "^2",
        "xʸ": "^"
    }

    if st.session_state.calculado:

        if tecla not in [
            "+", "−", "×", "÷",
            "%", "x²", "xʸ"
        ]:
            atual = ""

        st.session_state.calculado = False

    novo = especiais.get(tecla, tecla)

    if len(atual + novo) <= 150:
        st.session_state.expressao = atual + novo

# ==========================================
# CRIAÇÃO DOS BOTÕES
# ==========================================

def criar_teclado(linhas, prefixo):

    chaves = {
        "=": "igual",
        "AC": "limpar",
        "+": "somar",
        "−": "subtrair",
        "×": "multiplicar",
        "÷": "dividir"
    }

    for numero, linha in enumerate(linhas):

        colunas = st.columns(len(linha), gap="small")

        for indice, (coluna, tecla) in enumerate(
            zip(colunas, linha)
        ):

            chave = chaves.get(
                tecla,
                f"{prefixo}_{numero}_{indice}"
            )

            coluna.button(
                tecla,
                key=chave,
                use_container_width=True,
                on_click=pressionar,
                args=(tecla,)
            )

# ==========================================
# TÍTULO PRINCIPAL
# ==========================================

st.title("🧮 Calculadora Pro 3.0")

st.caption(
    "MultiTools | Desenvolvido por Lucas Barbosa"
)

# ==========================================
# CALCULADORA BÁSICA E CIENTÍFICA
# ==========================================

if pagina in [
    "Calculadora básica",
    "Calculadora científica"
]:

    conta_anterior = html.escape(
        st.session_state.ultima_conta
    )

    expressao = html.escape(
        st.session_state.expressao or "0"
    )

    st.markdown(
        f'<div class="visor">'
        f'<div class="conta">{conta_anterior}</div>'
        f'<div class="resultado">{expressao}</div>'
        f'</div>',
        unsafe_allow_html=True
    )

    criar_teclado(
        [
            ["MC", "MR", "M+", "M−"]
        ],
        "memoria"
    )

    if pagina == "Calculadora científica":

        criar_teclado(
            [
                ["√", "x²", "xʸ", "π"],
                ["sen", "cos", "tan", "e"],
                ["log", "ln", "n!", "abs"],
                ["(", ")"]
            ],
            "cientifica"
        )

        st.caption(
            "Trigonometria em graus. "
            "Feche os parênteses antes de calcular."
        )

    criar_teclado(
        [
            ["AC", "⌫", "±", "÷"],
            ["7", "8", "9", "×"],
            ["4", "5", "6", "−"],
            ["1", "2", "3", "+"],
            ["0", ".", "%", "="]
        ],
        "principal"
    )

    st.caption(
        f"Memória: {st.session_state.memoria:.12g}"
    )

# ==========================================
# CALCULADORA FINANCEIRA
# ==========================================

elif pagina == "Calculadora financeira":

    st.subheader("💰 Ferramentas financeiras")

    operacao = st.selectbox(
        "Escolha o cálculo",
        [
            "Desconto",
            "Acréscimo",
            "Juros simples",
            "Juros compostos",
            "Parcelamento sem juros",
            "Margem de lucro"
        ]
    )

    valor = st.number_input(
        "Valor inicial (R$)",
        min_value=0.0,
        step=10.0
    )

    if operacao in ["Desconto", "Acréscimo"]:

        taxa = st.number_input(
            "Porcentagem (%)",
            min_value=0.0,
            max_value=100.0
            if operacao == "Desconto"
            else 100000.0
        )

        if st.button("Calcular"):

            diferenca = valor * taxa / 100

            if operacao == "Desconto":
                total = valor - diferenca
            else:
                total = valor + diferenca

            st.metric(
                "Valor final",
                f"R$ {total:.2f}"
            )

            st.info(
                f"Variação: R$ {diferenca:.2f}"
            )

            registrar(
                operacao,
                f"R$ {total:.2f}"
            )

    elif operacao in [
        "Juros simples",
        "Juros compostos"
    ]:

        taxa = st.number_input(
            "Taxa mensal (%)",
            min_value=0.0,
            max_value=100.0
        )

        meses = st.number_input(
            "Quantidade de meses",
            min_value=1,
            max_value=600,
            step=1
        )

        if st.button("Calcular juros"):

            if operacao == "Juros simples":

                total = valor * (
                    1 + taxa / 100 * meses
                )

            else:

                total = valor * (
                    1 + taxa / 100
                ) ** meses

            st.metric(
                "Montante final",
                f"R$ {total:.2f}"
            )

            st.metric(
                "Total de juros",
                f"R$ {total - valor:.2f}"
            )

            registrar(
                operacao,
                f"R$ {total:.2f}"
            )

    elif operacao == "Parcelamento sem juros":

        parcelas = st.number_input(
            "Número de parcelas",
            min_value=1,
            max_value=120,
            step=1
        )

        if st.button("Calcular parcelas"):

            total = valor / parcelas

            st.metric(
                "Valor da parcela",
                f"R$ {total:.2f}"
            )

            registrar(
                "Parcelamento",
                f"{parcelas}x de R$ {total:.2f}"
            )

    elif operacao == "Margem de lucro":

        venda = st.number_input(
            "Preço de venda (R$)",
            min_value=0.0
        )

        if st.button("Calcular margem"):

            lucro = venda - valor

            margem = (
                lucro / venda * 100
                if venda > 0 else 0
            )

            st.metric(
                "Lucro",
                f"R$ {lucro:.2f}"
            )

            if venda > 0:

                st.metric(
                    "Margem de lucro",
                    f"{margem:.2f}%"
                )

                registrar(
                    "Margem de lucro",
                    f"{margem:.2f}%"
                )

            else:
                st.warning(
                    "Informe um preço de venda maior que zero."
                )

# ==========================================
# CALCULADORA LOGÍSTICA
# ==========================================

elif pagina == "Calculadora logística":

    st.subheader("🚚 Ferramentas logísticas")

    operacao = st.selectbox(
        "Escolha uma ferramenta",
        [
            "Cálculo de frete",
            "Volume em m³",
            "Peso cubado",
            "Ocupação de estoque",
            "Consumo de combustível",
            "Custo por unidade"
        ]
    )

    if operacao == "Cálculo de frete":

        distancia = st.number_input(
            "Distância (km)",
            min_value=0.0
        )

        custo_km = st.number_input(
            "Custo por km (R$)",
            min_value=0.0
        )

        adicional = st.number_input(
            "Pedágios e taxas (R$)",
            min_value=0.0
        )

        if st.button("Calcular frete"):

            total = distancia * custo_km + adicional

            st.metric(
                "Frete estimado",
                f"R$ {total:.2f}"
            )

            registrar(
                "Frete",
                f"R$ {total:.2f}"
            )

    elif operacao in [
        "Volume em m³",
        "Peso cubado"
    ]:

        comprimento = st.number_input(
            "Comprimento (cm)",
            min_value=0.0
        )

        largura = st.number_input(
            "Largura (cm)",
            min_value=0.0
        )

        altura = st.number_input(
            "Altura (cm)",
            min_value=0.0
        )

        quantidade = st.number_input(
            "Quantidade de volumes",
            min_value=1,
            step=1
        )

        if operacao == "Peso cubado":

            fator = st.number_input(
                "Fator de cubagem (kg/m³)",
                min_value=1.0,
                value=300.0
            )

            st.caption(
                "Confirme o fator utilizado "
                "pela transportadora."
            )

        if st.button("Calcular volume"):

            volume = (
                comprimento
                * largura
                * altura
                * quantidade
            ) / 1000000

            st.metric(
                "Volume total",
                f"{volume:.4f} m³"
            )

            registrar(
                "Volume",
                f"{volume:.4f} m³"
            )

            if operacao == "Peso cubado":

                peso = volume * fator

                st.metric(
                    "Peso cubado",
                    f"{peso:.2f} kg"
                )

                registrar(
                    "Peso cubado",
                    f"{peso:.2f} kg"
                )

    elif operacao == "Ocupação de estoque":

        capacidade = st.number_input(
            "Capacidade total",
            min_value=1,
            step=1
        )

        ocupado = st.number_input(
            "Posições ocupadas",
            min_value=0,
            step=1
        )

        if st.button("Calcular ocupação"):

            percentual = ocupado / capacidade * 100

            st.metric(
                "Ocupação",
                f"{percentual:.2f}%"
            )

            st.progress(
                min(percentual / 100, 1.0)
            )

            if percentual > 100:

                st.error(
                    "Capacidade excedida!"
                )

            else:

                st.success(
                    f"Posições livres: {capacidade - ocupado}"
                )

            registrar(
                "Ocupação de estoque",
                f"{percentual:.2f}%"
            )

    elif operacao == "Consumo de combustível":

        distancia = st.number_input(
            "Distância (km)",
            min_value=0.0
        )

        consumo = st.number_input(
            "Rendimento (km/l)",
            min_value=0.1,
            value=10.0
        )

        preco = st.number_input(
            "Preço do litro (R$)",
            min_value=0.0
        )

        if st.button("Calcular combustível"):

            litros = distancia / consumo

            total = litros * preco

            st.metric(
                "Combustível necessário",
                f"{litros:.2f} litros"
            )

            st.metric(
                "Custo estimado",
                f"R$ {total:.2f}"
            )

            registrar(
                "Combustível",
                f"R$ {total:.2f}"
            )

    elif operacao == "Custo por unidade":

        custo = st.number_input(
            "Custo total (R$)",
            min_value=0.0
        )

        quantidade = st.number_input(
            "Quantidade de produtos",
            min_value=1,
            step=1
        )

        if st.button("Calcular custo"):

            total = custo / quantidade

            st.metric(
                "Custo unitário",
                f"R$ {total:.2f}"
            )

            registrar(
                "Custo unitário",
                f"R$ {total:.2f}"
            )

# ==========================================
# CONVERSOR DE UNIDADES
# ==========================================

elif pagina == "Conversor de unidades":

    st.subheader("🔄 Conversor de unidades")

    categoria = st.selectbox(
        "Categoria",
        [
            "Peso",
            "Distância",
            "Temperatura",
            "Volume",
            "Tempo"
        ]
    )

    unidades = {
        "Peso": {
            "kg": 1,
            "g": 0.001,
            "mg": 0.000001,
            "tonelada": 1000,
            "libra": 0.45359237
        },
        "Distância": {
            "metro": 1,
            "km": 1000,
            "cm": 0.01,
            "mm": 0.001,
            "milha": 1609.344
        },
        "Volume": {
            "litro": 1,
            "ml": 0.001,
            "m³": 1000
        },
        "Tempo": {
            "segundo": 1,
            "minuto": 60,
            "hora": 3600,
            "dia": 86400
        }
    }

    valor = st.number_input(
        "Valor para converter",
        value=0.0
    )

    if categoria == "Temperatura":

        opcoes = ["Celsius", "Fahrenheit", "Kelvin"]

    else:

        opcoes = list(unidades[categoria].keys())

    col1, col2 = st.columns(2)

    origem = col1.selectbox(
        "De",
        opcoes
    )

    destino = col2.selectbox(
        "Para",
        opcoes,
        index=1
    )

    if st.button("Converter"):

        if categoria == "Temperatura":

            if origem == "Celsius":
                celsius = valor

            elif origem == "Fahrenheit":
                celsius = (valor - 32) * 5 / 9

            else:
                celsius = valor - 273.15

            if destino == "Celsius":
                resultado = celsius

            elif destino == "Fahrenheit":
                resultado = celsius * 9 / 5 + 32

            else:
                resultado = celsius + 273.15

        else:

            fatores = unidades[categoria]

            resultado = (
                valor * fatores[origem]
                / fatores[destino]
            )

        st.metric(
            "Resultado",
            f"{resultado:.8g} {destino}"
        )

        registrar(
            f"{valor} {origem}",
            f"{resultado:.8g} {destino}"
        )

# ==========================================
# HISTÓRICO COMPLETO
# ==========================================

elif pagina == "Histórico":

    st.subheader("📋 Histórico de cálculos")

    historico = st.session_state.historico

    st.metric(
        "Total de cálculos",
        len(historico)
    )

    if historico:

        for item in reversed(historico):

            st.info(item)

        arquivo = "\n".join(historico)

        st.download_button(
            "📥 Baixar histórico",
            data=arquivo.encode("utf-8"),
            file_name="historico_calculadora.txt",
            mime="text/plain",
            use_container_width=True
        )

        if st.button("🗑️ Limpar histórico"):

            st.session_state.historico = []
            st.rerun()

    else:

        st.info(
            "Nenhum cálculo realizado."
        )

# ==========================================
# RODAPÉ
# ==========================================

st.divider()

st.caption(
    "© 2026 Lucas Barbosa | Calculadora Pro 3.0"
)

st.caption(
    "Desenvolvido em Python e Streamlit"
)