""" Model Description and Model Unit.

"""


def model_package(identifier, declared=None):
    """The Crop2ML package a model belongs to, as a dotted namespace.

    Reading rule for the ``package`` attribute of ModelUnit.dtd and
    ModelComposition.dtd: *declared* when the document states it, and
    otherwise *identifier* with its last dotted segment removed, which is
    what every reader did before the attribute existed. A package published
    without the attribute therefore keeps exactly its former meaning.

    The split alone is ambiguous as soon as the namespace has more than one
    segment: "STICS.ET.Penman.NetRadiation" may come from the package
    "STICS.ET" or from "STICS.ET.Penman", and nothing in the identifier
    says which. That is why the attribute exists, and why a package holding
    several compositions should state it.

    On a ``<Model>`` reference inside a composition the same notion is
    spelled ``package``, with ``package_name`` as its former spelling;
    ``model_package_of`` reads both, and ``topology`` treats them
    alike -- either one names the package the referenced model is resolved
    from, by importing a module of that name and reading its
    ``crop2mlpath``. ``package_name`` is kept only for documents written
    before ``package`` existed and is to be dropped in a later Crop2ML
    version, leaving ``package`` as the only spelling.
    """
    if declared:
        return declared
    identifier = identifier or ""
    return identifier.rsplit(".", 1)[0] if "." in identifier else identifier


def model_package_of(model):
    """``model_package`` for any parsed Crop2ML model object.

    Takes a ModelUnit, a ModelComposition, or a ``<Model>`` reference inside
    a composition, and answers the one question with the one rule. The three
    differ only in spelling, so the differences are absorbed here rather
    than in three functions a caller could pick wrongly:

    - the identifier is ``modelid`` on a unit and on a reference, and ``id``
      on a composition root;
    - the declared package is ``package``, or its former spelling
      ``package_name``, which only a reference carries and which is to be
      dropped in a later Crop2ML version.
    """
    declared = getattr(model, "package", None) \
        or getattr(model, "package_name", None)
    identifier = getattr(model, "modelid", None) or getattr(model, "id", "")
    return model_package(identifier, declared)


class ModelDefinition:
    """
    """
    def __init__(self, kwds):
        self._attributes = kwds
        for k, v in kwds.items():
            self.__setattr__(k,v)

    def __repr__(self):
        return str(self._attributes)


class ModelUnit(ModelDefinition):
    """ 
    Formal description of a Model Unit. 
    
    """

    def __init__(self, kwds):
        ModelDefinition.__init__(self, kwds)
        self.description = None
        self.inputs = []
        self.outputs = []
        self.function=[]
        self.initialization=[]
        self.algorithms = []
        self.parametersets = {}
        self.testsets = []
        self.path=None

    def add_description(self, description):
        """ TODO """
        self.description = description
    
    @property
    def states(self):
        st=[]
        stname = []
        for n in self.inputs:
            if "variablecategory" in dir(n) and n.variablecategory=="state":
                st.append(n)
                stname.append(n.name)
        for m in self.outputs:
            if "variablecategory" in dir(m) and m.variablecategory=="state" and m.name not in stname:
                st.append(m)
        return st

    @property
    def rates(self):
        rt=[]
        rtname = []
        for n in self.inputs:
            if "variablecategory" in dir(n) and n.variablecategory=="rate":
                rt.append(n)
                rtname.append(n.name)
        for m in self.outputs:
            if "variablecategory" in dir(m) and m.variablecategory=="rate" and m.name not in rtname:
                rt.append(m)
        return rt

    @property
    def auxiliary(self):
        au=[]
        auname = []
        for n in self.inputs:
            if "variablecategory" in dir(n) and n.variablecategory=="auxiliary":
                au.append(n)
                auname.append(n.name)
        for m in self.outputs:
            if "variablecategory" in dir(m) and m.variablecategory=="auxiliary" and m.name not in auname:
                au.append(m)
        return au

    @property
    def exogenous(self):
        ex=[]
        exname = []
        for n in self.inputs:
            if "variablecategory" in dir(n) and n.variablecategory=="exogenous":
                ex.append(n)
                exname.append(n.name)
        for m in self.outputs:
            if "variablecategory" in dir(m) and m.variablecategory=="exogenous" and m.name not in exname:
                ex.append(m)
        return ex

    @property
    def parameters(self):
        pa=[]
        for n in self.inputs:
            if "parametercategory" in dir(n):
                pa.append(n)
        return pa

    def __repr__(self):
        return 'ModelUnit'
