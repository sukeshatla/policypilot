import json
from pathlib import Path

import pytest

from app.config import Settings
from app.graph import analyze, build_graph
from app.llm import LLMGateway, MockProvider
from app.models import AnalyzeRequest
from app.rag import PolicyIndex

DATA = Path(__file__).resolve().parents[2] / "data"


class Scripted:
    """Fake model: returns the scripted replies in order (the last one repeats). Exceptions are raised."""
    name, model, is_mock = "fake", "fake-1", False

    def __init__(self, replies):
        self.replies, self.calls = list(replies), []

    def chat(self, system, user):
        self.calls.append(user)
        r = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
        if isinstance(r, Exception):
            raise r
        return r


@pytest.fixture(scope="session")
def index():
    return PolicyIndex(DATA / "policies", DATA / "criteria")


@pytest.fixture(scope="session")
def samples():
    return {s["key"]: s for s in json.loads((DATA / "samples" / "sample_requests.json").read_text())}


@pytest.fixture
def make_request(samples):
    def _make(key="lsm-approve", **over):
        s = samples[key]
        body = {"requestId": key, "cpt": s["cpt"], "icd10": s["icd10"], "serviceDescription": s["serviceDescription"],
                "urgency": s["urgency"], "patient": {"sex": s["sex"]}, "clinicalNotes": s["clinicalNotes"]}
        body.update(over)
        return AnalyzeRequest(**body)
    return _make


@pytest.fixture
def run(index, make_request):
    def _run(key="lsm-approve", replies=None, extraction="rules", retries=1):
        provider = Scripted(replies) if replies is not None else MockProvider()
        gateway = LLMGateway(provider, max_attempts=1, backoff_s=0)
        settings = Settings(extraction_mode=extraction, max_draft_retries=retries)
        graph = build_graph(index, gateway, settings)
        return analyze(make_request(key), index, gateway, graph), provider
    return _run
