<<<<<<< HEAD
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import List, Optional

from logic import AutomatedPegSolitaire, BasePegSolitaire, Coord, ManualPegSolitaire


class PegSolitaireUI:
    """Tkinter graphical interface separated from Peg Solitaire game logic."""

    CELL_SIZE = 54
    PADDING = 24

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Peg Solitaire - Sprint 4")

        self.size_var = tk.IntVar(value=7)
        self.type_var = tk.StringVar(value="English")
        self.mode_var = tk.StringVar(value="Manual")
        self.record_var = tk.BooleanVar(value=True)

        self.game: BasePegSolitaire = ManualPegSolitaire(size=7, board_type="English", record_enabled=True)
        self.selected_peg: Optional[Coord] = None
        self.auto_running: bool = False
        self.auto_paused: bool = False
        self.auto_job_id: Optional[str] = None
        self.game_recorded_for_session: bool = False

        # Replay state
        self.replay_active: bool = False
        self.replay_board: List[List[int]] = []
        self.replay_events: List[dict] = []
        self.replay_index: int = 0
        self.replay_job_id: Optional[str] = None

        self._build_ui()
        self.start_new_game()

    def _build_ui(self) -> None:
        main_frame = ttk.Frame(self.root, padding=12)
        main_frame.pack(fill=tk.BOTH, expand=True)

        left_panel = ttk.Frame(main_frame)
        left_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 12))

        right_panel = ttk.Frame(main_frame)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        # Board Size
        size_box = ttk.LabelFrame(left_panel, text="Board Size", padding=8)
        size_box.pack(fill=tk.X, pady=(0, 8))
        for sz in (7, 9):
            ttk.Radiobutton(size_box, text=f"{sz} x {sz}", variable=self.size_var, value=sz).pack(anchor=tk.W)

        # Board Type
        type_box = ttk.LabelFrame(left_panel, text="Board Type", padding=8)
        type_box.pack(fill=tk.X, pady=(0, 8))
        for btype in ("English", "European"):
            ttk.Radiobutton(type_box, text=btype, variable=self.type_var, value=btype).pack(anchor=tk.W)

        # Game Mode
        mode_box = ttk.LabelFrame(left_panel, text="Game Mode", padding=8)
        mode_box.pack(fill=tk.X, pady=(0, 8))
        for mode in ("Manual", "Automated"):
            ttk.Radiobutton(mode_box, text=mode, variable=self.mode_var, value=mode).pack(anchor=tk.W)

        # Record Toggle & Action Buttons
        actions_box = ttk.LabelFrame(left_panel, text="Controls", padding=8)
        actions_box.pack(fill=tk.X, pady=(0, 8))

        ttk.Checkbutton(actions_box, text="Record game", variable=self.record_var).pack(anchor=tk.W, pady=(0, 6))
        ttk.Button(actions_box, text="New Game", command=self.start_new_game).pack(fill=tk.X, pady=2)

        self.randomize_btn = ttk.Button(actions_box, text="Randomize", command=self.randomize_current_board)
        self.randomize_btn.pack(fill=tk.X, pady=2)

        self.pause_btn = ttk.Button(actions_box, text="Pause Auto", command=self.toggle_pause_auto, state=tk.DISABLED)
        self.pause_btn.pack(fill=tk.X, pady=2)

        ttk.Button(actions_box, text="Replay", command=self.replay_saved_log).pack(fill=tk.X, pady=2)

        # Status & Score
        self.status_label = ttk.Label(left_panel, text="Status: Ready", wraplength=180)
        self.status_label.pack(fill=tk.X, pady=(6, 4))

        self.score_label = ttk.Label(left_panel, text="Score: 0 | Pegs: 0", wraplength=180)
        self.score_label.pack(fill=tk.X)

        # Canvas
        max_dim = 9 * self.CELL_SIZE + 2 * self.PADDING
        self.canvas = tk.Canvas(right_panel, width=max_dim, height=max_dim, bg="#F5EFE6", highlightthickness=1, highlightbackground="#C8B9A6")
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self.on_canvas_click)

        # Move / Replay Log
        log_box = ttk.LabelFrame(right_panel, text="Move Log", padding=6)
        log_box.pack(fill=tk.BOTH, expand=True, pady=(8, 0))

        self.log_text = tk.Text(log_box, height=7, state=tk.DISABLED, font=("Consolas", 9))
        self.log_text.pack(fill=tk.BOTH, expand=True)

    def _cancel_timers(self) -> None:
        if self.auto_job_id is not None:
            self.root.after_cancel(self.auto_job_id)
            self.auto_job_id = None
        if self.replay_job_id is not None:
            self.root.after_cancel(self.replay_job_id)
            self.replay_job_id = None
        self.auto_running = False
        self.auto_paused = False

    def start_new_game(self) -> None:
        self._cancel_timers()
        self.replay_active = False
        self.selected_peg = None
        self.game_recorded_for_session = False

        size = self.size_var.get()
        btype = self.type_var.get()
        mode = self.mode_var.get()
        rec_enabled = self.record_var.get()

        if mode == "Automated":
            self.game = AutomatedPegSolitaire(size=size, board_type=btype, record_enabled=rec_enabled)
            self.randomize_btn.config(state=tk.DISABLED)
            self.pause_btn.config(text="Pause Auto", state=tk.NORMAL)
            self.auto_running = True
            self.status_label.config(text=f"Status: Automated ({size}x{size} {btype})")
            self._refresh_log_box([])
            self._draw_board()
            self._update_score_label()
            self.auto_job_id = self.root.after(220, self._run_auto_step)
        else:
            self.game = ManualPegSolitaire(size=size, board_type=btype, record_enabled=rec_enabled)
            self.randomize_btn.config(state=tk.NORMAL)
            self.pause_btn.config(text="Pause Auto", state=tk.DISABLED)
            self.status_label.config(text=f"Status: Manual ({size}x{size} {btype})")
            self._refresh_log_box([])
            self._draw_board()
            self._update_score_label()

    def randomize_current_board(self) -> None:
        if self.replay_active or not isinstance(self.game, ManualPegSolitaire):
            return
        if self.game.is_game_over():
            return

        self.selected_peg = None
        self.game.randomize_board()
        self._refresh_log_box(self.game.move_history)
        self._draw_board()
        self._update_score_label()

        if self.game.is_game_over():
            self._handle_game_over()

    def toggle_pause_auto(self) -> None:
        if not isinstance(self.game, AutomatedPegSolitaire) or self.game.is_game_over():
            return
        if not self.auto_paused:
            self.auto_paused = True
            self.auto_running = False
            if self.auto_job_id is not None:
                self.root.after_cancel(self.auto_job_id)
                self.auto_job_id = None
            self.pause_btn.config(text="Resume Auto")
            self.status_label.config(text="Status: Automated Paused")
        else:
            self.auto_paused = False
            self.auto_running = True
            self.pause_btn.config(text="Pause Auto")
            self.status_label.config(text="Status: Automated Running")
            self.auto_job_id = self.root.after(220, self._run_auto_step)

    def _run_auto_step(self) -> None:
        if not self.auto_running or self.auto_paused or not isinstance(self.game, AutomatedPegSolitaire):
            return

        moved = self.game.step_auto_move()
        self._refresh_log_box(self.game.move_history)
        self._draw_board()
        self._update_score_label()

        if moved and not self.game.is_game_over():
            self.auto_job_id = self.root.after(180, self._run_auto_step)
        else:
            self.auto_running = False
            self.pause_btn.config(state=tk.DISABLED)
            self._handle_game_over()

    def on_canvas_click(self, event: tk.Event) -> None:
        if self.replay_active or not isinstance(self.game, ManualPegSolitaire):
            return
        if self.game.is_game_over():
            return

        col = (event.x - self.PADDING) // self.CELL_SIZE
        row = (event.y - self.PADDING) // self.CELL_SIZE

        if not (0 <= row < self.game.size and 0 <= col < self.game.size):
            self.selected_peg = None
            self._draw_board()
            return

        cell_val = self.game.board[row][col]
        if cell_val == BasePegSolitaire.INVALID:
            return

        if self.selected_peg is None:
            if cell_val == BasePegSolitaire.PEG:
                self.selected_peg = (row, col)
                self._draw_board()
        else:
            if (row, col) == self.selected_peg:
                self.selected_peg = None
                self._draw_board()
                return

            if self.game.make_move(self.selected_peg, (row, col)):
                self.selected_peg = None
                self._refresh_log_box(self.game.move_history)
                self._draw_board()
                self._update_score_label()

                if self.game.is_game_over():
                    self.randomize_btn.config(state=tk.DISABLED)
                    self._handle_game_over()
            elif cell_val == BasePegSolitaire.PEG:
                self.selected_peg = (row, col)
                self._draw_board()

    def _handle_game_over(self) -> None:
        score, won = self.game.calculate_score()
        saved_path = None
        if self.game.record_enabled and not self.game_recorded_for_session:
            saved_path = self.game.save_game_log()
            self.game_recorded_for_session = True

        outcome = "YOU WIN!" if won else "Game Over"
        log_note = f"\nSaved log: {saved_path}" if saved_path else "\nRecording disabled."
        self.status_label.config(text=f"Status: {outcome} (Score: {score})")
        messagebox.showinfo(outcome, f"{outcome}\nFinal Score: {score}{log_note}")

    def replay_saved_log(self) -> None:
        self._cancel_timers()
        filepath = filedialog.askopenfilename(
            title="Select Recorded Game Log",
            initialdir="game_logs",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")],
        )
        if not filepath:
            return

        try:
            data = BasePegSolitaire.load_game_log(filepath)
        except Exception as exc:
            messagebox.showerror("Replay Error", f"Could not load game log:\n{exc}")
            return

        self.replay_active = True
        self.randomize_btn.config(state=tk.DISABLED)
        self.pause_btn.config(state=tk.DISABLED)
        self.replay_board = [row[:] for row in data["initial_board"]]
        self.replay_events = data["events"]
        self.replay_index = 0
        self.selected_peg = None

        self._refresh_log_box([f"Replaying ({data['mode']}, {data['size']}x{data['size']} {data['board_type']}):"])
        self.status_label.config(text=f"Status: Replaying ({data['mode']})")
        self._draw_board_grid(self.replay_board)
        self._update_score_label_from_board(self.replay_board)

        self.replay_job_id = self.root.after(300, self._step_replay)

    def _step_replay(self) -> None:
        if not self.replay_active:
            return

        if self.replay_index >= len(self.replay_events):
            self.replay_active = False
            self.status_label.config(text="Status: Replay Finished")
            return

        event = self.replay_events[self.replay_index]
        self.replay_index += 1

        if event["type"] == "MOVE":
            sr, sc = event["start"]
            er, ec = event["end"]
            mr, mc = (sr + er) // 2, (sc + ec) // 2
            self.replay_board[sr][sc] = BasePegSolitaire.EMPTY
            self.replay_board[mr][mc] = BasePegSolitaire.EMPTY
            self.replay_board[er][ec] = BasePegSolitaire.PEG
        elif event["type"] == "RANDOMIZE":
            self.replay_board = [row[:] for row in event["board"]]

        self._append_log_line(event.get("notation", ""))
        self._draw_board_grid(self.replay_board)
        self._update_score_label_from_board(self.replay_board)

        self.replay_job_id = self.root.after(260, self._step_replay)

    def _draw_board(self) -> None:
        self._draw_board_grid(self.game.board)

    def _draw_board_grid(self, grid: List[List[int]]) -> None:
        self.canvas.delete("all")
        size = len(grid)
        for r in range(size):
            for c in range(size):
                val = grid[r][c]
                if val == BasePegSolitaire.INVALID:
                    continue

                x0 = self.PADDING + c * self.CELL_SIZE
                y0 = self.PADDING + r * self.CELL_SIZE
                x1 = x0 + self.CELL_SIZE
                y1 = y0 + self.CELL_SIZE

                self.canvas.create_rectangle(x0 + 2, y0 + 2, x1 - 2, y1 - 2, fill="#E3D5C1", outline="#B5A188")

                cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
                radius = self.CELL_SIZE * 0.28

                if val == BasePegSolitaire.EMPTY:
                    self.canvas.create_oval(cx - radius * 0.45, cy - radius * 0.45, cx + radius * 0.45, cy + radius * 0.45, fill="#9E8B74", outline="")
                elif val == BasePegSolitaire.PEG:
                    is_sel = not self.replay_active and self.selected_peg == (r, c)
                    fill_color = "#D9534F" if is_sel else "#2B5B84"
                    outline_color = "#FFD700" if is_sel else "#18364F"
                    width = 3 if is_sel else 1
                    self.canvas.create_oval(cx - radius, cy - radius, cx + radius, cy + radius, fill=fill_color, outline=outline_color, width=width)

    def _update_score_label(self) -> None:
        self._update_score_label_from_board(self.game.board)

    def _update_score_label_from_board(self, grid: List[List[int]]) -> None:
        size = len(grid)
        center = size // 2
        pegs = 0
        score = 0
        for r in range(size):
            for c in range(size):
                if grid[r][c] == BasePegSolitaire.PEG:
                    pegs += 1
                    if not (r == center and c == center):
                        score -= 1
        self.score_label.config(text=f"Score: {score} | Pegs: {pegs}")

    def _refresh_log_box(self, lines: List[str]) -> None:
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete("1.0", tk.END)
        for line in lines:
            self.log_text.insert(tk.END, line + "\n")
        self.log_text.config(state=tk.DISABLED)
        self.log_text.see(tk.END)

    def _append_log_line(self, line: str) -> None:
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, line + "\n")
        self.log_text.config(state=tk.DISABLED)
        self.log_text.see(tk.END)
=======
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
>>>>>>> ab88ea8a43291343d7da347c2625f3fb9310e983
