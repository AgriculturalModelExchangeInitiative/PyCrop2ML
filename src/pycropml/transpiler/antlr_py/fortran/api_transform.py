# coding: utf8
##########################################

# inspired from pseudo-python

from __future__ import absolute_import
from __future__ import print_function
from pycropml.transpiler.antlr_py.fortran.builtin_typed_api import builtin_type_check
from pycropml.transpiler.errors import PseudoCythonTypeCheckError
from pycropml.transpiler.pseudo_tree import  Node
from datetime import datetime

class Standard:
    '''
    Standard classes should respond to expand and to return
    valid nodes on expand
    '''
    pass

class StandardCall(Standard):
    '''
    converts to a standard call of the given namespace and function
    '''
    def __init__(self, namespace, function, expander=None):
        self.namespace = namespace
        self.function  = function
        self.expander = expander

    def expand(self, args):
        if not self.expander:
            q = builtin_type_check(self.namespace, self.function, args[0], args)[-1]
            return {'type': 'standard_call', 'namespace': self.namespace, 'function': self.function, 'args': args[0], 'pseudo_type': q}
        else:
            return self.expander(self.namespace, self.function, args)


class StandardCallAttrib(Standard):
    '''
    converts to a standard call of the given namespace and function
    '''
    def __init__(self, namespace, function, expander=None):
        self.namespace = namespace
        self.function  = function
        self.expander = expander

    def expand(self, args=[]):
        if not self.expander:
            q = builtin_type_check(self.namespace, self.function, args[0], args=[])[-1]
            return {'type': 'standard_call', 'namespace': self.namespace, 'function': self.function, 'args': [], 'pseudo_type': q}
        else:
            return self.expander(self.namespace, self.function, args)
class StandardMethodCall(Standard):
    '''
    converts to a method call of the same class
    '''
    def __init__(self, type, message, default=None, expander=None):
        self.type = type
        self.message = message
        self.default = default
        self.expander = expander

    def expand(self, args):
        if self.default and len(args) - 1 in self.default:
            args += self.default[len(args) - 1]
        if not self.expander:
            q = builtin_type_check(self.type, self.message, args[0], args=args[0])[-1]
            return {'type': 'standard_method_call', 'receiver': args[0][0], 'message': self.message, 'args': [], 'pseudo_type': q}
        else:
            return self.expander(self.type, self.message, args)


class StandardSwapper(Standard):
    def __init__(self, type, message):
        self.type = type
        self.message = message

    def expand(self, args):
        if len(args) < 2:
            raise PseudoCythonTypeCheckError('%s expects more args' % self.message)
        q = builtin_type_check(self.type, self.message, args[1], [args[0]])[-1]
        return {'type': 'standard_method_call', 'receiver': args[1], 'args': [args[0]], 'message': self.message, 'pseudo_type': q}

def int_expander(type, message, args):
    return len_expander(type, message, args)

def float_expander(type, message, args):
    return len_expander(type, message, args)

def len_expander(type, message, args):
    receiver_type = args[0][0]['pseudo_type']
    if isinstance(receiver_type, list):
        a = receiver_type[0]
    else:
        a = receiver_type
    # print(a, message, args[0], args[1:])
    # input(0)
    if message == 'len' and 'special' in args[0]: # len(sys.argv)
        return {'type': 'standard_call', 'namespace': 'system', 'function': 'arg_count', 'args': [], 'pseudo_type': 'Int'}
    else:
        q = builtin_type_check(a, message, args[0], args[1:])
        if a =="str" and message =="float" and args[0][0]["value"]==b"nan":
            return {"type":'notAnumber', 'value' : 'nan', 'pseudo_type':'float'}
        else: 
            return {'type': 'standard_method_call', 'receiver':args[0][0], 'args': [], 'message': message, 'pseudo_type': q[-1]}

def min_expander(type, message, args):
    if len(args[0])==1:
        return {'type': 'standard_call', 'namespace': 'system', 'function': 'min', 'args': args, 'pseudo_type': args[0][0]["pseudo_type"][1]}
    else:
        for i in range(len(args[0])-1):
            if args[0][i]["pseudo_type"]!=args[0][i+1]["pseudo_type"]:
                pseudo = "float"
                break
            else: pseudo = args[0][i]["pseudo_type"]
        return {'type': 'standard_call', 'namespace': 'system', 'function': 'min', 'args': args[0], 'pseudo_type': pseudo}
        
def max_expander(type, message, args):
    if len(args[0])==1:
        return {'type': 'standard_call', 'namespace': 'system', 'function': 'max', 'args': args, 'pseudo_type': args[0][0]["pseudo_type"][1]}
    else:
        for i in range(len(args[0])-1):
            if args[0][i]["pseudo_type"]!=args[0][i+1]["pseudo_type"]:
                pseudo = "float"
                break
            else: pseudo = args[0][i]["pseudo_type"]
        return {'type': 'standard_call', 'namespace': 'system', 'function': 'max', 'args': args[0], 'pseudo_type':pseudo}
  
def abs_expander(type, message, args):
    # args is the call's argument groups, as for min/max/len: args[0] is the
    # list of actual arguments.  abs takes exactly one, a scalar.
    actual = args[0]
    pseudo_type = actual[0]["pseudo_type"]
    if isinstance(pseudo_type, list):
        pseudo_type = pseudo_type[0]
    return {'type': 'standard_call', 'namespace': 'system', 'function': 'abs',
            'args': actual, 'pseudo_type': pseudo_type}

def datetime_expander(type, message, args):
    if len(args)==3:
        a = datetime(eval(args[0]["value"]),eval(args[1]["value"]),eval(args[2]["value"]) )
    elif len(args)==4:
        a = datetime(eval(args[0]["value"]),eval(args[1]["value"]),eval(args[2]["value"]),eval(args[3]["value"]) )
    elif len(args)==5:
        a = datetime(eval(args[0]["value"]),eval(args[1]["value"]),eval(args[2]["value"]),eval(args[3]["value"]),eval(args[4]["value"]) )
    elif len(args)==6:
        a = datetime(eval(args[0]["value"]),eval(args[1]["value"]),eval(args[2]["value"]),eval(args[3]["value"]),eval(args[4]["value"]),eval(args[5]["value"]) )
    else: raise PseudoCythonTypeCheckError('datetime expects 3, 4, 5 or 6 args')
    
    return {'type': 'standard_call', 'namespace': 'datetime', 'function': 'datetime', 'args': args, 'pseudo_type': 'datetime'}

def array_expander(type, message, args):
    return {'type': 'standard_call', 'namespace': 'numpy', 'array': 'array', 'args': args, 'pseudo_type': 'array'}

def copy_expander(type, message, args):
    return {'type': 'standard_call', 'namespace': 'system', 'function':'copy', 'args': args[0], 'pseudo_type': args[0]["pseudo_type"]}


def pow_expander(type, message, args):
    x1 = args[0]["pseudo_type"]
    x2 = args[1]["pseudo_type"]
    if x1=="int" and x2=="int" : 
        if "value" in dir(args[1]):
            val = -(int(args[1]["value"]["value"])) if args[1]["type"]=="unary_op" else args[1]["value"] 
            if int(val)<0:
                q="float"
            else:
                q="int"
        else:
            if args[1]["pseudo_type"]=="int": q = "int"
            else: q="float"
    else:
        q="float"

    return {'type': 'standard_call', 'namespace': 'system', 'function': 'pow', 'args': args, 'pseudo_type':q}

def modulo_expander(type, message, args):
    return {'type': 'standard_call', 'namespace': 'system', 'function': 'modulo', 'args': args, 'pseudo_type':"int"}

def integr_expander(type, message, args):
    
    if isinstance(args[0]["pseudo_type"], list) and isinstance(args[1]["pseudo_type"] ,list):
        if args[1]["pseudo_type"][1] != args[0]["pseudo_type"][1]:
            raise PseudoCythonTypeCheckError('wrong usage of %s integr')
            
    if isinstance(args[0]["pseudo_type"], list) and not isinstance(args[1]["pseudo_type"] ,list):
        if args[1]["pseudo_type"] != args[0]["pseudo_type"][1]:
            raise PseudoCythonTypeCheckError('wrong usage of %s integr')
            
    return {'type': 'standard_call', 'namespace': 'system', 'function': 'integr', 'args': args, 'pseudo_type':args[0]["pseudo_type"]}

def any_expander(type, message, args) :
    return {'type': 'standard_method_call',
      'receiver': args[0][0]["left"],
      'message': 'contains?',
      'args': [args[0][0]["right"]],
      'pseudo_type': 'bool'} 

def all_expander(type, message, args) :
    return {'type': 'standard_method_call',
      'receiver': args[0][0]["left"],
      'message': 'not contains?',
      'args': [args[0][0]["right"]],
      'pseudo_type': 'bool'} 


def indice_expander(type, message, args):
    return {'type': 'standard_method_call',
      'receiver': args[0][0],
      'message': 'index',
      'args': [args[0][1]],
      'pseudo_type': 'int'}

def add_expander(type, message, args):
    return {'type': 'ExprStatNode',
     'expr': {'type': 'standard_method_call',
      'receiver': args[0],
      'message': 'append',
      'args': [args[1]],
      'pseudo_type': ['list', args[1]["pseudo_type"]]}}

def str_index_expander(type, message, args):
        return {'type': 'standard_method_call',
      'receiver': args[0][1],
      'message': 'index',
      'args': [args[0][0]],
      'pseudo_type': 'int'}

SYSTEM_API = {

        'list_sub':
                    {'indice': StandardMethodCall('list', 'indice', expander=indice_expander),
                    'add': StandardMethodCall('list', 'add', expander=add_expander)
                    }
}

FUNCTION_API = {
        'any' :     StandardMethodCall('list', 'any', expander=any_expander),
        'all' :     StandardMethodCall('list', 'all', expander=all_expander),
        'sum' :     StandardMethodCall('list', 'sum'),
        'str':      StandardCall('global', 'to_string'),
        'min':      StandardCall('global', 'min', expander=min_expander),
        'max':      StandardCall('global', 'max', expander=max_expander),
        'amax1':      StandardCall('global', 'max', expander=max_expander),
        'amin1':      StandardCall('global', 'max', expander=min_expander),
        'abs':      StandardCall('global', 'abs', expander = abs_expander),
        'size':      StandardMethodCall('list', 'len', expander=len_expander),
        'int':      StandardMethodCall('float', 'int', expander=int_expander),
        'nint':      StandardMethodCall('float', 'int', expander=int_expander),
        'index':      StandardMethodCall('str', 'index', expander=str_index_expander),
        'float':    StandardMethodCall('int', 'float', expander=float_expander),
        # Fortran spells the float cast REAL/DBLE/SNGL; CyML spells it float().
        # Without these, `cyml -c` hands REAL(...) back as an unknown function.
        'real':     StandardMethodCall('int', 'float', expander=float_expander),
        'dble':     StandardMethodCall('int', 'float', expander=float_expander),
        'sngl':     StandardMethodCall('int', 'float', expander=float_expander),
        'pow':      StandardCall('global', 'pow', expander = pow_expander), 
        'alog': StandardCall('math', 'ln'),
        'log':{
                1:      StandardCall('math', 'ln'),
                2:      StandardCall('math', 'log')
            },
        'sin':      StandardCall('math', 'sin'),
        'cos':      StandardCall('math', 'cos'),
        'tan':      StandardCall('math', 'tan'),
        'acos':     StandardCall('math', 'acos'),
        'asin':     StandardCall('math', 'asin'),
        'atan':     StandardCall('math', 'atan'),
        'sqrt':     StandardCall('math', 'sqrt'),
        'ceiling':  StandardCall('math', 'ceil'),
        'exp':      StandardCall('math', 'exp'),
        'round':      StandardCall('System', 'round'),
    
}

METHOD_API = {
    'str': {
        'split':      StandardMethodCall('str', 'split'),
        'join':       StandardSwapper('str', 'join'),
        'upper':      StandardMethodCall('str', 'upper'),
        'lower':      StandardMethodCall('str', 'lower'),
        'title':      StandardMethodCall('str', 'title'),
        'center':     StandardMethodCall('str', 'center', default={1: [{'type': 'str', 'value': ' ', 'pseudo_type': 'str'}]}),
        'find':      {
            1:        StandardMethodCall('str', 'find'),
            2:        StandardMethodCall('str', 'find_from')
        }
    },
    'list': {
        'sum':      StandardMethodCall('list', 'sum'),
        'Contains':      StandardMethodCall('List', 'contains?'),
        'insert':   {
            1:      StandardMethodCall('List', 'insert'),
            2:      StandardMethodCall('List', 'insert_at')
        },
        'remove':   StandardMethodCall('List', 'remove'),
        'AddRange':   StandardMethodCall('List', 'extend'),
        'map':      StandardMethodCall('List', 'map'),
        'filter':   StandardMethodCall('List', 'filter'),
        'copy':     StandardMethodCall('List', 'copy'),
        'IndexOf':    StandardMethodCall('List', 'index')
    },

    'dict': {
        'keys':     StandardMethodCall('dict', 'keys'),
        'values':   StandardMethodCall('dict', 'values'),
        'get':    StandardMethodCall('dict', 'get'),
        '[]':       StandardMethodCall('dict', 'getitem'),
        '[]=':      StandardMethodCall('dict', 'setitem')
    },

    'datetime': {
        'year':     StandardCallAttrib('datetime', 'year'),
        'month':     StandardCallAttrib('datetime', 'month'),
        'day':     StandardCallAttrib('datetime', 'day'),
        'hour':     StandardCallAttrib('datetime', 'hour'),
        'minute':     StandardCallAttrib('datetime', 'minute'),
        'second':     StandardCallAttrib('datetime', 'second')

    },

    'array': {
            'append':   StandardMethodCall('array', 'append')
    },

    'tuple': {
    }
}

PROPERTY_API = {
    
    "List":{
        "Count": StandardMethodCall("List", "len",default={1: [{'type': 'str', 'value': ' ', 'pseudo_type': 'str'}]}, expander=len_expander)
    }
}

CONSTANT_API = {
      'Math':{
              
              'PI':{'type':'constant', 'library':'math', 'pseudo_type':'double', 'name':'PI'}
              
              }  
        }

OPERATOR_API = {
    'List':  {
        '+':    'concat',
        '*':    'repeat'
    },
    'str': {
        '+':    'concat',
        '*':    'repeat',
        '%':    'c_format'
    }
}

