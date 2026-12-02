import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from typing import Optional, Tuple, Union
from logic import (
    BasePegSolitaire,
    ManualPegSolitaire,
    AutomatedPegSolitaire,
    BoardType,
    GameMode,
)


class PegSolitaireUI:
    """
    Tkinter Graphical User Interface for Peg Solitaire (Sprint #3).
    Supports:
    - Board Size (7, 9), Board Type (English, European), and Game Mode (Manual, Automated)
    - Automated solver playback with speed & pause controls
    - Mid-game Board Randomization (Manual mode)
    - Live chess-style Move Log panel & automatic saving (rolling cap of 10 logs)
    - Replay mode from saved text log files
    """

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Peg Solitaire - Sprint 3")
        self.root.configure(bg="#2c3e50")
        self.root.minsize(860, 680)

        self.game: Optional[Union[ManualPegSolitaire, AutomatedPegSolitaire]] = None
        self.selected_peg: Optional[Tuple[int, int]] = None

        # Automation / Replay timers
        self._after_id: Optional[str] = None
        self.is_paused: bool = False
        self.is_replaying: bool = False
        self.replay_moves: list = []
        self.replay_index: int = 0

        # Color Palette
        self.COLOR_BG = "#2c3e50"
        self.COLOR_PANEL = "#34495e"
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
            font=("Helvetica", 22, "bold"),
            fg="#ecf0f1",
            bg=self.COLOR_BG,
        )
        title_label.pack(pady=(12, 4))

        # Top Configuration Bar
        config_frame = tk.Frame(self.root, bg=self.COLOR_PANEL, padx=14, pady=8, relief=tk.RAISED, bd=2)
        config_frame.pack(pady=6, padx=15, fill=tk.X)

        # Board Size
        tk.Label(config_frame, text="Size:", font=("Helvetica", 10, "bold"), fg="#ecf0f1", bg=self.COLOR_PANEL).grid(row=0, column=0, padx=4)
        self.size_var = tk.IntVar(value=7)
        ttk.Combobox(config_frame, textvariable=self.size_var, values=[7, 9], state="readonly", width=4).grid(row=0, column=1, padx=4)

        # Board Type
        tk.Label(config_frame, text="Style:", font=("Helvetica", 10, "bold"), fg="#ecf0f1", bg=self.COLOR_PANEL).grid(row=0, column=2, padx=4)
        self.type_var = tk.StringVar(value=BoardType.ENGLISH)
        ttk.Combobox(config_frame, textvariable=self.type_var, values=[BoardType.ENGLISH, BoardType.EUROPEAN], state="readonly", width=9).grid(row=0, column=3, padx=4)

        # Game Mode (Manual vs Automated)
        tk.Label(config_frame, text="Mode:", font=("Helvetica", 10, "bold"), fg="#ecf0f1", bg=self.COLOR_PANEL).grid(row=0, column=4, padx=4)
        self.mode_var = tk.StringVar(value=GameMode.MANUAL)
        ttk.Combobox(config_frame, textvariable=self.mode_var, values=[GameMode.MANUAL, GameMode.AUTOMATED], state="readonly", width=10).grid(row=0, column=5, padx=4)

        # Start Game Button
        tk.Button(
            config_frame,
            text="New Game",
            command=self.start_new_game,
            font=("Helvetica", 10, "bold"),
            bg="#27ae60",
            fg="white",
            activebackground="#219150",
            activeforeground="white",
            bd=0,
            padx=12,
            pady=4,
            cursor="hand2",
        ).grid(row=0, column=6, padx=8)

        # Randomize Button (Manual Mode)
        self.randomize_btn = tk.Button(
            config_frame,
            text="Randomize",
            command=self.randomize_current_board,
            font=("Helvetica", 10, "bold"),
            bg="#e67e22",
            fg="white",
            activebackground="#d35400",
            activeforeground="white",
            bd=0,
            padx=10,
            pady=4,
            cursor="hand2",
            state=tk.DISABLED,
        )
        self.randomize_btn.grid(row=0, column=7, padx=4)

        # Pause/Resume Button (Automated / Replay Mode)
        self.pause_btn = tk.Button(
            config_frame,
            text="Pause",
            command=self.toggle_pause,
            font=("Helvetica", 10, "bold"),
            bg="#3498db",
            fg="white",
            activebackground="#2980b9",
            activeforeground="white",
            bd=0,
            padx=10,
            pady=4,
            cursor="hand2",
            state=tk.DISABLED,
        )
        self.pause_btn.grid(row=0, column=8, padx=4)

        # Replay Log Button
        tk.Button(
            config_frame,
            text="Replay Log",
            command=self.load_and_replay_log,
            font=("Helvetica", 10, "bold"),
            bg="#9b59b6",
            fg="white",
            activebackground="#8e44ad",
            activeforeground="white",
            bd=0,
            padx=10,
            pady=4,
            cursor="hand2",
        ).grid(row=0, column=9, padx=4)

        # Status Label
        self.status_label = tk.Label(
            self.root,
            text="Choose Size, Style, and Mode, then click 'New Game'",
            font=("Helvetica", 11, "italic"),
            fg="#bdc3c7",
            bg=self.COLOR_BG,
        )
        self.status_label.pack(pady=4)

        # Main Content Split: Left = Board Canvas, Right = Chess-style Move Log
        content_frame = tk.Frame(self.root, bg=self.COLOR_BG)
        content_frame.pack(pady=6, padx=15, fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(content_frame, width=480, height=480, bg=self.COLOR_BG, highlightthickness=0)
        self.canvas.pack(side=tk.LEFT, padx=(0, 15), expand=True)
        self.canvas.bind("<Button-1>", self._on_canvas_click)

        # Right Side: Move Log Panel
        log_frame = tk.Frame(content_frame, bg=self.COLOR_PANEL, padx=10, pady=10, relief=tk.SUNKEN, bd=2, width=290)
        log_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=False)
        log_frame.pack_propagate(False)

        tk.Label(
            log_frame,
            text="GAME MOVE LOG (Chess Notation)",
            font=("Helvetica", 10, "bold"),
            fg="#f1c40f",
            bg=self.COLOR_PANEL,
        ).pack(anchor=tk.W, pady=(0, 6))

        log_scroll = tk.Scrollbar(log_frame)
        log_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.log_listbox = tk.Listbox(
            log_frame,
            yscrollcommand=log_scroll.set,
            bg="#1e2b37",
            fg="#ecf0f1",
            font=("Consolas", 9),
            selectbackground="#2980b9",
            borderwidth=0,
            highlightthickness=0,
        )
        self.log_listbox.pack(fill=tk.BOTH, expand=True)
        log_scroll.config(command=self.log_listbox.yview)

        self.log_info_label = tk.Label(
            log_frame,
            text="Logs auto-save to ./game_logs (max 10)",
            font=("Helvetica", 8),
            fg="#95a5a6",
            bg=self.COLOR_PANEL,
        )
        self.log_info_label.pack(anchor=tk.W, pady=(6, 0))

    def _cancel_scheduled_task(self):
        if self._after_id is not None:
            self.root.after_cancel(self._after_id)
            self._after_id = None

    def _refresh_log_display(self):
        self.log_listbox.delete(0, tk.END)
        if self.game:
            for entry in self.game.move_history:
                self.log_listbox.insert(tk.END, entry)
            self.log_listbox.yview(tk.END)

    def start_new_game(self):
        self._cancel_scheduled_task()
        self.is_paused = False
        self.is_replaying = False
        self.selected_peg = None
        self.pause_btn.config(text="Pause")

        size = self.size_var.get()
        board_type = self.type_var.get()
        mode = self.mode_var.get()

        if mode == GameMode.AUTOMATED:
            self.game = AutomatedPegSolitaire(size=size, board_type=board_type)
            self.randomize_btn.config(state=tk.DISABLED)
            self.pause_btn.config(state=tk.NORMAL)
            self.status_label.config(text="Automated game running...", fg="#3498db")
            self._refresh_log_display()
            self.draw_board()
            self._after_id = self.root.after(450, self._run_automated_step)
        else:
            self.game = ManualPegSolitaire(size=size, board_type=board_type)
            self.randomize_btn.config(state=tk.NORMAL)
            self.pause_btn.config(state=tk.DISABLED)
            self.status_label.config(text="Manual game active. Click a peg to select.", fg="#ecf0f1")
            self._refresh_log_display()
            self.draw_board()

    def randomize_current_board(self):
        if isinstance(self.game, ManualPegSolitaire) and not self.is_replaying:
            self.game.randomize_board()
            self.selected_peg = None
            self._refresh_log_display()
            self.draw_board()
            self.status_label.config(text="Board randomized! Make your move.", fg="#e67e22")
            self._check_game_over()

    def toggle_pause(self):
        if not self.game:
            return
        self.is_paused = not self.is_paused
        if self.is_paused:
            self._cancel_scheduled_task()
            self.pause_btn.config(text="Resume")
            self.status_label.config(text="Paused.", fg="#f1c40f")
        else:
            self.pause_btn.config(text="Pause")
            if self.is_replaying:
                self.status_label.config(text="Replaying recorded game...", fg="#9b59b6")
                self._after_id = self.root.after(550, self._run_replay_step)
            elif isinstance(self.game, AutomatedPegSolitaire):
                self.status_label.config(text="Automated game running...", fg="#3498db")
                self._after_id = self.root.after(450, self._run_automated_step)

    def _run_automated_step(self):
        if not isinstance(self.game, AutomatedPegSolitaire) or self.is_paused or self.is_replaying:
            return

        move = self.game.step_automated_move()
        self._refresh_log_display()
        self.draw_board()

        if move is not None and self.game.has_any_valid_moves():
            self._after_id = self.root.after(400, self._run_automated_step)
        else:
            self.pause_btn.config(state=tk.DISABLED)
            self._check_game_over()

    def load_and_replay_log(self):
        os.makedirs("game_logs", exist_ok=True)
        filepath = filedialog.askopenfilename(
            initialdir="game_logs",
            title="Select Recorded Peg Solitaire Log",
            filetypes=(("Text Logs", "*.txt"), ("All Files", "*.*")),
        )
        if not filepath:
            return

        try:
            data = BasePegSolitaire.parse_game_log(filepath)
        except Exception as exc:
            messagebox.showerror("Replay Error", f"Could not parse log file:\n{exc}")
            return

        self._cancel_scheduled_task()
        self.is_paused = False
        self.is_replaying = True
        self.selected_peg = None
        self.pause_btn.config(text="Pause", state=tk.NORMAL)
        self.randomize_btn.config(state=tk.DISABLED)

        self.game = BasePegSolitaire(size=data["size"], board_type=data["board_type"])
        if data["initial_grid"]:
            self.game.grid = [row[:] for row in data["initial_grid"]]
            self.game.initial_grid_snapshot = [row[:] for row in data["initial_grid"]]

        self.replay_moves = data["moves"]
        self.replay_index = 0
        self._refresh_log_display()
        self.draw_board()
        self.status_label.config(text=f"Replaying log ({len(self.replay_moves)} moves)...", fg="#9b59b6")
        self._after_id = self.root.after(600, self._run_replay_step)

    def _run_replay_step(self):
        if not self.is_replaying or self.is_paused or not self.game:
            return

        if self.replay_index < len(self.replay_moves):
            start_pos, end_pos, _ = self.replay_moves[self.replay_index]
            self.game.make_move(start_pos, end_pos)
            self.replay_index += 1
            self._refresh_log_display()
            self.draw_board()
            self._after_id = self.root.after(550, self._run_replay_step)
        else:
            self.is_replaying = False
            self.pause_btn.config(state=tk.DISABLED)
            score, pegs_left, _ = self.game.calculate_score()
            self.status_label.config(text=f"Replay finished. Pegs left: {pegs_left} | Score: {score}", fg="#2ecc71")

    def draw_board(self):
        self.canvas.delete("all")
        if not self.game:
            return

        size = self.game.size
        canvas_width = self.canvas.winfo_reqwidth()
        padding = 32
        cell_size = (canvas_width - 2 * padding) / size

        # Wooden board circle
        self.canvas.create_oval(
            padding / 2,
            padding / 2,
            canvas_width - padding / 2,
            canvas_width - padding / 2,
            fill=self.COLOR_BOARD,
            outline="#a06c3f",
            width=4,
        )

        # Chess-like coordinate labels around board edge
        for i in range(size):
            col_char = chr(ord('a') + i)
            row_num = str(size - i)
            cx = padding + (i + 0.5) * cell_size
            cy = padding + (i + 0.5) * cell_size
            self.canvas.create_text(cx, padding * 0.35, text=col_char, fill="#ecf0f1", font=("Helvetica", 9, "bold"))
            self.canvas.create_text(padding * 0.35, cy, text=row_num, fill="#ecf0f1", font=("Helvetica", 9, "bold"))

        valid_destinations = []
        if self.selected_peg and isinstance(self.game, ManualPegSolitaire) and not self.is_replaying:
            valid_destinations = self.game.get_valid_moves(self.selected_peg)

        for r in range(size):
            for c in range(size):
                cell_val = self.game.grid[r][c]
                if cell_val == -1:
                    continue

                x1 = padding + c * cell_size + cell_size * 0.1
                y1 = padding + r * cell_size + cell_size * 0.1
                x2 = padding + (c + 1) * cell_size - cell_size * 0.1
                y2 = padding + (r + 1) * cell_size - cell_size * 0.1

                self.canvas.create_oval(x1, y1, x2, y2, fill=self.COLOR_HOLE, outline="#5c3d26", width=2)

                if (r, c) in valid_destinations:
                    self.canvas.create_oval(
                        x1 + 4, y1 + 4, x2 - 4, y2 - 4,
                        fill=self.COLOR_HIGHLIGHT, outline="white", width=2
                    )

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
        # Only allow clicks during active Manual games
        if not isinstance(self.game, ManualPegSolitaire) or self.is_replaying:
            return

        size = self.game.size
        canvas_width = self.canvas.winfo_reqwidth()
        padding = 32
        cell_size = (canvas_width - 2 * padding) / size

        col = int((event.x - padding) // cell_size)
        row = int((event.y - padding) // cell_size)

        if not (0 <= row < size and 0 <= col < size):
            return

        if self.game.grid[row][col] == 1:
            self.selected_peg = None if self.selected_peg == (row, col) else (row, col)
            self.draw_board()

        elif self.selected_peg is not None and self.game.grid[row][col] == 0:
            if self.game.make_move(self.selected_peg, (row, col)):
                self.selected_peg = None
                self._refresh_log_display()
                self.draw_board()
                self._check_game_over()
            else:
                self.selected_peg = None
                self.draw_board()

    def _check_game_over(self):
        if not self.game:
            return

        if not self.game.has_any_valid_moves():
            self.randomize_btn.config(state=tk.DISABLED)
            self.pause_btn.config(state=tk.DISABLED)
            score, pegs_left, won = self.game.calculate_score()

            # Automatically save game log (up to 10 most recent logs kept)
            saved_path = self.game.save_game_log(log_dir="game_logs", max_logs=10)
            self.log_info_label.config(text=f"Saved: {os.path.basename(saved_path)}")

            if won:
                title = "Perfect Victory!"
                msg = f"Congratulations! 0 points (1 peg in center)!\n\nLog saved to:\n{saved_path}"
            else:
                title = "Game Over"
                msg = (
                    f"No more valid moves ({self.game.mode} Mode)!\n\n"
                    f"Pegs Remaining: {pegs_left}\n"
                    f"Final Score: {score} points\n\n"
                    f"Log saved to:\n{saved_path}"
                )

            self.status_label.config(text=f"Game Over ({self.game.mode}). Score: {score}", fg="#e74c3c")
            messagebox.showinfo(title, msg)