
"""Python baseline implementations and C++ subprocess bridge."""
from __future__ import annotations
import subprocess, os, math, re

def infix_to_postfix(expr: str):
    """Shunting-yard baseline; O(T) time and O(T) auxiliary space."""
    tokens = re.findall(r'\d+(?:\.\d+)?|[A-Za-z_]\w*|[()+\-*/^]', expr.replace(" ", ""))
    out, ops = [], []
    prec = {'+':1,'-':1,'*':2,'/':2,'^':3,'u-':4}
    right = {'^','u-'}
    functions = {'sin','cos','tan','log','sqrt','abs'}
    expect = True
    for token in tokens:
        if re.fullmatch(r'\d+(?:\.\d+)?', token):
            out.append(token); expect=False
        elif re.fullmatch(r'[A-Za-z_]\w*', token):
            if token in functions:
                ops.append(token)
            else:
                out.append(token); expect=False
        elif token == '(':
            ops.append(token); expect=True
        elif token == ')':
            while ops and ops[-1] != '(':
                out.append(ops.pop())
            if not ops: raise ValueError("Mismatched parentheses")
            ops.pop()
            if ops and ops[-1] in functions: out.append(ops.pop())
            expect=False
        else:
            op = 'u-' if token == '-' and expect else token
            if expect and op != 'u-': raise ValueError("Operator without left operand")
            while ops and ops[-1] != '(' and (prec.get(ops[-1],0)>prec[op] or (prec.get(ops[-1],0)==prec[op] and op not in right)):
                out.append(ops.pop())
            ops.append(op); expect=True
    if expect and tokens: raise ValueError("Expression ends with operator")
    while ops:
        if ops[-1]=='(': raise ValueError("Mismatched parentheses")
        out.append(ops.pop())
    return out

def evaluate_python(expr: str, variables=None):
    """Pure-Python Shunting-yard evaluation used as the mandatory comparison baseline."""
    variables = variables or {}
    stack=[]
    for token in infix_to_postfix(expr):
        if token == 'u-':
            if not stack: raise ValueError("Missing operand")
            stack[-1] = -stack[-1]
        elif token in ('+','-','*','/','^'):
            if len(stack)<2: raise ValueError("Missing operand")
            b,a=stack.pop(),stack.pop()
            if token=='+': stack.append(a+b)
            elif token=='-': stack.append(a-b)
            elif token=='*': stack.append(a*b)
            elif token=='/':
                if b==0: raise ZeroDivisionError("Division by zero")
                stack.append(a/b)
            else: stack.append(a**b)
        elif token in ('sin','cos','tan','log','sqrt','abs'):
            if not stack: raise ValueError("Missing function argument")
            x=stack.pop()
            stack.append({'sin':math.sin,'cos':math.cos,'tan':math.tan,'log':math.log,'sqrt':math.sqrt,'abs':abs}[token](x))
        else:
            try: stack.append(float(token))
            except ValueError:
                if token not in variables: raise ValueError(f"Unknown variable: {token}")
                stack.append(float(variables[token]))
    if len(stack)!=1: raise ValueError("Invalid expression")
    return stack[0]

class Core:
    def __init__(self, executable):
        self.proc = subprocess.Popen([executable], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, text=True, bufsize=1)
    @staticmethod
    def hx(s): return s.encode('utf-8').hex()
    @staticmethod
    def unhx(s): return bytes.fromhex(s).decode('utf-8')
    def request(self, command):
        if self.proc.poll() is not None: raise RuntimeError("C++ core is not running")
        self.proc.stdin.write(command + "\n"); self.proc.stdin.flush()
        response=self.proc.stdout.readline().rstrip("\n")
        if response.startswith("ERR "):
            raise RuntimeError(self.unhx(response[4:]))
        return response
    def set_text(self, s): self.request("SET "+self.hx(s))
    def get_text(self): return self.unhx(self.request("GET"))
    def insert(self, p, s): self.request(f"INSERT {p} {self.hx(s)}")
    def delete(self, p, n): self.request(f"DELETE {p} {n}")
    def edit(self, p, n, replacement):
        """Record a replacement as one undoable operation; p/n are UTF-8 byte offsets."""
        self.request(f"EDIT {p} {n} {self.hx(replacement)}")
    def undo(self): return self.request("UNDO") == "1"
    def redo(self): return self.request("REDO") == "1"
    def replace(self, a, b): return int(self.request(f"REPLACE {self.hx(a)} {self.hx(b)}"))
    def brackets(self, s):
        r=self.request("BRACKETS "+self.hx(s)).split(" ",1)
        return r[0]=="1", self.unhx(r[1])
    def calc(self, expr, variables=None):
        payload = "-" if not variables else ";".join(f"{k}={v}" for k,v in variables.items())
        return float(self.request("CALC "+self.hx(expr)+" "+payload))
    def postfix(self, expr): return self.unhx(self.request("POSTFIX "+self.hx(expr)))
    def close(self):
        if self.proc.poll() is None:
            try:
                self.proc.stdin.write("QUIT\\n")
                self.proc.stdin.flush()
                self.proc.wait(timeout=3)
            except (BrokenPipeError, subprocess.TimeoutExpired):
                self.proc.kill()
                self.proc.wait()
        for stream in (self.proc.stdin, self.proc.stdout, self.proc.stderr):
            if stream is not None and not stream.closed:
                stream.close()
