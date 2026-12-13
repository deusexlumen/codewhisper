import asyncio
import pytest

from approval_ui import request_review_approval
from bridge_client import ReviewProposal

class Page:
    def __init__(self):
        self.dialog=None
        self.closed=0
    def show_dialog(self,dialog):
        self.dialog=dialog
        dialog.open=True
    def pop_dialog(self):
        self.dialog.open=False
        self.closed+=1

@pytest.mark.asyncio
@pytest.mark.parametrize("index,expected",[(0,False),(1,True)])
async def test_real_dialog_buttons_require_local_choice(index,expected):
    page=Page()
    proposal=ReviewProposal("new-id","allowed","A specific objective")
    future=asyncio.create_task(request_review_approval(page,proposal))
    await asyncio.sleep(0)
    assert page.dialog.modal and not future.done()
    text=" ".join(str(control.value) for control in page.dialog.content.controls)
    assert proposal.task_id in text and proposal.task in text
    await page.dialog.actions[index].on_click(None)
    assert await future is expected
    assert page.closed==1

@pytest.mark.asyncio
async def test_cancelled_confirmation_closes_without_approval():
    page=Page()
    future=asyncio.create_task(request_review_approval(page,ReviewProposal("new-id","allowed","Check")))
    await asyncio.sleep(0)
    future.cancel()
    await asyncio.gather(future,return_exceptions=True)
    assert page.closed==1

@pytest.mark.asyncio
async def test_confirmation_timeout_defaults_to_reject():
    page=Page()
    assert await request_review_approval(page,ReviewProposal("new-id","allowed","Check"),timeout=.01) is False
    assert page.closed==1
