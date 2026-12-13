"""Local human confirmation for a single proposed Bridge review."""
import asyncio

import flet as ft


async def request_review_approval(page, proposal, timeout=120):
    decision = asyncio.get_running_loop().create_future()

    def resolve(value):
        if not decision.done():
            decision.set_result(value)

    async def reject(_event=None):
        resolve(False)

    async def approve(_event=None):
        resolve(True)

    dialog = ft.AlertDialog(
        modal=True,
        title=ft.Text("Review erneut zustellen" if proposal.retry else "Neuen Review freigeben"),
        content=ft.Column([
            ft.Text(f"Projekt: {proposal.project}", weight=ft.FontWeight.BOLD),
            ft.Text(proposal.task, selectable=True),
            ft.Text(f"Auftrags-ID: {proposal.task_id}", size=11, selectable=True),
            ft.Text("Nur lesend. Festes kostenloses OpenCode-Modell. "
                    "Abbrechen startet keinen Auftrag.", size=12),
        ], tight=True, width=420, height=240, scroll=ft.ScrollMode.AUTO),
        actions=[ft.TextButton("Ablehnen", on_click=reject),
                 ft.FilledButton("Freigeben", on_click=approve)],
        on_dismiss=reject,
    )
    page.show_dialog(dialog)
    try:
        return await asyncio.wait_for(decision, timeout)
    except TimeoutError:
        return False
    finally:
        if dialog.open:
            page.pop_dialog()
