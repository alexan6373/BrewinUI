from intbase import InterpreterBase, ErrorType
from brewparse import parse_program

# Class that handles lexical scoping
class Environment:
    def __init__(self):
        self.frames = []

    def enter_func(self):
        self.frames.append([{}])

    def exit_func(self):
        self.frames.pop()

    def enter_block(self):
        self.frames[-1].append({})

    def exit_block(self):
        self.frames[-1].pop()

    def define(self, name, value):
        inner = self.frames[-1][-1]
        if name in inner:
            return False
        inner[name] = value
        return True

    def get(self, name):
        for block in reversed(self.frames[-1]):
            if name in block:
                return block[name]
        return None

# Special type for strings, user functions, lambdas and exceptions
class String():
    def __init__(self, val):
        self.val = val
    
class UserFunction():
    def __init__(self, name):
        self.func_name = name

class LambdaFunction():
    def __init__(self, args, body, closure):
        self.args = args
        self.body = body
        self.closure = closure

class BrewinException(Exception):
    def __init__(self, text):
        self.exception = text

# Main interpreter class
class Interpreter(InterpreterBase):
    def __init__(self, console_output = True, inp = None, trace_output = False):
        super().__init__(console_output, inp)
        self.user_funcs = {}
        self.binary_ops = {"+", "-", "*", "/"}
        self.comparision_ops = {"==", "!=", "<", "<=", ">", ">="}
        self.list_ops = {"car", "cdr", "cons", "append", "length"}

    def run(self, program):
        print(type(program))
        self.env = Environment()
        ast = parse_program(program)
        functions = ast.get("functions")

        # Define functions
        for function in functions:
            function_name = function.get("name")
            function_args = function.get("args")
            function_body = function.get("body")
            num_args = len(function_args)

            if (function_name, num_args) in self.user_funcs:
                super().error(ErrorType.NAME_ERROR, "Duplicate function definition. Functions are overloaded by arity.")
            
            user_func_args = []
            for argument in function.get("args"):
                if argument.get("name") in user_func_args:
                    super().error(ErrorType.NAME_ERROR, "Duplicate formal parameter name in function definition.")
                user_func_args.append(argument.get("name"))

            self.user_funcs[(function_name, num_args)] = {"args": function_args, "body": function_body}

        # Checks if zero argument main main exists
        if ("main", 0) not in self.user_funcs:
            super().error(ErrorType.NAME_ERROR, "Zero argument main not defined.")

        # Evaluate main
        self.env.enter_func()
        try:
            self.eval_expr(self.user_funcs[("main", 0)].get("body"))    
        except BrewinException as error:
            super().error(ErrorType.FAULT_ERROR, f"Uncaught exception {error.exception}")
        finally:
            self.env.exit_func()
        
    def eval_binary_operator(self, name, left, right):
        match name:
            case "+":
                return left + right
            case "-":
                return left - right
            case "*":
                return left * right
            case "/":
                if right == 0:
                    raise BrewinException("div-by-zero")
                return left // right

    def eval_comparison(self, name, left, right):
        match name:
            case "==":
                return left == right
            case "!=":
                return left != right
            case "<":
                return left < right
            case "<=":
                return left <= right
            case ">":
                return left > right
            case ">=":
                return left >= right

    def eval_car(self, function_args):
        lst = function_args[0]
        if len(lst) == 0:
            super().error(ErrorType.FAULT_ERROR, "car only works on non-empty lists.")
        return(lst[0])

    def eval_cdr(self, function_args):
        lst = function_args[0]
        if len(lst) == 0:
            super().error(ErrorType.FAULT_ERROR, "cdr only works on non-empty lists.")
        return(lst[1:])

    def eval_cons(self, function_args):
        if type(function_args[1]) != list:
            super().error(ErrorType.TYPE_ERROR, f"2nd argument of cons must be list.")
        return [function_args[0]] + function_args[1]

    def eval_append(self, function_args):
        if type(function_args[0]) != list or type(function_args[1]) != list:
            super().error(ErrorType.TYPE_ERROR, "append takes two lists as arguments.")
        return function_args[0] + function_args[1]

    def eval_length(self, function_args):
        return len(function_args[0])

    def eval_binary_op(self, function_name, function_args):
        if len(function_args) != 2:
            super().error(ErrorType.NAME_ERROR, f"{function_name} takes two arguments.")

        left, right = function_args[0], function_args[1]
        
        if type(left) != type(right):
            super().error(ErrorType.TYPE_ERROR, f"Variable types must match for binary operations.")      

        if function_name != "+" and type(left) is String:
            super().error(ErrorType.TYPE_ERROR, f"{function_name} not defined for strings.")

        if type(left) is int:
            return self.eval_binary_operator(function_name, left, right)

        if type(left) is String:
            return String(self.eval_binary_operator(function_name, left.val, right.val)) 
            
        super().error(ErrorType.TYPE_ERROR, "Binary operators take only strings or integers.")


    def eval_comparison_op(self, function_name, function_args):
        if len(function_args) != 2:
            super().error(ErrorType.NAME_ERROR, f"{function_name} takes two arguments.")

        left, right = function_args[0], function_args[1]

        if type(left) != type(right):
            super().error(ErrorType.TYPE_ERROR, "Variable types must match for comparison operations.")
        
        if function_name in ["==", "!="]:
            if type(left) in [list, UserFunction, LambdaFunction]:
                super().error(ErrorType.TYPE_ERROR, "!= and == cannot be used for lists, user functions or lambdas.")

        if function_name in ["<", "<=", ">", ">="]:
            if type(left) not in [String, int]:
                super().error(ErrorType.TYPE_ERROR, "<, <=, >, >= only for string and integers.")

        if type(left) is String:
            result = self.eval_comparison(function_name, left.val, right.val)
        else:
            result = self.eval_comparison(function_name, left, right)
        return result

    def eval_list_op(self, function_name, function_args):
        if function_name in ["car", "cdr", "length"]:
            if len(function_args) != 1:
                super().error(ErrorType.NAME_ERROR, f"{function_name} takes one argument.")
            if type(function_args[0]) != list:
                super().error(ErrorType.TYPE_ERROR, f"{function_name} only accepts lists") 

        if function_name in ["cons", "append"] and len(function_args) != 2:
            super().error(ErrorType.NAME_ERROR, f"{function_name} takes two arguments.")

        if function_name in ["car", "cdr"] and len(function_args[0]) == 0:
            super().error(ErrorType.FAULT_ERROR, f"Cannot do {function_name} on empty list.")

        match function_name:
            case "car":
                return self.eval_car(function_args)
            case "cdr":
                return self.eval_cdr(function_args)
            case "cons":
                return self.eval_cons(function_args)
            case "append":
                return self.eval_append(function_args)
            case "length":
                return self.eval_length(function_args)

    def format_value(self, expression):
        if type(expression) == bool:
            return "#t" if expression else "#f"
        elif type(expression) == String:
            return expression.val
        else:
            return str(expression)

    def format_list(self, expression):
        result = "{"
        for i in range(len(expression)):
            curr_expr = expression[i]
            if type(curr_expr) == list:
                result += self.format_list(curr_expr)
            else:
                result += self.format_value(curr_expr)
            result += " " if i < len(expression) - 1 else ""
        result += "}"
        return result

    def eval_print(self, function_args):
        result = ""
        for argument in function_args:
            result += self.format_list(argument) if type(argument) == list else self.format_value(argument)
        super().output(result)
        return True

    def eval_inputi(self, function_args):
        if len(function_args) >= 2:
            super().error(ErrorType.NAME_ERROR, "inputi takes 0 or 1 argument(s).")

        if len(function_args) == 1:
            input_prompt = function_args[0]
            super().output(self.format_value(input_prompt))
        
        try:
            input = int((super().get_input()))
        except:
            input = 0
        
        return input

    def eval_inputs(self, function_args):
        if len(function_args) >= 2:
            super().error(ErrorType.NAME_ERROR, "inputs takes 0 or 1 argument(s).")

        if len(function_args) == 1:
            input_prompt = function_args[0]
            super().output(self.format_value(input_prompt))
        
        return String(super().get_input())

    def eval_user_func(self, function_name, function_args):
        num_args = len(function_args)
        if (function_name, num_args) not in self.user_funcs:
            super().error(ErrorType.NAME_ERROR, f"Function {function_name} with arity {num_args} is not defined.")
        function = self.user_funcs[(function_name, num_args)]
        parameter_list = function["args"]
        function_body = function["body"]

        if num_args != len(parameter_list):
            super().error(ErrorType.NAME_ERROR,  f"{function_name} requires {num_args} arguments but {len(parameter_list)} were provided.")

        self.env.enter_func()
        try:
            for i in range(len(function_args)):
                self.env.define(parameter_list[i].get("name"), function_args[i])
            result = self.eval_expr(function_body)
        finally:
            self.env.exit_func()
        return result
    
    def eval_func(self, function_name, function_args):
        match function_name:
            case _ if function_name in self.binary_ops:
                return self.eval_binary_op(function_name, function_args)
            case _ if function_name in self.comparision_ops:
                return self.eval_comparison_op(function_name, function_args)
            case _ if function_name in self.list_ops:
                return self.eval_list_op(function_name, function_args)
            case "print":
                return self.eval_print(function_args)
            case "inputi":
                return self.eval_inputi(function_args)
            case "inputs":
                return self.eval_inputs(function_args)
            case _ if (function_name, len(function_args)) in self.user_funcs:
                return self.eval_user_func(function_name, function_args)
        
        super().error(ErrorType.NAME_ERROR, f"Function {function_name} not defined.")

    def eval_lambda_func(self, lambda_func, function_args):
        num_args = len(function_args)
        parameter_list = lambda_func.args
        function_body = lambda_func.body
        closure = lambda_func.closure

        if num_args != len(parameter_list):
            super().error(ErrorType.NAME_ERROR, f"Lambda takes {num_args} arguments but {len(parameter_list)} were provided.")

        self.env.enter_func()
        try:
            for block in closure:
                self.env.enter_block()
                for name, value in block.items():
                    self.env.define(name, value)
            
            self.env.enter_block()
            for i in range(len(function_args)):
                self.env.define(parameter_list[i].get("name"), function_args[i])

            result = self.eval_expr(function_body)
        finally:
            self.env.exit_func()
        return result

    def eval_if(self, if_expr):
        condition = self.eval_expr(if_expr.get("cond"))

        if type(condition) != bool:
            super().error(ErrorType.TYPE_ERROR, "if statement condition must be a boolean")

        return self.eval_expr(if_expr.get("then_expr")) if condition else self.eval_expr(if_expr.get("else_expr"))

    def eval_not(self, not_expr):
        value = self.eval_expr(not_expr.get("op1"))

        if type(value) != bool:
            super().error(ErrorType.TYPE_ERROR, "not statement argument must be a boolean")

        return False if value else True

    def eval_qname(self, qname_expr):
        variable_name = qname_expr.get("name")
        value = self.env.get(variable_name)
        if value is not None:
            return value
        if variable_name in [name for (name, _) in self.user_funcs]:
            return UserFunction(variable_name)

        super().error(ErrorType.NAME_ERROR, f"Variable {variable_name} is not defined")

    def eval_fcall(self, fcall_expr):
        evaluated_args = []
        for arg in fcall_expr.get("args"):
            evaluated_arg = self.eval_expr(arg)
            evaluated_args.append(evaluated_arg)

        call_target = None
        
        if fcall_expr.get("fn").elem_type == "qname":
            call_target = fcall_expr.get("fn").get("name")
            value = self.env.get(call_target)
            if value is not None:
                call_target = value
        else:
            call_target = self.eval_expr(fcall_expr.get("fn"))

            if type(call_target) != UserFunction and type(call_target) != LambdaFunction:
                super().error(ErrorType.TYPE_ERROR, f"Evaluated call must be a user function or a lambda function.")

        if type(call_target) == UserFunction:
            return self.eval_user_func(call_target.func_name, evaluated_args)
        elif type(call_target) == str:
            return self.eval_func(call_target, evaluated_args)
        elif type(call_target) == LambdaFunction:
            return self.eval_lambda_func(call_target, evaluated_args)
        else:
            super().error(ErrorType.TYPE_ERROR, f"{call_target} is not callable")

    def eval_lambda(self, lambda_expr):
        lambda_formals = []
        
        for formal_arg in lambda_expr.get("formals"):
            if formal_arg.get("name") in lambda_formals:
                super().error(ErrorType.NAME_ERROR, "Duplicate lambda formal names.")
            lambda_formals.append(formal_arg.get("name"))

        # Need to make copies because otherwise, its a reference to a shared scope
        closure = [block.copy() for block in self.env.frames[-1]]
        return LambdaFunction(lambda_expr.get("formals"), lambda_expr.get("body"), closure)

    def eval_seq(self, seq_expr):
        self.env.enter_block()
        try:
            for variable in seq_expr.get("vars"):
                variable_name = variable.get("name")
                value = self.eval_expr(variable.get("val"))

                # Define variables and prevent redefinition
                if not self.env.define(variable_name, value):
                    super().error(ErrorType.NAME_ERROR, f"Variable {variable_name} is already defined.")

            # Evaluate each expression in the seq node
            result = None
            for expression in seq_expr.get("exprs"):
                result = self.eval_expr(expression)
        finally:
            self.env.exit_block()
        
        return result
    
    def generate_lists(self, generator_lists):
        if len(generator_lists) == 0:
            return [[]]

        result = []
        rest = self.generate_lists(generator_lists[1:])
        for element in generator_lists[0]:
            for x in rest:
                result.append([element] + x)
        return result

    def eval_comp(self, comp_expr):
        comp_func = comp_expr.get("fn")
        generator_vars = []
        for x in comp_expr.get("generators"):
            if x.get("name") in generator_vars:
                super().error(ErrorType.NAME_ERROR, "Duplicate generator variable names.")
            generator_vars.append(x.get("name"))
                
        generator_lists = []
        for generator in comp_expr.get("generators"):
            val = self.eval_expr(generator.get("val"))
            if type(val) is not list:
                super().error(ErrorType.TYPE_ERROR, "Generators must be lists.")
            generator_lists.append(val)

        lists = self.generate_lists(generator_lists)
        result = []
        guards = comp_expr.get("guards")
        
        for list_of_vals in lists:
            self.env.enter_block()
            try:
                for i in range(len(generator_vars)):
                    self.env.define(generator_vars[i], list_of_vals[i])

                all_guards_met = True
                for guard in guards:
                    condition = self.eval_expr(guard)
                        
                    if type(condition) is not bool:
                        super().error(ErrorType.TYPE_ERROR, "Guard condition must be boolean")
                    
                    if not condition:
                        all_guards_met = False
                        break
                
                if all_guards_met:
                    val = self.eval_expr(comp_func)
                    result.append(val)
            finally:
                self.env.exit_block()
        
        return result

    def eval_list(self, list_expr):
        list_exprs = list_expr.get("elements")
        result = []
        for x in list_exprs:
            expression = self.eval_expr(x)
            result.append(expression)
        return result

    def eval_try(self, try_expr):
        try:
            val = self.eval_expr(try_expr.get("body"))
            return val
        except BrewinException as error:
            for catch_block in try_expr.get("catchers"):
                if error.exception == catch_block.get("tag"):
                    return self.eval_expr(catch_block.get("body"))
            raise

    def eval_catch(self, catch_expr):
        return self.eval_expr(catch_expr.get("body"))

    def eval_throw(self, throw_expr):
        error = self.eval_expr(throw_expr.get("val"))
        if type(error) is not String:
            super().error(ErrorType.TYPE_ERROR, "Throw values must be string")
        
        raise BrewinException(error.val)
    
    def eval_expr(self, expr):
        element_type = expr.elem_type
        match element_type:
            case "int":
                return expr.get("val")
            case "string":
                return String(expr.get("val"))
            case "bool":
                return expr.get("val")
            case "if":
                return self.eval_if(expr.dict)
            case "not":
                return self.eval_not(expr.dict)
            case "qname":
                return self.eval_qname(expr)            
            case "fcall":
                return self.eval_fcall(expr)
            case "lambda":
                return self.eval_lambda(expr)
            case "seq":
                return self.eval_seq(expr)
            case "comp":
                return self.eval_comp(expr)
            case "list":
                return self.eval_list(expr)
            case "try":
                return self.eval_try(expr)
            case "catch":
                return self.eval_catch(expr)
            case "throw":
                return self.eval_throw(expr)