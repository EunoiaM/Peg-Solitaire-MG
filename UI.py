import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional, Tuple
from logic import PegSolitaireLogic, BoardType

class PegSolitaireUI:
    """
    Tkinter Graphical User Interface for Peg Solitaire.
    Handles board rendering, setup controls, selections, and animations.
    """

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Peg Solitaire")
        self.root.configure(bg="#2c3e50")
        self.root.minsize(650, 750)
        
        self.game: Optional[PegSolitaireLogic] = None
        self.selected_peg: Optional[Tuple[int, int]] = None
        
        # Color Palette
        self.COLOR_BG = "#2c3e50"
        self.COLOR_BOARD = "#d6a267"
        self.COLOR_HOLE = "#7f5539"
        self.COLOR_PEG = "#e74c3c"
        self.COLOR_PEG_BORDER = "#c0392b"
        self.COLOR_SELECT = "#f1c40f"
        self.COLOR_HIGHLIGHT = "#2ecc71"
        
        self._setup_widgets()

    def _setup_widgets(self):
        # Header Title
        title_label = tk.Label(
            self.root, 
            text="PEG SOLITAIRE", 
            font=("Helvetica", 24, "bold"), 
            fg="#ecf0f1", 
            bg=self.COLOR_BG
        )
        title_label.pack(pady=(15, 5))

        # Setup Config Panel
        config_frame = tk.Frame(self.root, bg="#34495e", padx=15, pady=10, relief=tk.RAISED, bd=2)
        config_frame.pack(pady=10)

        # Board Size Selection
        tk.Label(config_frame, text="Size:", font=("Helvetica", 11, "bold"), fg="#ecf0f1", bg="#34495e").grid(row=0, column=0, padx=5, pady=5)
        self.size_var = tk.IntVar(value=7)
        size_combo = ttk.Combobox(config_frame, textvariable=self.size_var, values=[7, 9], state="readonly", width=5)
        size_combo.grid(row=0, column=1, padx=5, pady=5)

        # Board Type Selection
        tk.Label(config_frame, text="Style:", font=("Helvetica", 11, "bold"), fg="#ecf0f1", bg="#34495e").grid(row=0, column=2, padx=5, pady=5)
        self.type_var = tk.StringVar(value=BoardType.ENGLISH)
        type_combo = ttk.Combobox(config_frame, textvariable=self.type_var, values=[BoardType.ENGLISH, BoardType.EUROPEAN], state="readonly", width=10)
        type_combo.grid(row=0, column=3, padx=5, pady=5)

        # Start Button
        start_btn = tk.Button(
            config_frame, 
            text="Start Game", 
            command=self.start_new_game,
            font=("Helvetica", 11, "bold"),
            bg="#27ae60",
            fg="white",
            activebackground="#219150",
            activeforeground="white",
            bd=0,
            padx=15,
            pady=3,
            cursor="hand2"
        )
        start_btn.grid(row=0, column=4, padx=15, pady=5)

        # Status & Score Display
        self.status_label = tk.Label(
            self.root, 
            text="Select settings and click 'Start Game'", 
            font=("Helvetica", 12, "italic"), 
            fg="#bdc3c7", 
            bg=self.COLOR_BG
        )
        self.status_label.pack(pady=5)

        # Canvas for Game Board
        self.canvas = tk.Canvas(self.root, width=500, height=500, bg=self.COLOR_BG, highlightthickness=0)
        self.canvas.pack(pady=10, expand=True)
        self.canvas.bind("<Button-1>", self._on_canvas_click)

    def start_new_game(self):
        size = self.size_var.get()
        board_type = self.type_var.get()
        
        self.game = PegSolitaireLogic(size=size, board_type=board_type)
        self.selected_peg = None
        self.status_label.config(text="Game in progress. Click a peg to select.", fg="#ecf0f1")
        self.draw_board()

    def draw_board(self):
        self.canvas.delete("all")
        if not self.game:
            return

        size = self.game.size
        canvas_width = self.canvas.winfo_reqwidth()
        padding = 30
        cell_size = (canvas_width - 2 * padding) / size
        
        # Draw wooden board background circle/rounded rect
        self.canvas.create_oval(
            padding / 2, padding / 2,
            canvas_width - padding / 2, canvas_width - padding / 2,
            fill=self.COLOR_BOARD, outline="#a06c3f", width=4
        )

        valid_destinations = []
        if self.selected_peg:
            valid_destinations = self.game.get_valid_moves(self.selected_peg)

        # Draw holes and pegs
        for r in range(size):
            for c in range(size):
                cell_val = self.game.grid[r][c]
                if cell_val == -1:
                    continue  # Cutout area
                    
                x1 = padding + c * cell_size + cell_size * 0.1
                y1 = padding + r * cell_size + cell_size * 0.1
                x2 = padding + (c + 1) * cell_size - cell_size * 0.1
                y2 = padding + (r + 1) * cell_size - cell_size * 0.1
                
                # Draw hole
                self.canvas.create_oval(x1, y1, x2, y2, fill=self.COLOR_HOLE, outline="#5c3d26", width=2)
                
                # Highlight valid destinations
                if (r, c) in valid_destinations:
                    self.canvas.create_oval(
                        x1 + 4, y1 + 4, x2 - 4, y2 - 4,
                        fill=self.COLOR_HIGHLIGHT, outline="white", width=2
                    )

                # Draw Peg if present
                if cell_val == 1:
                    px1, py1 = x1 + 3, y1 + 3
                    px2, py2 = x2 - 3, y2 - 3
                    
                    fill_color = self.COLOR_PEG
                    border_color = self.COLOR_PEG_BORDER
                    
                    if self.selected_peg == (r, c):
                        fill_color = self.COLOR_SELECT
                        border_color = "#f39c12"

                    self.canvas.create_oval(px1, py1, px2, py2, fill=fill_color, outline=border_color, width=3)

    def _on_canvas_click(self, event):
        if not self.game:
            return

        size = self.game.size
        canvas_width = self.canvas.winfo_reqwidth()
        padding = 30
        cell_size = (canvas_width - 2 * padding) / size

        col = int((event.x - padding) // cell_size)
        row = int((event.y - padding) // cell_size)

        if not (0 <= row < size and 0 <= col < size):
            return

        # Selecting a peg
        if self.game.grid[row][col] == 1:
            if self.selected_peg == (row, col):
                self.selected_peg = None  # Deselect if clicked again
            else:
                self.selected_peg = (row, col)
            self.draw_board()

        # Attempting a move with selected peg
        elif self.selected_peg is not None and self.game.grid[row][col] == 0:
            if self.game.make_move(self.selected_peg, (row, col)):
                self.selected_peg = None
                self.draw_board()
                self._check_game_over()
            else:
                # Invalid move target click clears selection
                self.selected_peg = None
                self.draw_board()

    def _check_game_over(self):
        if not self.game.has_any_valid_moves():
            score, pegs_left, won = self.game.calculate_score()
            
            if won:
                title = "🎉 Perfect Victory!"
                msg = f"Congratulations! You completed the game with 0 points (1 peg in the center)!"
            else:
                title = "Game Over"
                msg = f"No more valid moves!\n\nPegs Remaining: {pegs_left}\nFinal Score: {score} points"
                
            self.status_label.config(text=f"Game Over. Score: {score}", fg="#e74c3c")
            messagebox.showinfo(title, msg)