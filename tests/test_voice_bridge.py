import asyncio
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest
from config import AppConfig
from gemini_session import GeminiLiveSession

AGENT=Path(__file__).with_name("fake_bridge_mcp.py")

class Session:
    def __init__(self):
        self.responses=[]
    async def send_tool_response(self, **kw):
        self.responses.extend(kw["function_responses"])

def setup(tmp_path, enabled=True, enable_tools=True, approval=True):
    config=AppConfig(api_key="test-key")
    config.bridge_enabled=enabled
    config.bridge_command=[sys.executable,str(AGENT),str(tmp_path)]
    config.bridge_projects=["allowed"]
    transcript=[]
    async def approve(proposal):
        return approval is True
    session=GeminiLiveSession(config,object(),lambda _:None,
                    on_tool_call=lambda name,result:transcript.append((name,result)),
                    on_bridge_approval=approve if approval is not None else None,
                    bridge_receipt_dir=tmp_path/"receipts", enable_tools=enable_tools)
    return session,transcript

def names(session):
    return {f.name for tool in (session._build_config().tools or []) for f in tool.function_declarations}

@pytest.mark.parametrize("enabled,enable_tools",[(False,True),(True,False)])
@pytest.mark.asyncio
async def test_voice_tools_disabled_and_direct_call_denied(tmp_path,enabled,enable_tools):
    agent,_=setup(tmp_path,enabled,enable_tools)
    assert "bridge_submit_review" not in names(agent)
    wire=Session()
    await agent._run_tool_call(wire,SimpleNamespace(id="1",name="bridge_submit_review",
                            args={"project":"allowed","task":"Check"}))
    assert "disabled" in wire.responses[0].response["output"].lower()
    assert not (tmp_path/"jobs.json").exists()

@pytest.mark.asyncio
async def test_distinct_approvals_and_exact_retry_after_reconnect(tmp_path):
    a,transcript=setup(tmp_path)
    assert {"bridge_list_projects","bridge_submit_review","bridge_task_status","bridge_retry_review"} <= names(a)
    wire=Session()
    args={"project":"allowed","task":"Check this synthetic project"}
    await a._run_tool_call(wire,SimpleNamespace(id="1",name="bridge_submit_review",args=args))
    result=json.loads(wire.responses[-1].response["output"])
    assert result["status"]=="queued"
    assert result["task_id"] in transcript[-1][1]
    b,_=setup(tmp_path)
    await b._run_tool_call(wire,SimpleNamespace(id="2",name="bridge_retry_review",args={"task_id":result["task_id"]}))
    assert json.loads(wire.responses[-1].response["output"])==result
    await b._run_tool_call(wire,SimpleNamespace(id="3",name="bridge_task_status",args={"task_id":result["task_id"]}))
    assert json.loads(wire.responses[-1].response["output"])["task_id"]==result["task_id"]
    assert len(json.loads((tmp_path/"jobs.json").read_text()))==1
    await b._run_tool_call(wire,SimpleNamespace(id="4",name="bridge_submit_review",args=args))
    second=json.loads(wire.responses[-1].response["output"])
    assert second["task_id"]!=result["task_id"]
    assert len(json.loads((tmp_path/"jobs.json").read_text()))==2


@pytest.mark.asyncio
@pytest.mark.parametrize("approval", [False,None])
async def test_model_cannot_submit_without_local_confirmation(tmp_path,approval):
    agent,_=setup(tmp_path,approval=approval)
    wire=Session()
    await agent._run_tool_call(wire,SimpleNamespace(id="1",name="bridge_submit_review",
                            args={"project":"allowed","task":"Check"}))
    assert not (tmp_path/"jobs.json").exists()
    assert not (tmp_path/"receipts").exists()
    if approval is None:
        assert "bridge_submit_review" not in names(agent)
    else:
        assert json.loads(wire.responses[-1].response["output"])["status"]=="not_approved"


@pytest.mark.asyncio
async def test_approval_receipt_visible_before_dispatch_and_survives_cancel(tmp_path,monkeypatch):
    agent,transcript=setup(tmp_path)
    accepted=asyncio.Event()
    real_submit=agent.bridge.submit_review
    async def delayed(project,task,request_id):
        paths=list((tmp_path/"receipts").glob("*.json"))
        assert len(paths)==1
        receipt=json.loads(paths[0].read_text())
        assert receipt["request_id"]==request_id
        assert receipt["task_id"] in transcript[-1][1]
        await real_submit(project,task,request_id)
        accepted.set()
        await asyncio.Event().wait()
    monkeypatch.setattr(agent.bridge,"submit_review",delayed)
    wire=Session()
    task=asyncio.create_task(agent._run_tool_call(wire,SimpleNamespace(
        id="1",name="bridge_submit_review",args={"project":"allowed","task":"Check"})))
    await asyncio.wait_for(accepted.wait(),3)
    task.cancel()
    await asyncio.gather(task,return_exceptions=True)
    receipt=json.loads(next((tmp_path/"receipts").glob("*.json")).read_text())
    assert receipt["task_id"] in transcript[-1][1]
    assert len(json.loads((tmp_path/"jobs.json").read_text()))==1
    restored,_=setup(tmp_path)
    await restored._run_tool_call(wire,SimpleNamespace(id="2",name="bridge_retry_review",
                                args={"task_id":receipt["task_id"]}))
    assert json.loads(wire.responses[-1].response["output"])["task_id"]==receipt["task_id"]
    assert len(json.loads((tmp_path/"jobs.json").read_text()))==1


def test_voice_config_is_opt_in_and_loads_fixed_command(tmp_path):
    path=tmp_path/"config.json"
    path.write_text(json.dumps({"api_key":"test-key","bridge_enabled":True,
        "bridge_command":["python","bridge.py","mcp"],"bridge_projects":["allowed"]}))
    cfg=AppConfig.load(str(path))
    assert cfg.bridge_enabled is True
    assert cfg.bridge_command==["python","bridge.py","mcp"]
    assert cfg.bridge_projects==["allowed"]
    assert AppConfig(api_key="test").bridge_enabled is False

@pytest.mark.asyncio
async def test_duplicate_active_call_id_cannot_start_second_operation(tmp_path, monkeypatch):
    import asyncio
    agent,_=setup(tmp_path)
    started=[]
    gate=asyncio.Event()
    async def run(session,call):
        started.append(call.args)
        await gate.wait()
    monkeypatch.setattr(agent,"_run_tool_call",run)
    def dispatch(text):
        call=SimpleNamespace(id="same",name="bridge_submit_review",args={"project":"allowed","task":text})
        agent._start_tool_calls(Session(),SimpleNamespace(function_calls=[call]))
    try:
        dispatch("Original")
        dispatch("Changed duplicate")
        await asyncio.sleep(0)
        assert started==[{"project":"allowed","task":"Original"}]
    finally:
        gate.set()
        await asyncio.sleep(0)
        agent._cancel_tool_tasks()


@pytest.mark.asyncio
async def test_cancelled_old_call_cannot_remove_new_call_with_same_id(tmp_path, monkeypatch):
    import asyncio
    agent,_=setup(tmp_path)
    gate=asyncio.Event()
    async def run(session,call):
        await gate.wait()
    monkeypatch.setattr(agent,"_run_tool_call",run)
    msg=SimpleNamespace(function_calls=[SimpleNamespace(id="same",name="bridge_list_projects",args={})])
    agent._start_tool_calls(Session(),msg)
    old=agent._tool_tasks["same"]
    agent._cancel_tool_tasks()
    agent._start_tool_calls(Session(),msg)
    new=agent._tool_tasks["same"]
    try:
        await asyncio.gather(old,return_exceptions=True)
        assert agent._tool_tasks.get("same") is new
    finally:
        gate.set()
        await asyncio.gather(new,return_exceptions=True)

@pytest.mark.asyncio
async def test_changed_receipt_cannot_reuse_original_id(tmp_path):
    agent,_=setup(tmp_path)
    wire=Session()
    await agent._run_tool_call(wire,SimpleNamespace(id="1",name="bridge_submit_review",
                            args={"project":"allowed","task":"Original"}))
    result=json.loads(wire.responses[-1].response["output"])
    path=tmp_path/"receipts"/(result["task_id"]+".json")
    receipt=json.loads(path.read_text())
    receipt["task"]="Changed"
    path.write_text(json.dumps(receipt),encoding="utf-8")
    await agent._run_tool_call(wire,SimpleNamespace(id="2",name="bridge_retry_review",
                                args={"task_id":result["task_id"]}))
    assert "receipt identity" in wire.responses[-1].response["output"].lower()
