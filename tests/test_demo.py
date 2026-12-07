from demo.buggy_api import SCENARIOS
from scripts.evaluate_demo import capture_failures, evaluate


def test_all_faults_have_executable_corrected_paths():
    captures = capture_failures()
    assert set(captures) == set(SCENARIOS)
    assert captures["inventory"]["fixed_body"] == {"quantity": 3}
    assert captures["metrics"]["fixed_body"]["average"] is None
    for name, result in captures.items():
        assert SCENARIOS[name]["kind"] in result["log"]
        assert "<project>" in result["log"]


def test_loglens_evaluates_generated_api_failures():
    report = evaluate()
    assert report["extraction"] == {"passed": 10, "total": 10}
    assert report["references"]["valid"] == report["references"]["total"]
    assert report["redaction"] == {"masked": 12, "total": 12}
