import json
from pathlib import Path
import sys

import pytest

from bridge_client import BridgeClient, BridgeError

AGENT=Path(__file__).with_name("fake_bridge_mcp.py")

def client(tmp_path, mode="normal", timeout=3):
    return BridgeClient([sys.executable,str(AGENT),str(tmp_path),mode],
                        ["allowed"],timeout=timeout)

@pytest.mark.asyncio
async def test_review_retry_and_status_use_one_persisted_task(tmp_path):
    c=client(tmp_path)
    assert await c.list_projects()==["allowed"]
    first=await c.submit_review("allowed","Check synthetic code","job-1")
    assert await c.submit_review("allowed","Check synthetic code","job-1")==first
    assert (await c.task_status(first["task_id"]))["status"]=="queued"
    assert len(json.loads((tmp_path/"jobs.json").read_text()))==1
    with pytest.raises(BridgeError,match="conflict"):
        await c.submit_review("allowed","Different task","job-1")

@pytest.mark.asyncio
async def test_lost_response_can_be_retried_with_same_key(tmp_path):
    with pytest.raises(BridgeError):
        await client(tmp_path,"lost").submit_review("allowed","Check","job-2")
    result=await client(tmp_path).submit_review("allowed","Check","job-2")
    assert result["status"]=="queued"
    assert len(json.loads((tmp_path/"jobs.json").read_text()))==1

@pytest.mark.asyncio
async def test_old_server_cannot_silently_drop_model_or_key(tmp_path):
    with pytest.raises(BridgeError,match="model|request_id"):
        await client(tmp_path,"old").submit_review("allowed","Check","job-3")
    assert not (tmp_path/"jobs.json").exists()

@pytest.mark.asyncio
async def test_unapproved_project_and_invalid_key_do_not_submit(tmp_path):
    c=client(tmp_path)
    with pytest.raises(BridgeError):
        await c.submit_review("private","Check","job-4")
    with pytest.raises(BridgeError):
        await c.submit_review("allowed","Check","../invalid")
    assert not (tmp_path/"jobs.json").exists()

@pytest.mark.asyncio
@pytest.mark.parametrize("mode",["malformed","hang"])
async def test_malformed_and_timeout_are_errors(tmp_path,mode):
    with pytest.raises(BridgeError):
        await client(tmp_path,mode,timeout=.5).list_projects()
