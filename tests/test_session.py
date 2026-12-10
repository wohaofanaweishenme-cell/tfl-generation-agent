from pathlib import Path
import pytest
from tfl_agent import TFLSession
from tfl_agent.tools.llm_client import FixtureJSONClient

ROOT=Path(__file__).resolve().parents[1]

def make_session(tmp_path, **kwargs):
    return TFLSession(
        sap_path=ROOT/'input'/'synthetic_sap.pdf',
        library_path=kwargs.get('library_path',ROOT/'library'),
        schema_path=ROOT/'schemas'/'TFL_Specification.schema.json',
        prompts_dir=ROOT/'prompts',
        output_dir=tmp_path,
        llm=FixtureJSONClient(ROOT/'examples'/'demo_llm_output.json'),
        content_list_path=kwargs.get('content_list_path'),
        tfl_id=None if kwargs.get('content_list_path') else '14.2.1',
        title=None if kwargs.get('content_list_path') else 'Summary of Overall Survival',
    )

def test_out_of_order_raises(tmp_path):
    s=make_session(tmp_path)
    with pytest.raises(RuntimeError,match='Step 1'):
        s.step2_build_specification()
