def signature1(model):
    """_summary_

    Args:
        model (ModelUnit): A Python object of a Crop2ML model Unit

    Returns:
        str: name
    """
    name = model.name
    name = name.strip()
    name = name.replace(' ', '_').lower()

    return name

def signature2(model):
    """_summary_

    Args:
        model (ModelUnit): A Python object of a Crop2ML model Unit

    Returns:
        str: name
    """
    return signature2_from_name(model.name)


def signature2_from_name(name):
    n = name.strip()
    n = n.replace(' ', '_')
    n = n[0].upper() + n[1:]
    return n


def signature(model, format):
    """_summary_

    Args:
        model (ModelUnit): A Python object of a Crop2ML model Unit

    Returns:
        str: name
    """
    if format == "cs":
        return csharp_signature(model)
    if format in ("py", "r", "f90"):
        return signature1(model)
    else:
        return signature2(model)

def component_name(name, format):
    """Name of a model composition's component for *format*.

    The per-language choice belongs here, next to signature(), and not at the
    call site: the conversion pipeline is language independent and addresses
    targets through the TargetPlatform descriptor.
    """
    if format == "cs":
        return csharp_type_name(name)
    return signature2_from_name(name)


def csharp_type_name(name):
    """PascalCase for C# types; preserve the casing inside existing words."""
    import re
    words = re.split(r"[_\s-]+", name.strip())
    return "".join(word[:1].upper() + word[1:] for word in words if word)


def csharp_signature(model):
    return csharp_type_name(model.name)
