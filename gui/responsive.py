"""Small layout helpers used by the desktop UI."""

from collections.abc import Sequence


def bind_responsive_row(container, buttons: Sequence, breakpoint: int = 760) -> None:
    """Stack buttons when the available row width becomes too small."""
    state = {"narrow": None}

    def reflow(_event=None):
        narrow = container.winfo_width() < breakpoint
        if narrow == state["narrow"]:
            return
        state["narrow"] = narrow
        for button in buttons:
            button.pack_forget()
        for index, button in enumerate(buttons):
            if narrow:
                button.pack(fill="x", pady=(4 if index else 0, 4))
            else:
                button.pack(side="left", padx=(0 if index == 0 else 8, 0), pady=4)

    container.bind("<Configure>", reflow, add="+")
    container.after_idle(reflow)
