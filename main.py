import tkinter as tk
from UI import PegSolitaireUI


def main() -> None:
    root = tk.Tk()
    PegSolitaireUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()