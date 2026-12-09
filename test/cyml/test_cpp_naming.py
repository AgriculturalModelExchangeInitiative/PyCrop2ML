"""Compile complete generic C++ packages with lower/mixed-case metadata names."""
from pathlib import Path
import shutil
import subprocess
import pytest
from pycropml.transpiler.target_pipeline import TargetPipeline

@pytest.mark.parametrize('target', ['cpp', 'cpp2'])
@pytest.mark.parametrize('name', ['daily_flux', 'dailyFlux', 'penman'])
def test_cpp_units_and_composition_compile(tmp_path, target, name):
    if not shutil.which('g++') or not shutil.which('dot'):
        pytest.skip('g++ and graphviz required')
    namespace = name[0].upper() + name[1:]
    package = tmp_path / namespace
    crop = package / 'crop2ml'
    algo = crop / 'algo/pyx'
    algo.mkdir(parents=True)
    (algo / f'{name}.pyx').write_text('y = x + 1.0\n')
    description = '<Description><Title>Flux</Title><Authors>Test</Authors><Institution>Test</Institution></Description>'
    (crop / f'unit.{name}.xml').write_text(f'''<ModelUnit modelid="Flux.{name}" name="{name}" version="1.0" timestep="1">
{description}
<Inputs><Input name="x" description="Input" inputtype="variable" variablecategory="exogenous" datatype="DOUBLE" default="1.0" min="0" max="10" unit="dimensionless"/></Inputs>
<Outputs><Output name="y" description="Output" variablecategory="state" datatype="DOUBLE" min="0" max="20" unit="dimensionless"/></Outputs>
<Algorithm language="cyml" platform="" filename="algo/pyx/{name}.pyx"/><Parametersets/><Testsets/></ModelUnit>''')
    (crop / 'composition.flux.xml').write_text(f'''<ModelComposition name="daily_flux_component" id="Flux.Composite" version="1.0" timestep="1">
{description}<Composition><Model name="{name}" id="Flux.{name}" filename="unit.{name}.xml"/>
<Links><InputLink source="x" target="{name}.x"/><OutputLink source="{name}.y" target="y"/></Links>
</Composition></ModelComposition>''')
    assert TargetPipeline(package, target).run() == 0
    files = list((package/'src'/target/package.name).glob('*.cpp'))
    assert files
    # Link a client as well as compiling: inconsistent declarations can survive
    # a syntax-only check but leave undefined symbols at link time.
    client = tmp_path/'client.cpp'
    domain = 'Daily_flux_component'
    model = name[0].upper()+name[1:]
    assign = 'ex.x = 2.0;' if target == 'cpp2' else 'ex.setx(2.0);'
    read = 's.y' if target == 'cpp2' else 's.gety()'
    client.write_text(f'''#include "daily_flux_componentComponent.h"
int main() {{ using namespace {namespace};
{domain}State s, s1; {domain}Rate r; {domain}Auxiliary a; {domain}Exogenous ex;
{namespace}::{model} model; Daily_flux_componentComponent component;
{assign} model.Calculate_Model(s,s1,r,a,ex);
if ({read} != 3.0) return 1;
component.Calculate_Model(s,s1,r,a,ex);
return {read} == 3.0 ? 0 : 2; }}'''.replace('daily_flux_componentComponent.h','Daily_flux_componentComponent.h'))
    executable=tmp_path/'check'
    subprocess.run(['g++','-std=c++11','-I',str(files[0].parent),*map(str,files),str(client),'-o',str(executable)],check=True)
    subprocess.run([str(executable)],check=True)
