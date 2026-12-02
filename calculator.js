(() => {
  const expressionView = document.querySelector('#expression');
  const resultView = document.querySelector('#result');
  const angleMode = document.querySelector('#angle-mode');
  let expression = '';
  let justCalculated = false;

  const functions = new Set(['sin', 'cos', 'tan', 'asin', 'acos', 'atan', 'sqrt', 'log', 'ln', 'abs', 'exp']);
  const isDigit = (char) => char >= '0' && char <= '9';

  function tokenize(source) {
    const tokens = [];
    let i = 0;
    while (i < source.length) {
      const char = source[i];
      if (/\s/.test(char)) { i += 1; continue; }
      const number = source.slice(i).match(/^(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?/i);
      if (number) { tokens.push({ type: 'number', value: Number(number[0]) }); i += number[0].length; continue; }
      const word = source.slice(i).match(/^[a-z]+/i);
      if (word) {
        const name = word[0].toLowerCase();
        if (name === 'pi') tokens.push({ type: 'number', value: Math.PI });
        else if (name === 'e') tokens.push({ type: 'number', value: Math.E });
        else if (functions.has(name)) tokens.push({ type: 'function', value: name });
        else throw new Error(`Nome desconhecido: ${name}`);
        i += word[0].length; continue;
      }
      if ('+-*/%^!()'.includes(char)) { tokens.push({ type: char, value: char }); i += 1; continue; }
      throw new Error(`Caractere inválido: ${char}`);
    }
    return tokens;
  }

  function parse(source) {
    const tokens = tokenize(source);
    let index = 0;
    const peek = () => tokens[index];
    const take = (type) => {
      if (peek()?.type !== type) throw new Error('Expressão incompleta');
      return tokens[index++];
    };

    function expressionNode() {
      let value = term();
      while (peek()?.type === '+' || peek()?.type === '-') {
        const operator = tokens[index++].type;
        const right = term();
        value = operator === '+' ? value + right : value - right;
      }
      return value;
    }
    function term() {
      let value = unary();
      while (['*', '/', '%'].includes(peek()?.type)) {
        const operator = tokens[index++].type;
        const right = unary();
        if ((operator === '/' || operator === '%') && right === 0) throw new Error('Não é possível dividir por zero');
        value = operator === '*' ? value * right : operator === '/' ? value / right : value % right;
      }
      return value;
    }
    function unary() {
      if (peek()?.type === '+') { index++; return unary(); }
      if (peek()?.type === '-') { index++; return -unary(); }
      return power();
    }
    function power() {
      const base = postfix();
      if (peek()?.type === '^') { index++; return base ** unary(); }
      return base;
    }
    function postfix() {
      let value = primary();
      while (peek()?.type === '!') { index++; value = factorial(value); }
      return value;
    }
    function primary() {
      const token = peek();
      if (!token) throw new Error('Digite uma expressão');
      if (token.type === 'number') { index++; return token.value; }
      if (token.type === '(') {
        index++;
        const value = expressionNode();
        take(')');
        return value;
      }
      if (token.type === 'function') {
        index++;
        take('(');
        const argument = expressionNode();
        take(')');
        return applyFunction(token.value, argument);
      }
      throw new Error('Confira a expressão e os parênteses');
    }

    const value = expressionNode();
    if (index !== tokens.length) throw new Error('Confira a expressão e os parênteses');
    if (!Number.isFinite(value)) throw new Error('Resultado fora do intervalo numérico');
    return value;
  }

  function factorial(value) {
    if (!Number.isInteger(value) || value < 0 || value > 170) throw new Error('Fatorial aceita inteiros de 0 a 170');
    let result = 1;
    for (let n = 2; n <= value; n++) result *= n;
    return result;
  }

  function applyFunction(name, value) {
    const toRadians = (n) => angleMode.value === 'deg' ? n * Math.PI / 180 : n;
    const fromRadians = (n) => angleMode.value === 'deg' ? n * 180 / Math.PI : n;
    const result = {
      sin: () => Math.sin(toRadians(value)), cos: () => Math.cos(toRadians(value)),
      tan: () => Math.tan(toRadians(value)), asin: () => fromRadians(Math.asin(value)),
      acos: () => fromRadians(Math.acos(value)), atan: () => fromRadians(Math.atan(value)),
      sqrt: () => Math.sqrt(value), log: () => Math.log10(value), ln: () => Math.log(value),
      abs: () => Math.abs(value), exp: () => Math.exp(value),
    }[name]();
    if (!Number.isFinite(result)) throw new Error('Valor fora do domínio da função');
    return result;
  }

  function format(value) {
    if (Object.is(value, -0)) value = 0;
    return Number(value.toPrecision(12)).toLocaleString('pt-BR', { maximumFractionDigits: 10, useGrouping: false });
  }

  function render() {
    expressionView.textContent = expression || '\u00a0';
  }

  function insert(value) {
    if (justCalculated && /^(?:[0-9.]|pi|e|sin|cos|tan|sqrt|log|ln|abs|exp)/.test(value)) expression = '';
    justCalculated = false;
    expression += value;
    resultView.textContent = '0';
    render();
  }

  function toggleSign() {
    if (!expression) { expression = '-'; }
    else if (expression.startsWith('-(') && expression.endsWith(')')) expression = expression.slice(2, -1);
    else if (justCalculated) expression = `-(${expression})`;
    else expression = `-(${expression})`;
    justCalculated = false;
    resultView.textContent = '0';
    render();
  }

  function calculate() {
    try {
      if (!expression.trim()) return;
      const value = parse(expression);
      expressionView.textContent = `${expression} =`;
      resultView.textContent = format(value);
      expression = String(value);
      justCalculated = true;
    } catch (error) {
      resultView.textContent = error.message;
      justCalculated = false;
    }
  }

  document.querySelector('.keys').addEventListener('click', (event) => {
    const button = event.target.closest('button');
    if (!button) return;
    if (button.dataset.insert !== undefined) insert(button.dataset.insert);
    if (button.dataset.action === 'clear') {
      expression = ''; resultView.textContent = '0'; justCalculated = false; render();
    }
    if (button.dataset.action === 'backspace') {
      expression = expression.slice(0, -1); resultView.textContent = '0'; justCalculated = false; render();
    }
    if (button.dataset.action === 'sign') toggleSign();
    if (button.dataset.action === 'calculate') calculate();
  });

  document.addEventListener('keydown', (event) => {
    if (event.key === 'Enter' || event.key === '=') { event.preventDefault(); calculate(); }
    else if (event.key === 'Escape') { expression = ''; resultView.textContent = '0'; justCalculated = false; render(); }
    else if (event.key === 'Backspace') { expression = expression.slice(0, -1); justCalculated = false; resultView.textContent = '0'; render(); }
    else if (/^[0-9.+\-*/%^!()]$/.test(event.key)) insert(event.key);
  });
})();
