import re

# tokenizer
def tokenize(expr):
    token_spec = r'\s*(<->|->|and|or|not|True|False|\(|\)|[a-zA-Z]+)'
    return re.findall(token_spec, expr)

# parser 
class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def consume(self):
        tok = self.peek()
        self.pos += 1
        return tok

    # Grammar:
    # expr := equiv
    # equiv := impl (<-> impl)*
    # impl := or_expr (-> or_expr)*
    # or_expr := and_expr (or and_expr)*
    # and_expr := not_expr (and not_expr)*
    # not_expr := not not_expr | atom
    # atom := VAR | (expr)

    def parse(self):
        return self.parse_equiv()

    def parse_equiv(self):
        node = self.parse_impl()
        while self.peek() == '<->':
            self.consume()
            right = self.parse_impl()
            node = ('iff', node, right)
        return node

    def parse_impl(self):
        node = self.parse_or()
        while self.peek() == '->':
            self.consume()
            right = self.parse_or()
            node = ('imp', node, right)
        return node

    def parse_or(self):
        node = self.parse_and()
        while self.peek() == 'or':
            self.consume()
            right = self.parse_and()
            node = ('or', node, right)
        return node

    def parse_and(self):
        node = self.parse_not()
        while self.peek() == 'and':
            self.consume()
            right = self.parse_not()
            node = ('and', node, right)
        return node

    def parse_not(self):
        if self.peek() == 'not':
            self.consume()
            return ('not', self.parse_not())
        return self.parse_atom()

    def parse_atom(self):
        tok = self.peek()

        if tok == '(':
            self.consume()
            node = self.parse()
            if self.consume() != ')':
                raise ValueError("Missing closing parenthesis")
            return node

        elif tok == "True":
            self.consume()
            return ('const', True)

        elif tok == "False":
            self.consume()
            return ('const', False)

        elif re.match(r'[a-zA-Z]', tok):
            self.consume()
            return ('var', tok)
        
        
        raise ValueError(f"Unexpected token: {tok}")


# evaluator 
def evaluate_ast(node, assignment):
    kind = node[0]
    
    if kind == 'const':
        return node[1]

    if kind == 'var':
        return assignment[node[1]]

    if kind == 'not':
        return not evaluate_ast(node[1], assignment)

    if kind == 'and':
        return evaluate_ast(node[1], assignment) and evaluate_ast(node[2], assignment)

    if kind == 'or':
        return evaluate_ast(node[1], assignment) or evaluate_ast(node[2], assignment)

    if kind == 'imp':
        return (not evaluate_ast(node[1], assignment)) or evaluate_ast(node[2], assignment)

    if kind == 'iff':
        return evaluate_ast(node[1], assignment) == evaluate_ast(node[2], assignment)

    raise ValueError("Invalid AST node")
    


# variable extraction
def get_variables(tokens):
    keywords = {"and", "or", "not", "->", "<->", "(", ")", "True", "False"}
    return sorted(set(t for t in tokens if t not in keywords))

# assignment generation
def generate_assignments(variables):
    result = []

    def backtrack(i, current):
        if i == len(variables):
            result.append(current.copy())
            return

        var = variables[i]

        current[var] = False
        backtrack(i + 1, current)

        current[var] = True
        backtrack(i + 1, current)

    backtrack(0, {})
    return result


# dnf construction 
def make_clause(variables, assignment):
    parts = []
    for v in variables:
        parts.append(v if assignment[v] else f"not {v}")
    return "(" + " and ".join(parts) + ")"


def to_dnf(expr):
    tokens = tokenize(expr)
    parser = Parser(tokens)
    ast = parser.parse()

    variables = get_variables(tokens)
    assignments = generate_assignments(variables)

    clauses = []

    for a in assignments:
        if evaluate_ast(ast, a):
            clauses.append(make_clause(variables, a))

    if not clauses:
        return "False"
    if len(clauses) == len(assignments):
        return "True"

    return " or ".join(clauses)


def to_dnf_verbose(expr):
    print("\noriginal expr:", expr)
    tokens = tokenize(expr)
    print("\ntokens:", tokens)
    parser = Parser(tokens)
    ast = parser.parse()
    print("\nast:", ast)

    variables = get_variables(tokens)
    print("\nvariables:", variables)
    
    assignments = generate_assignments(variables)
    print("\nassignments:", assignments)
    print()
    
    clauses = []

    for a in assignments:
        if evaluate_ast(ast, a):
            clauses.append(make_clause(variables, a))
            print("clause:", make_clause(variables, a))

    if not clauses:
        return "False"
    if len(clauses) == len(assignments):
        return "True"


    print("\nresult:", " or ".join(clauses))
    return " or ".join(clauses)



# equivalence check
def are_equivalent(expr1, expr2):
    #print(to_dnf(expr1))
    #print(to_dnf(expr2))
    return to_dnf(expr1) == to_dnf(expr2)

def test(expr1, expr2, expected, test_name):
    if(are_equivalent(expr1, expr2) == expected):
        if(expected == 1):
            print("PASSED", to_dnf(expr1), "==", to_dnf(expr2), "|", test_name)
        else:
            print("PASSED", to_dnf(expr1), "!=", to_dnf(expr2), "|", test_name)
        return 0
    else:
        print("FAILED", to_dnf(expr1), "!=", to_dnf(expr2), "|", test_name)
        return 1

def test_all():
    counter = 0
    counter += test("not(not(p))", "p", 1, "Double Negation") 
    counter += test("p and p", "p", 1, "Idem AND") 
    counter += test("p or p", "p", 1, "Idem OR") 
    counter += test("p and True", "p", 1, "Identity AND") 
    counter += test("p or False", "p", 1, "Idem OR") 
    counter += test("p and False", "False", 1, "Annihilation AND") 
    counter += test("p or True", "True", 1, "Annihilaiton OR") 
    counter += test("p and (not(p) or q)", "p and q", 1, "Reduction 1") 
    counter += test("p or (not(p) and q)", "p or q", 1, "Reduction 2") 



    counter += test("(p and q) -> p", "not(p and q) or p", 1, "Tautologies") 
    counter += test("(p and q) or p", "(p or q) and p", 1, "Absorption")
    counter += test("p", "q", 0, "Different Vars")
    counter += test("p and q", "p", 0, "Different Statements")
    counter += test("p and q", "q and p", 1, "Commutivity AND")
    counter += test("p or q", "q or p", 1, "Commutivity OR")
    counter += test("(p and (q and r))", "((p and q) and r)", 1, "Associativity AND")
    counter += test("(p or (q or r))", "((p or q) or r)", 1, "Associativity OR")
    counter += test("p and (q or r)", "(p and q) or (p and r)", 1, "Distribution 1")
    counter += test("p or (q and r)", "(p or q) and (p or r)", 1, "Distribution 2")
    counter += test("not (p and q)", "(not p) or (not q)", 1, "DeMorgan 1")
    counter += test("not (p or q)", "(not p) and (not q)", 1, "DeMorgan 2")
    counter += test("not (p and q)", "(not p) and (not q)", 0, "DeMorgan Fail 1")
    counter += test("not (p or q)", "(not p) or (not q)", 0, "DeMorgan Fail 2")
    
    counter += test("p -> q", "(not p) or q", 1, "Implication")
    counter += test("p -> q", "p and q", 0, "Implication Fail")
    
    counter += test("p -> q", "not(q) -> not(p)", 1, "Contraposition")
    counter += test("p -> (q -> r)", "(p and q) -> r", 1, "Exportation")
    counter += test("p <-> (p and q)", "p -> q", 1, "Knights Rule")
    counter += test("p <-> (p or q)", "q -> p", 1, "Knaves")

    
    counter += test("p or (not p)", "True", 1, "Taut 1")
    counter += test("p and (not p)", "False", 1, "Contra 1")
    counter += test("p", "True", 0, "Taut Fail")

    counter += test("p or q", "p and q", 0, "Sanity Check Fail 1")
    counter += test("(p and (q or r))", "(p and q) or r", 0, "Sanity Check Fail 2")
    counter += test("p -> q", "q -> p", 0, "Sanity Check Fail 3")
    counter += test("(p or (q and r))", "((p or q) and r)", 0, "Sanity Check Fail 4")
    
    counter += test("p -> (q and r)", "(p -> q) and (p -> r)", 1, "Cond Dist 1")
    counter += test("(p or q) -> r)", "(p -> r) and (q -> r)", 1, "Cond Dist 2")
    counter += test("p -> (q or r)", "(p -> q) or (p -> r)", 1, "Cond Dist 3")
    counter += test("(p and q) -> r)", "(p -> r) or (q -> r)", 1, "Cond Dist 4")
    
    counter += test("p <-> q", "(p -> q) and (q -> p)", 1, "Bicond 1")
    counter += test("p <-> q", "(p and q) or (not(q) and not(p))", 1, "Bicond 2")
    counter += test("p <-> q", "not(p) <-> not(q)", 1, "Bicond 3")


    counter += test("not(p -> q)", "p and not q", 1, "Negated Implication")

    counter += test("p -> q", "not q -> not p", 1, "Contraposition")

    counter += test("p -> (q -> r)", "(p and q) -> r", 1, "Exportation")

    counter += test("p -> (q and r)", "(p -> q) and (p -> r)", 1, "Cond Dist AND")
    counter += test("p -> (q or r)", "(p -> q) or (p -> r)", 1, "Cond Dist OR")
    counter += test("(p or q) -> r", "(p -> r) and (q -> r)", 1, "Cond Dist Antecedent OR")
    counter += test("(p and q) -> r", "(p -> r) or (q -> r)", 1, "Cond Dist Antecedent AND")

    counter += test("p and (p -> q)", "p and q", 1, "Cond Reduction 1")
    counter += test("not q and (p -> q)", "not q and not p", 1, "Cond Reduction 2")

    counter += test("p -> False", "not p", 1, "Cond Identity 1")
    counter += test("True -> p", "p", 1, "Cond Identity 2")
    counter += test("p <-> False", "not p", 1, "Cond Identity 3")
    counter += test("p <-> True", "p", 1, "Cond Identity 4")

    counter += test("p -> True", "True", 1, "Cond Annihilation 1")
    counter += test("False -> p", "True", 1, "Cond Annihilation 2")

    counter += test("p <-> q", "(p -> q) and (q -> p)", 1, "Biconditional Definition 1")
    counter += test("p <-> q", "(p and q) or (not p and not q)", 1, "Biconditional Definition 2")

    counter += test("not(p <-> q)", "(not p <-> q)", 1, "Bicond Negation 1")
    counter += test("not(p <-> q)", "(p <-> not q)", 1, "Bicond Negation 2")

    counter += test("p <-> q", "q <-> p", 1, "Bicond Commutation")
    counter += test("p <-> (q <-> r)", "(p <-> q) <-> r", 1, "Bicond Association")

    counter += test("p <-> (p and q)", "p -> q", 1, "Knight Rule")
    counter += test("p <-> (p or q)", "q -> p", 1, "Knave Rule")

    counter += test("(p <-> q) and p", "(p <-> q) and q", 1, "Bicond Substitution")

    counter += test("p", "not(not(p))", 1, "Double Negation")

    counter += test("p and q", "q and p", 1, "Commutation AND")
    counter += test("p or q", "q or p", 1, "Commutation OR")

    counter += test("p and (q and r)", "(p and q) and r", 1, "Association AND")
    counter += test("p or (q or r)", "(p or q) or r", 1, "Association OR")

    counter += test("not(p and q)", "not p or not q", 1, "DeMorgan AND")
    counter += test("not(p or q)", "not p and not q", 1, "DeMorgan OR")

    counter += test("p and (q or r)", "(p and q) or (p and r)", 1, "Distribution AND over OR")
    counter += test("p or (q and r)", "(p or q) and (p or r)", 1, "Distribution OR over AND")

    counter += test("p and p", "p", 1, "Idempotence AND")
    counter += test("p or p", "p", 1, "Idempotence OR")

    counter += test("p and not p", "False", 1, "Complement AND")
    counter += test("p or not p", "True", 1, "Complement OR")

    counter += test("p and True", "p", 1, "Identity AND")
    counter += test("p or False", "p", 1, "Identity OR")

    counter += test("p and False", "False", 1, "Annihilation AND")
    counter += test("p or True", "True", 1, "Annihilation OR")

    counter += test("not False", "True", 1, "Inverse 1")
    counter += test("not True", "False", 1, "Inverse 2")

    counter += test("p and (not p or q)", "p and q", 1, "Reduction AND")
    counter += test("p or (not p and q)", "p or q", 1, "Reduction OR")
    
    counter += test("p and q", "q and p", 1, "TEST")



    if(counter != 0):
        print("TEST FAILURE, MODEL DOESN'T WORK") 
    else: 
        print("ALL TESTS PASSED") 

    
# EDIT ME  
if __name__ == "__main__":

    
    #test_all()

    #to_dnf_verbose("not(q) -> not(p)")
    to_dnf_verbose("p -> q")
    #print(are_equivalent("p -> q", "not(q) -> not(p)"))


    
    #expr1 = "not (p and q)"
    #expr2 = "(not p) and (not q)"

    #if(are_equivalent(expr1, expr2)):
        #print("\nEquivalent.")
    #else:
        #print("\nNot equivalent.")
        
