<<<<<<< HEAD
import tkinter as tk
from UI import PegSolitaireUI

def main():
    root = tk.Tk()
    # Prevent resizing to keep canvas aspect ratio intact
    root.resizable(False, False)
    
    # Initialize UI
    app = PegSolitaireUI(root)
    
    # Run loop
    root.mainloop()

if __name__ == "__main__":
=======
import tkinter as tk
from UI import PegSolitaireUI

def main():
    root = tk.Tk()
    # Prevent resizing to keep canvas aspect ratio intact
    root.resizable(False, False)
    
    # Initialize UI
    app = PegSolitaireUI(root)
    
    # Run loop
    root.mainloop()

if __name__ == "__main__":
>>>>>>> ab88ea8a43291343d7da347c2625f3fb9310e983
    main()