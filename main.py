import hashlib
import time
import flet as ft
import requests

FIREBASE_URL = "https://cpnotes-e5840-default-rtdb.firebaseio.com/notes_vault"


def hash_pin(pin: str) -> str:
    return hashlib.sha256(pin.encode()).hexdigest()


def main(page: ft.Page):
    page.title = "QuickNotes"
    page.theme_mode = ft.ThemeMode.DARK
    page.window_width = 400
    page.window_height = 700

    user_hash = {"key": None}

    def show_msg(text: str):
        page.snack_bar = ft.SnackBar(content=ft.Text(text))
        page.snack_bar.open = True
        page.update()

    def load_notes():
        page.controls.clear()
        try:
            resp = requests.get(f"{FIREBASE_URL}/{user_hash['key']}.json", timeout=10)
            resp.raise_for_status()
            raw = resp.json()
        except Exception as exc:
            raw = {}
            page.add(ft.Text(f"Network error: {exc}"))

        if not isinstance(raw, dict):
            if isinstance(raw, str):
                show_msg(f"Firebase response: {raw}")
            raw = {}

        notes_list = ft.ListView(expand=True, spacing=10)
        for note_id, data in raw.items():
            if not isinstance(data, dict):
                continue
            notes_list.controls.append(
                ft.Card(
                    content=ft.ListTile(
                        title=ft.Text(data.get("title", "Untitled"), weight=ft.FontWeight.BOLD),
                        subtitle=ft.Text(data.get("body", ""), max_lines=2),
                        trailing=ft.IconButton(
                            ft.Icons.DELETE_OUTLINE,
                            on_click=lambda e, nid=note_id: delete_note(nid),
                        ),
                        on_click=lambda e, nid=note_id, d=data: open_editor(nid, d),
                    )
                )
            )

        page.add(
            ft.AppBar(
                title=ft.Text("My Notes"),
                actions=[
                    ft.IconButton(ft.Icons.REFRESH, on_click=lambda _: load_notes()),
                    ft.IconButton(ft.Icons.PERSON_2, on_click=lambda _: show_pin_screen()),
                ],
            ),
            notes_list,
            ft.FloatingActionButton(icon=ft.Icons.ADD, on_click=lambda _: open_editor()),
        )
        page.update()

    def open_editor(note_id=None, existing_data=None):
        title_field = ft.TextField(
            label="Title",
            value=existing_data.get("title", "") if existing_data else "",
        )
        body_field = ft.TextField(
            label="Note",
            multiline=True,
            min_lines=6,
            value=existing_data.get("body", "") if existing_data else "",
        )

        def save_note(e):
            payload = {
                "title": (title_field.value or "").strip() or "Untitled",
                "body": body_field.value or "",
                "updated_at": int(time.time()),
            }
            try:
                if note_id:
                    r = requests.patch(f"{FIREBASE_URL}/{user_hash['key']}/{note_id}.json", json=payload, timeout=10)
                else:
                    r = requests.post(f"{FIREBASE_URL}/{user_hash['key']}.json", json=payload, timeout=10)
                r.raise_for_status()
            except Exception as exc:
                show_msg(f"Save failed: {exc}")
                return

            dlg.open = False
            load_notes()

        dlg = ft.AlertDialog(
            title=ft.Text("Edit Note" if note_id else "New Note"),
            content=ft.Column([title_field, body_field], tight=True),
            actions=[
                ft.TextButton("Cancel", on_click=lambda _: setattr(dlg, "open", False) or page.update()),
                ft.Button("Save", on_click=save_note),
            ],
        )
        page.overlay.append(dlg)
        dlg.open = True
        page.update()

    def delete_note(note_id):
        try:
            r = requests.delete(f"{FIREBASE_URL}/{user_hash['key']}/{note_id}.json", timeout=10)
            r.raise_for_status()
        except Exception as exc:
            show_msg(f"Delete failed: {exc}")
            return
        load_notes()

    def on_pin_change(e):
        val = e.control.value or ""
        if len(val) == 4 and val.isdigit():
            user_hash["key"] = hash_pin(val)
            load_notes()

    def show_pin_screen():
        page.controls.clear()
        pin_input = ft.TextField(
            label="Enter user id (4 digits)",
            password=True,
            max_length=4,
            width=200,
            text_align=ft.TextAlign.CENTER,
            keyboard_type=ft.KeyboardType.NUMBER,
            on_change=on_pin_change,
        )
        page.add(
            ft.Container(
                content=ft.Column(
                    [ft.Icon(ft.Icons.PERSON_2, size=48), pin_input],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                alignment=ft.Alignment.CENTER,
                expand=True,
            )
        )
        page.update()

    show_pin_screen()


ft.run(main)