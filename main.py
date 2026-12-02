"""Calculadora científica de desktop com Tkinter e avaliação segura de expressões."""

from __future__ import annotations

import ast
import math
import re
import tkinter as tk
from tkinter import ttk


class ExpressionEvaluator:
    """Avalia apenas operações matemáticas explicitamente permitidas."""

    def __init__(self, degrees: bool = True) -> None:
        self.degrees = degrees

    def evaluate(self, source: str) -> float:
        source = source.replace("^", "**").replace("×", "*").replace("÷", "/")
        source = self._replace_factorials(source)
        try:
            tree = ast.parse(source, mode="eval")
        except SyntaxError as error:
            raise ValueError("Confira a expressão e os parênteses") from error
        result = self._visit(tree.body)
        if not math.isfinite(result):
            raise ValueError("Resultado fora do intervalo numérico")
        return result

    @staticmethod
    def _replace_factorials(source: str) -> str:
        pattern = re.compile(r"(\d+(?:\.\d+)?|\([^()]*\))!")
        previous = None
        while previous != source:
            previous = source
            source = pattern.sub(r"factorial(\1)", source)
        if "!" in source:
            raise ValueError("Use fatorial após um número ou parênteses")
        return source

    def _visit(self, node: ast.AST) -> float:
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return float(node.value)
        if isinstance(node, ast.Name):
            constants = {"pi": math.pi, "e": math.e}
            if node.id in constants:
                return constants[node.id]
            raise ValueError(f"Nome desconhecido: {node.id}")
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = self._visit(node.operand)
            return value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.BinOp):
            left, right = self._visit(node.left), self._visit(node.right)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                if right == 0:
                    raise ValueError("Não é possível dividir por zero")
                return left / right
            if isinstance(node.op, ast.Mod):
                if right == 0:
                    raise ValueError("Não é possível dividir por zero")
                return left % right
            if isinstance(node.op, ast.Pow):
                if abs(right) > 1000:
                    raise ValueError("Expoente muito grande")
                try:
                    return left**right
                except (OverflowError, ValueError) as error:
                    raise ValueError("Potência fora do intervalo numérico") from error
            raise ValueError("Operador não permitido")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords:
            if len(node.args) != 1:
                raise ValueError("Esta função aceita um argumento")
            value = self._visit(node.args[0])
            to_radians = math.radians if self.degrees else float
            from_radians = math.degrees if self.degrees else float
            functions = {
                "sin": lambda x: math.sin(to_radians(x)),
                "cos": lambda x: math.cos(to_radians(x)),
                "tan": lambda x: math.tan(to_radians(x)),
                "asin": lambda x: from_radians(math.asin(x)),
                "acos": lambda x: from_radians(math.acos(x)),
                "atan": lambda x: from_radians(math.atan(x)),
                "sqrt": math.sqrt,
                "log": math.log10,
                "ln": math.log,
                "abs": abs,
                "exp": math.exp,
                "factorial": self._factorial,
            }
            function = functions.get(node.func.id)
            if function is None:
                raise ValueError(f"Função desconhecida: {node.func.id}")
            try:
                return float(function(value))
            except (ValueError, OverflowError) as error:
                raise ValueError("Valor fora do domínio da função") from error
        raise ValueError("Expressão não permitida")

    @staticmethod
    def _factorial(value: float) -> int:
        if not value.is_integer() or value < 0 or value > 170:
            raise ValueError("Fatorial aceita inteiros de 0 a 170")
        return math.factorial(int(value))


class ScientificCalculator(tk.Tk):
    BG = "#0b1220"
    PANEL = "#111c2e"
    KEY = "#1b2940"
    FUNCTION = "#172943"
    BLUE = "#4778e8"
    TEXT = "#eef3ff"
    MUTED = "#8b9bb5"

    def __init__(self) -> None:
        super().__init__()
        self.title("Calculadora Científica")
        self.geometry("520x680")
        self.minsize(390, 560)
        self.configure(bg=self.BG)
        self.expression = tk.StringVar()
        self.result = tk.StringVar(value="0")
        self.status = tk.StringVar(value="Pronta para calcular")
        self.angle_mode = tk.StringVar(value="Graus")
        self.just_calculated = False
        self.last_result = "0"
        self.evaluator = ExpressionEvaluator()
        self._build()
        self.bind("<Return>", lambda _event: self.calculate())
        self.bind("<KP_Enter>", lambda _event: self.calculate())
        self.bind("<Escape>", lambda _event: self.clear())
        self.bind("<BackSpace>", lambda _event: self.backspace())
        self.bind("<Key>", self._on_key)

    def _build(self) -> None:
        shell = tk.Frame(self, bg=self.BG, padx=22, pady=20)
        shell.pack(fill="both", expand=True)
        top = tk.Frame(shell, bg=self.BG)
        top.pack(fill="x", pady=(0, 16))
        heading = tk.Frame(top, bg=self.BG)
        heading.pack(side="left")
        tk.Label(heading, text="FERRAMENTA DE CÁLCULO", bg=self.BG, fg=self.MUTED,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")
        tk.Label(heading, text="Calculadora científica", bg=self.BG, fg=self.TEXT,
                 font=("Segoe UI", 19, "bold")).pack(anchor="w", pady=(3, 0))
        mode = ttk.Combobox(top, textvariable=self.angle_mode, values=("Graus", "Radianos"),
                            state="readonly", width=10)
        mode.pack(side="right", anchor="s")
        mode.bind("<<ComboboxSelected>>", self._set_angle_mode)

        display = tk.Frame(shell, bg=self.PANEL, padx=18, pady=15,
                           highlightthickness=1, highlightbackground="#2b3c57")
        display.pack(fill="x", pady=(0, 15))
        self.expression_label = tk.Label(display, textvariable=self.expression, bg=self.PANEL,
                                         fg=self.MUTED, anchor="e", font=("Consolas", 13),
                                         wraplength=450, justify="right", height=2)
        self.expression_label.pack(fill="x")
        tk.Label(display, textvariable=self.result, bg=self.PANEL, fg=self.TEXT,
                 anchor="e", font=("Consolas", 32, "bold"), wraplength=450,
                 justify="right").pack(fill="x", pady=(4, 0))
        tk.Label(shell, textvariable=self.status, bg=self.BG, fg=self.MUTED,
                 anchor="w", font=("Segoe UI", 9)).pack(fill="x", pady=(0, 8))

        grid = tk.Frame(shell, bg=self.BG)
        grid.pack(fill="both", expand=True)
        for column in range(5):
            grid.columnconfigure(column, weight=1, uniform="key")
        for row in range(8):
            grid.rowconfigure(row, weight=1, uniform="key")

        keys = [
            [("sin", "sin("), ("cos", "cos("), ("tan", "tan("), ("sin⁻¹", "asin("), ("cos⁻¹", "acos(")],
            [("√", "sqrt("), ("log", "log("), ("ln", "ln("), ("|x|", "abs("), ("n!", "!")],
            [("π", "pi"), ("e", "e"), ("x²", "^2"), ("xʸ", "^") , ("(", "(")],
            [(" ) ", ")"), ("7", "7"), ("8", "8"), ("9", "9"), ("÷", "/")],
            [("mod", "%"), ("4", "4"), ("5", "5"), ("6", "6"), ("×", "*")],
            [("eˣ", "exp("), ("1", "1"), ("2", "2"), ("3", "3"), ("−", "-")],
        ]
        # A compact 7-row layout leaves room for clear, zero and calculate controls.
        for row, row_keys in enumerate(keys):
            for column, (label, value) in enumerate(row_keys):
                style = "function" if row < 3 or label in {"mod", "eˣ"} else "normal"
                if label in {"÷", "×", "−"}:
                    style = "operator"
                self._button(grid, label.strip(), lambda v=value: self.insert(v), row, column, style)

        bottom = tk.Frame(grid, bg=self.BG)
        bottom.grid(row=6, column=0, columnspan=5, sticky="nsew", pady=(4, 0))
        for column in range(5):
            bottom.columnconfigure(column, weight=1, uniform="bottom")
        self._button(bottom, "AC", self.clear, 0, 0, "utility")
        self._button(bottom, "⌫", self.backspace, 0, 1, "utility")
        self._button(bottom, "±", self.toggle_sign, 0, 2, "utility")
        self._button(bottom, "0", lambda: self.insert("0"), 0, 3, "normal")
        self._button(bottom, ".", lambda: self.insert("."), 0, 4, "normal")
        self._button(grid, "Calcular   ↵", self.calculate, 7, 0, "equals", colspan=5)
        grid.rowconfigure(6, weight=1)
        grid.rowconfigure(7, weight=1)

    def _button(self, parent: tk.Widget, label: str, command, row: int, column: int,
                style: str, colspan: int = 1) -> None:
        colors = {
            "normal": (self.KEY, self.TEXT), "function": (self.FUNCTION, "#a9c5ff"),
            "operator": ("#20375a", "#b6d0ff"), "utility": ("#332b3c", "#ffc2c2"),
            "equals": (self.BLUE, "white"),
        }
        background, foreground = colors[style]
        button = tk.Button(parent, text=label, command=command, bg=background, fg=foreground,
                           activebackground="#304462", activeforeground="white",
                           relief="flat", bd=0, cursor="hand2",
                           font=("Segoe UI", 11 if style == "function" else 13, "bold"),
                           padx=3, pady=7)
        button.grid(row=row, column=column, columnspan=colspan, sticky="nsew", padx=3, pady=3)

    def _set_angle_mode(self, _event=None) -> None:
        self.evaluator.degrees = self.angle_mode.get() == "Graus"
        self.status.set(f"Modo de ângulo: {self.angle_mode.get().lower()}")

    def insert(self, value: str) -> None:
        starts_new = value[:1].isdigit() or value in {".", "pi", "e", "sin(", "cos(", "tan(", "sqrt(", "log(", "ln(", "abs(", "exp("}
        if self.just_calculated:
            self.expression.set("" if starts_new else self.last_result)
        self.just_calculated = False
        current = self.expression.get()
        if value == "^2":
            self.expression.set(current + "^2")
        elif value == "!":
            self.expression.set(current + "!")
        else:
            self.expression.set(current + value)
        self.result.set("0")
        self.status.set("Pronta para calcular")

    def calculate(self) -> None:
        source = self.expression.get().strip()
        if not source:
            return
        try:
            value = self.evaluator.evaluate(source)
            if value == 0:
                value = 0.0
            formatted = f"{value:.12g}"
            self.result.set(formatted)
            self.expression.set(source + " = " + formatted)
            self.status.set("Cálculo concluído")
            self.last_result = formatted
            self.just_calculated = True
        except (ValueError, ZeroDivisionError) as error:
            self.result.set("Erro")
            self.status.set(str(error))
            self.just_calculated = False

    def clear(self) -> None:
        self.expression.set("")
        self.result.set("0")
        self.status.set("Pronta para calcular")
        self.just_calculated = False
        self.last_result = "0"

    def backspace(self) -> None:
        if self.just_calculated:
            self.clear()
            return
        self.expression.set(self.expression.get()[:-1])
        self.result.set("0")

    def toggle_sign(self) -> None:
        source = self.expression.get()
        if self.just_calculated:
            source = self.last_result
        if source:
            if source.startswith("-(") and source.endswith(")"):
                source = source[2:-1]
            else:
                source = f"-({source})"
        else:
            source = "-"
        self.expression.set(source)
        self.result.set("0")
        self.just_calculated = False

    def _on_key(self, event: tk.Event) -> None:
        if event.keysym in {"Return", "KP_Enter", "Escape", "BackSpace"}:
            return
        if event.char and event.char in "0123456789.+-*/%^!()":
            self.insert(event.char)


if __name__ == "__main__":
    ScientificCalculator().mainloop()
