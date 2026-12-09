"""C# type names must agree across classes, constructors and references."""
import pytest
from pycropml.nameconvention import csharp_type_name, signature2_from_name
from pycropml.transpiler.generators.csharpGenerator import CsharpTrans

@pytest.mark.parametrize('name, expected', [
    ('penman', 'Penman'), ('priestley_taylor', 'PriestleyTaylor'),
    ('priestley_taylor_', 'PriestleyTaylor'),
    ('soil temperature', 'SoilTemperature'),
    ('CalculateHourlySoilTemperature', 'CalculateHourlySoilTemperature'),
    ('ET_Model', 'ETModel')])
def test_csharp_pascal_case(name, expected):
    assert csharp_type_name(name) == expected


def test_other_language_naming_is_unchanged():
    assert signature2_from_name('priestley_taylor') == 'Priestley_taylor'


def test_domain_class_and_constructors_use_the_same_name():
    generator = CsharpTrans([])
    generator.generate([], 'priestley_taylor_State')
    code = ''.join(generator.result)
    assert 'public class PriestleyTaylorState' in code
    assert 'public PriestleyTaylorState()' in code
    assert 'public PriestleyTaylorState(PriestleyTaylorState' in code
    assert 'priestley_taylor' not in code


def test_wrapper_uses_numeric_default_instead_of_null():
    from types import SimpleNamespace
    from pycropml.transpiler.codeGenerator import CodeGenerator
    from pycropml.transpiler.rules.csharpRules import CsharpRules
    from pycropml.transpiler.generators.csharpGenerator import CsharpCompo
    generator = object.__new__(CsharpCompo)
    CodeGenerator.__init__(generator)
    CsharpRules.__init__(generator)
    generator.model = SimpleNamespace(inputs=[
        SimpleNamespace(name='radiation', variablecategory='exogenous', datatype='DOUBLE', default='10.0'),
        SimpleNamespace(name='day', variablecategory='exogenous', datatype='INT')])
    generator.setexogenousWrap()
    code = ''.join(generator.result)
    assert 'ex.radiation = 10.0;' in code
    assert 'ex.day = default(int);' in code
    assert '= null' not in code


def test_wrapper_names_and_previous_state_are_consistent():
    from types import SimpleNamespace
    from pycropml.transpiler.codeGenerator import CodeGenerator
    from pycropml.transpiler.generators.csharpGenerator import CsharpCompo
    generator = object.__new__(CsharpCompo)
    CodeGenerator.__init__(generator)
    generator.model = SimpleNamespace(name='priestley_taylor_')
    generator.constrWrap()
    code = ''.join(generator.result)
    assert 'public PriestleyTaylorWrapper()' in code
    assert 's1 = new PriestleyTaylorState();' in code
    assert 'priestleytaylorComponent = new PriestleyTaylorComponent();' in code


def test_csharp_test_harness_uses_pascal_case(monkeypatch, tmp_path):
    from types import SimpleNamespace
    from pycropml import render_csharp
    folder = tmp_path / 'crop2ml'
    folder.mkdir()
    (folder / 'composition.test.xml').touch()
    monkeypatch.setattr(render_csharp, 'model_parser', lambda path: [SimpleNamespace(name='soil_temperature_')])
    model = SimpleNamespace(name='daily_flux', path=tmp_path, inputs=[], outputs=[], parametersets={}, testsets=[])
    code = render_csharp.Model2Package(model).generate_test(model)
    assert 'SoilTemperatureState s = new SoilTemperatureState();' in code
    assert 'DailyFlux mod = new DailyFlux();' in code


def test_csharp_file_signature_matches_type():
    from types import SimpleNamespace
    from pycropml.nameconvention import signature
    assert signature(SimpleNamespace(name='priestley_taylor'), 'cs') == 'PriestleyTaylor'
