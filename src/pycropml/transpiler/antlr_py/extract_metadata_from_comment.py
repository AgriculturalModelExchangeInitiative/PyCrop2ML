# inspired from http://csharphelper.com/blog/2015/10/extract-comments-from-a-c-file-in-c/

"""
    information extraction over structured documentation or comments

"""
import os
import re

from pycropml.composition import ModelComposition
from pycropml.modelunit import ModelUnit
from pycropml.description import Description
from pycropml.inout import Input, Output
from pycropml.parameterset import Parameterset
from pycropml.checking import Testset

# Return a file's comments.
def ExtractComments(filename, c_st_single, c_st_multi, c_end_multi):
    # If a language has no block comment style, be sure that the default c_st_multi and c_end_multi will never be met.
    if os.path.isfile(filename):
        with open(filename, 'r',  encoding='utf-8') as file:
            all_text = file.read()
    else: all_text = filename
    comments = "";
    while (len(all_text) > 0):
        single_line_pos = all_text.find(c_st_single)
        multi_line_pos = all_text.find(c_st_multi)
        if (single_line_pos < 0) and multi_line_pos <0 : break
        if (single_line_pos < 0) : single_line_pos = len(all_text)
        if (multi_line_pos < 0): multi_line_pos = len(all_text)
        if (single_line_pos < multi_line_pos):
            end_pos = all_text.find("\n", single_line_pos +1);
            if end_pos<0 :
                comments += all_text[single_line_pos:] + "\r\n"
                all_text = ""            
            else:
                comments += all_text[single_line_pos: end_pos] +"\r\n"
                all_text = all_text[end_pos + 1:]          
        else:
            end_pos = all_text.find(c_end_multi, multi_line_pos + 1)
            if (end_pos < 0):
                comments += all_text[multi_line_pos:] + "\r\n"
                all_text = ""
            else:
                comments += all_text[multi_line_pos : end_pos+2] + "\r\n";
                all_text = all_text[end_pos + 1:]
    return comments

#pattern_attr_val = r"(\*\*?\s*(?P<attribute>\w+)\s*:\s*(?P<value>[\-\(\)\w+\s:,ï\[\]\\_\./\'\*]*))"
pattern_attr_val = r"(\*\*?\s*(?P<attribute>\w+)\s*:\s*(?P<value>.*))"

def ensure_text(v):
    if isinstance(v, bytes):
        return v.decode("utf-8")
    return v

def _search_group(pattern, text, group=1, flags=0, default=None):
    """Return match.group(group) or default if no match."""
    m = re.search(pattern, text, flags)
    return m.group(group) if m else default

import json
def parse_default(val):
    if isinstance(val, str):
        s = val.strip()
        if s.startswith("[") and s.endswith("]"):
            try:
                return json.loads(s)
            except json.JSONDecodeError:
                return val
    return val

def _find_section(text, section_name):
    """
    Return the raw body of a section like '- inputs:' up to next top-level '- <something>:'
    Works even if the section is last.
    """
    # top-level section markers: start of line then '-' then name then ':'
    # allow optional comment prefixes like //, #, !, * and spaces
    pat = rf"(?im)^[ \t*/#!-]*-\s*{re.escape(section_name)}\s*:\s*(.*?)(?=^[ \t*/#!-]*-\s*\w+\s*:|\Z)"
    m = re.search(pat, text, flags=re.DOTALL)
    return m.group(1) if m else None

def _split_named_items(section_body):
    """
    Split a section body into chunks per '* name: ...'
    Returns list of (name, body_after_name).
    """
    if not section_body:
        return []

    # Normalize line endings
    section_body = section_body.replace("\r\n", "\n").replace("\r", "\n")

    # Find all occurrences of '* name: X' with their spans
    item_pat = re.compile(r"(?im)^[ \t*/#!-]*\*\s*name\s*:\s*(?P<name>[^\n]+)\n?", re.MULTILINE)
    matches = list(item_pat.finditer(section_body))
    if not matches:
        return []

    items = []
    for i, m in enumerate(matches):
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(section_body)
        name = ensure_text(m.group("name").strip())
        body = section_body[start:end].strip("\n")
        items.append((name, body))
    return items

def attval(text):
    """
    Parse lines like:
       * Title: ...
       ** description : ...
    Supports multiline continuation: lines without attribute are appended to last attribute.
    """
    if not text:
        return {}

    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [ln for ln in text.split("\n") if ln.strip()]

    dic = {}
    last_attr = None

    for line in lines:
        # Try strict match first
        m = re.search(pattern_attr_val, line)
        if m:
            attr = m.group("attribute").strip()
            val = m.group("value").strip()
            val = ensure_text(val)
            last_attr = attr
        else:
            # continuation line
            if last_attr is None:
                # If we don't know what to attach to, skip or store under a generic key
                continue
            attr = last_attr
            val = ensure_text(line.strip())

        # Clean common comment junk at line start
        val = re.sub(r"^[ \t*/#!]+", "", val).strip()

        if attr in dic:
            dic[attr] += "\n" + val
        else:
            dic[attr] = val

    return dic

# --------------------------------------------------------------------------
# parametersets and testsets
#
# These two sections had no expression in annotated source: a Crop2ML package
# had to carry them as separate XML fragments, spliced in after `cyml -c`,
# which meant the annotated source was not quite the single source of truth
# and a regeneration that forgot the splice silently produced a package with
# no tests at all.
#
# The syntax follows the one already used for inputs and outputs -- a `*
# name:` item per entry, `**` attributes under it -- with a third level for
# the values of one test:
#
#   - parametersets:
#       * name: stics_default
#             ** description : STICS default values
#             ** param latitude : 29.652
#   - testsets:
#       * name: stics
#             ** parameterset : stics_default
#             ** description : values produced by the original STICS code
#             ** test : test1
#                   *** input dayOfYear : 1
#                   *** output extraterrestrialRadiation : 20.2 (precision 3)
#
# `param`, `input` and `output` are spelled out rather than inferred so that a
# parameter or variable may be named `description` or `parameterset` without
# colliding with an attribute.
# --------------------------------------------------------------------------

#: `** param <name> : <value>`
pattern_param = re.compile(r"(?im)^[ \t*/#!-]*\*\*\s*param\s+(?P<name>\w+)\s*:\s*(?P<value>.*)$")
#: `** test : <name>`, which opens a test
pattern_test = re.compile(r"(?im)^[ \t*/#!-]*\*\*\s*test\s*:\s*(?P<name>[^\n]+)$")
#: `*** input|output <name> : <value>`, optionally `(precision <n>)`
pattern_value = re.compile(
    r"(?im)^[ \t*/#!-]*\*\*\*\s*(?P<kind>input|output)\s+(?P<name>\w+)\s*:\s*"
    r"(?P<value>.*?)\s*(?:\(\s*precision\s+(?P<precision>\d+)\s*\))?\s*$")
#: `** <attribute> : <value>` for description and parameterset
pattern_simple = re.compile(r"(?im)^[ \t*/#!-]*\*\*\s*(?P<attribute>\w+)\s*:\s*(?P<value>.*)$")


def _extract_parametersets(comment):
    """{name: Parameterset} from the `- parametersets:` section, empty if absent."""
    body = _find_section(comment, "parametersets")
    sets = {}
    for name, item in _split_named_items(body):
        description = ""
        params = {}
        for line in item.split("\n"):
            m = pattern_param.match(line)
            if m:
                params[m.group("name")] = ensure_text(m.group("value").strip())
                continue
            m = pattern_simple.match(line)
            if m and m.group("attribute").strip().lower() == "description":
                description = ensure_text(m.group("value").strip())
        ps = Parameterset(name, description)
        ps.params = params
        sets[name] = ps
    return sets


def _extract_testsets(comment):
    """[Testset] from the `- testsets:` section, empty if absent.

    A Testset carries `test`, a list of one-key dicts
    {test name: {"inputs": {...}, "outputs": {...}}}, which is the shape the
    XML writer consumes. An output value is a plain string, or a
    (value, precision) tuple when the line gives a precision.
    """
    body = _find_section(comment, "testsets")
    out = []
    for name, item in _split_named_items(body):
        description = ""
        parameterset = ""
        tests = []
        current = None
        for line in item.split("\n"):
            m = pattern_test.match(line)
            if m:
                tname = ensure_text(m.group("name").strip())
                current = {"inputs": {}, "outputs": {}}
                tests.append({tname: current})
                continue
            m = pattern_value.match(line)
            if m:
                if current is None:
                    # a value before any `** test :` has no test to belong to
                    continue
                value = ensure_text(m.group("value").strip())
                precision = m.group("precision")
                key = "inputs" if m.group("kind").lower() == "input" else "outputs"
                if key == "outputs" and precision is not None:
                    current[key][m.group("name")] = (value, precision)
                else:
                    current[key][m.group("name")] = value
                continue
            m = pattern_simple.match(line)
            if m:
                attr = m.group("attribute").strip().lower()
                if attr == "description":
                    description = ensure_text(m.group("value").strip())
                elif attr == "parameterset":
                    parameterset = ensure_text(m.group("value").strip())
        ts = Testset(name, parameterset, description)
        ts.test = tests
        out.append(ts)
    return out


def extract(comment):
    # -------- header (safe) --------
    header_patterns = {
        "name": r"(?im)\bName\s*:\s*(?P<name>[^\s,]+)",
        "version": r"(?im)\bVersion\s*:\s*(?P<version>[^\s,]+)",
        "timestep": r"(?im)\bTime\s*step\s*:\s*(?P<timestep>[^\s,]+)",
    }

    head = {}
    for k, pat in header_patterns.items():
        m = re.search(pat, comment)
        if m:
            head[k] = ensure_text(m.group(k))

    munit = ModelUnit(head)

    # -------- description (optional) --------
    desc_body = _find_section(comment, "Description")
    if desc_body:
        desc_dict = attval(desc_body)
        d = Description()
        for k, v in desc_dict.items():
            setattr(d, k, v)
        munit.add_description(d)

    # -------- inputs (optional) --------
    inputs_body = _find_section(comment, "inputs")
    inpList = []
    for name, body in _split_named_items(inputs_body):
        data = {"name": name}
        data.update(attval(body))
        inpList.append(Input(data))
    munit.inputs = inpList  # empty if missing

    # -------- outputs (optional) --------
    outputs_body = _find_section(comment, "outputs")
    outList = []
    for name, body in _split_named_items(outputs_body):
        data = {"name": name}
        data.update(attval(body))
        outList.append(Output(data))
    munit.outputs = outList  # empty if missing

    # -------- parametersets and testsets (optional) --------
    munit.parametersets = _extract_parametersets(comment)
    munit.testsets = _extract_testsets(comment)

    return munit




def extract_compo(comment):
    keywords = ["name", "version", "timestep" ]
    patterns = [r'(\s*-?\s*Name:\s*(?P<name>\w+))',
                r'(\s*-?\s*Version:\s*(?P<version>\d+\.*\d+))',
                r'(\s*-?\s*Time step:\s*(?P<timestep>\d+\.*\d*))'] 
    
    # header of modelUnit name, version, timestep
    head = {}
    i = 0
    for p in patterns:
        if re.search(p, comment):
            head[keywords[i]] = re.search(p, comment).group(keywords[i])   
        i = i + 1
    m = ModelComposition(head)
    # description element of modelUnit (Title, Authors, Reference, Institution, Abstract)
    pat_description = r'-\s*Description:\s*(.*?)(?=\n\s*[#!/]*\s*-\s*inputs|\n\s*[#!/]*\s*-\s*outputs|$)'
    text_description = re.search(pat_description, comment, re.DOTALL).group(1)
    description = attval(text_description)    
    d = Description()
    for k, v in description.items(): 
        setattr(d, k, v) 
    m.add_description(d)
    return m


"""
from pycropml.transpiler.antlr_py.extract_metadata_from_comment import ExtractComments, extract
from pathlib import Path
file = Path("C:/Users/midingoy/Documents/SQ_Wheat_Phenology/src/f90/vernalizationprogress.f90")
r = ExtractComments(file, "!", '"""', '"""') 
v = extract(r)


"""